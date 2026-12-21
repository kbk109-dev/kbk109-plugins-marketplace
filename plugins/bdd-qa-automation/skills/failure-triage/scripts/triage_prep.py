#!/usr/bin/env python3
"""failure-triage 의 결정적 보조 — 묶음의 아티팩트 경로, 반복 횟수, RCA 필요 여부를 코드가 센다.

사용 (서비스 저장소에서):
  python3 -B triage_prep.py bundle --run-dir reports/<run-id> --fingerprint <fp>
  python3 -B triage_prep.py repeats --run-id <run-id> --fingerprint <fp>
  python3 -B triage_prep.py rca-needed --triage triage/<run-id>/triage.json [--release]

RCA 는 조건부다: 같은 지문이 이전 run 들에 qa.config.json thresholds.rca_repeat_min 회 이상
있었거나(반복), product-defect 인데 이 run 이 릴리스 회귀(--release)일 때만 쓴다.
"repeats" 는 현재 run 을 뺀 이전 triage.json 들에서 그 지문이 나온 횟수다.
"""
from __future__ import annotations

import argparse
import functools
import json
import sys
from pathlib import Path


def find_root() -> Path:
    cur = Path.cwd().resolve()
    for c in (cur, *cur.parents):
        if (c / "qa.config.json").is_file():
            return c
    print("qa.config.json 을 찾지 못했다", file=sys.stderr)
    sys.exit(2)


ROOT = find_root()
ARTIFACT_NAMES = ("screenshot.png", "page-source.xml", "console.json", "meta.json")


@functools.lru_cache(maxsize=None)
def prior_fingerprints(run_id: str) -> tuple[frozenset[str], ...]:
    """run_id 이외의 지난 triage 마다 지문 집합 하나 — rca-needed 가 그룹마다 부르므로 한 번만 읽는다."""
    sets = []
    for p in sorted((ROOT / "triage").glob("*/triage.json")):
        if p.parent.name == run_id:
            continue
        try:
            groups = json.loads(p.read_text(encoding="utf-8")).get("groups", [])
        except (OSError, ValueError):
            continue
        sets.append(frozenset(g.get("fingerprint") for g in groups))
    return tuple(sets)


def repeats(run_id: str, fp: str) -> int:
    return sum(fp in fps for fps in prior_fingerprints(run_id))


def cmd_bundle(args) -> dict:
    run_dir = ROOT / args.run_dir
    fps = json.loads((run_dir / "fingerprints.json").read_text(encoding="utf-8"))
    grp = next((g for g in fps["groups"] if g["fingerprint"] == args.fingerprint), None)
    if grp is None:
        print(f"지문 {args.fingerprint} 이 fingerprints.json 에 없다", file=sys.stderr)
        sys.exit(2)
    scenarios = []
    for s in grp["scenarios"]:
        art = ROOT / s["artifacts"] if s.get("artifacts") else None
        files = [str((art / n).relative_to(ROOT)) for n in ARTIFACT_NAMES if art and (art / n).is_file()]
        logs = sorted(str(p.relative_to(ROOT)) for p in (run_dir / s["platform"]).glob("*appium*.log"))
        scenarios.append({**s, "files": files, "appium_logs": logs,
                          "wdio_log": f"{args.run_dir}/{s['platform']}/wdio.log"})
    return {"fingerprint": grp["fingerprint"], "step": grp["step"], "error": grp["error"], "screen": grp["screen"],
            "count": grp["count"], "scenarios": scenarios}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bundle")
    b.add_argument("--run-dir", required=True)
    b.add_argument("--fingerprint", required=True)
    r = sub.add_parser("repeats")
    r.add_argument("--run-id", required=True)
    r.add_argument("--fingerprint", required=True)
    n = sub.add_parser("rca-needed")
    n.add_argument("--triage", required=True)
    n.add_argument("--release", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "bundle":
        out = cmd_bundle(args)
    elif args.cmd == "repeats":
        out = {"fingerprint": args.fingerprint, "repeats": repeats(args.run_id, args.fingerprint)}
    else:
        cfg = json.loads((ROOT / "qa.config.json").read_text(encoding="utf-8"))
        need = cfg["thresholds"]["rca_repeat_min"]
        tri = json.loads((ROOT / args.triage).read_text(encoding="utf-8"))
        out = {"rca_repeat_min": need, "release": args.release, "needed": []}
        for g in tri["groups"]:
            rep = repeats(tri["run_id"], g["fingerprint"])
            why = f"이전 run {rep}회 반복 (기준 {need})" if rep >= need else (
                "릴리스 회귀의 제품 결함" if args.release and g["category"] == "product-defect" else None)
            if why:
                out["needed"].append({"fingerprint": g["fingerprint"], "category": g["category"], "reason": why})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
