#!/usr/bin/env python3
"""Runner — 플랫폼별 회귀를 돌리고 실패 아티팩트를 원본 그대로 남긴다. LLM 이 끼지 않는다.

사용:
  python3 -B .qa/scripts/run.py --platform web [--features features/a.feature,features/b.feature]
  python3 -B .qa/scripts/run.py --platform android --features features/a.feature --repeat 3

- 재시도하지 않는다 (WDIO retry 0, config/wdio.base.conf.ts). 재실행 판단은 triage 가 한다.
- 결과: reports/<run-id>/<platform>/{cucumber.json, run-summary.json, artifacts/<slug>/}.
  --repeat N 이면 attempt-<i>/ 아래에 쓰고 첫 실패에서 멈춘다 (Gate G4 의 "N회 연속 통과").
- 태그 식은 _common.tag_expression 이 정한다: @manual·@deprecated·@quarantine·@pending-spec 제외,
  플랫폼 태그가 없는 시나리오는 모든 플랫폼에서 돈다.
종료 코드: 0 전부 통과 · 1 실패 · 2 사용 오류.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402


def one_run(root: Path, platform: str, features: list[str], out_dir: Path, run_id: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    tags = C.tag_expression(platform)
    cmd = ["npx", "--no-install", "wdio", "run", f"config/wdio.{platform}.conf.ts"]
    for f in features:
        cmd += ["--spec", str(root / f)]
    env = {**os.environ, "QA_PLATFORM": platform, "QA_TAGS": tags, "QA_RUN_DIR": str(out_dir)}
    started = C.now_iso()
    log = out_dir / "wdio.log"
    with log.open("w", encoding="utf-8") as fh:
        try:
            rc = subprocess.run(cmd, cwd=root, env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
        except FileNotFoundError:
            rc = 127
    cj = out_dir / "cucumber.json"
    summary = {
        "schema_version": 1, "run_id": run_id, "platform": platform, "tags": tags,
        "features": features, "exit_code": rc, "passed": rc == 0,
        "cucumber_json": str(cj.relative_to(root)) if cj.is_file() else None,
        "started": started, "finished": C.now_iso(),
    }
    C.write_json(out_dir / "run-summary.json", summary)
    return summary


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--platform", required=True)
    ap.add_argument("--features", help="쉼표 구분 .feature 경로 (기본: 전체)")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--run-id")
    args = ap.parse_args(argv)

    root = C.find_root()
    if root is None:
        print("qa.config.json 을 찾지 못했다", file=sys.stderr)
        return 2
    if args.platform not in C.RUN_PLATFORMS:
        print(f"실행 플랫폼은 {'|'.join(C.RUN_PLATFORMS)} 이다 (sdk 는 android/ios 로 돈다)", file=sys.stderr)
        return 2
    if not (root / "config" / f"wdio.{args.platform}.conf.ts").is_file():
        print(f"config/wdio.{args.platform}.conf.ts 가 없다 — 이 저장소에 {args.platform} 을 추가하지 않았다 "
              "(/bdd-qa-automation:qa-init 추가 모드)", file=sys.stderr)
        return 2
    run_id = args.run_id or C.now_run_id()
    features = [f for f in (args.features.split(",") if args.features else []) if f]
    base = root / "reports" / run_id / args.platform
    for i in range(1, max(args.repeat, 1) + 1):
        out = base if args.repeat <= 1 else base / f"attempt-{i}"
        s = one_run(root, args.platform, features, out, run_id)
        print(f"[{args.platform}] 시도 {i}/{args.repeat} — {'통과' if s['passed'] else '실패'} ({out.relative_to(root)})")
        if not s["passed"]:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
