#!/usr/bin/env python3
"""회귀 실패를 지문으로 묶는다 — triage 보다 먼저 돈다. 같은 원인으로 40개가 깨져도 묶음 하나다.

사용: python3 -B .qa/scripts/fingerprint.py --run-dir reports/<run-id> [--out <경로>]

지문 = sha1(실패 step + "\n" + 정규화한 오류 메시지 + "\n" + 화면 id)[:12].
- 입력: reports/<run-id>/<platform>/cucumber.json 과 같은 곳의 artifacts/<slug>/meta.json (화면 id).
- 오류 메시지는 첫 줄만 쓰고 숫자·uuid·hex·경로·시각을 가려 호출마다 달라지는 값을 지운다.
- 출력: reports/<run-id>/fingerprints.json (기본). 실패가 없으면 groups 가 빈 배열이다.
slug 규칙(sha1(feature uri + "\n" + scenario name)[:12])은 src/support/hooks.ts 와 같아야 한다.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;]*m")
NORMALIZERS = [
    (re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I), "<uuid>"),
    (re.compile(r"\b[0-9a-f]{8,}\b", re.I), "<hex>"),
    (re.compile(r"(?:/[\w.@-]+){2,}"), "<path>"),
    (re.compile(r"\b\d{1,4}[-/:T]\d{1,2}[-/:T ]\d{1,2}(?:[:.]\d+)*Z?\b"), "<time>"),
    (re.compile(r"\d+"), "<n>"),
]


def normalize_error(msg: str) -> str:
    first = next((ln.strip() for ln in ANSI.sub("", msg or "").splitlines() if ln.strip()), "")
    for rx, repl in NORMALIZERS:
        first = rx.sub(repl, first)
    return first[:300]


def slug(uri: str, name: str) -> str:
    return hashlib.sha1(f"{uri}\n{name}".encode()).hexdigest()[:12]


def rel_uri(uri: str, root: Path) -> str:
    p = Path(uri)
    return str(p.resolve().relative_to(root)) if p.is_absolute() else uri.replace("\\", "/")


def failed_step(el: dict):
    for st in el.get("steps", []):
        status = (st.get("result") or {}).get("status")
        if status in ("failed", "undefined", "ambiguous", "pending"):
            label = f"{st.get('keyword', '').strip()} {st.get('name', '')}".strip() if not st.get("hidden") \
                else f"({st.get('keyword', 'hook').strip()} hook)"
            return label, (st.get("result") or {}).get("error_message") or status
    return None


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    root = C.find_root()
    if root is None:
        print("qa.config.json 을 찾지 못했다", file=sys.stderr)
        return 2
    run_dir = root / args.run_dir  # 절대경로면 그대로 그 경로가 된다
    if not run_dir.is_dir():
        print(f"실행 디렉토리가 없다: {run_dir}", file=sys.stderr)
        return 2

    total = failed = 0
    groups: dict[str, dict] = {}
    for cj in sorted(run_dir.glob("*/cucumber.json")):
        platform = cj.parent.name
        try:
            report = C.read_json(cj)
        except (OSError, ValueError) as exc:
            print(f"{cj} 를 읽지 못했다: {exc}", file=sys.stderr)
            return 1
        for feat in report:
            uri = rel_uri(feat.get("uri", ""), root)
            for el in feat.get("elements", []):
                if el.get("type") not in ("scenario", None):
                    continue
                total += 1
                hit = failed_step(el)
                if not hit:
                    continue
                failed += 1
                step, err = hit
                art = cj.parent / "artifacts" / slug(uri, el.get("name", ""))
                screen = "unknown"
                try:
                    screen = C.read_json(art / "meta.json").get("screen") or "unknown"
                except (OSError, ValueError):
                    pass
                norm = normalize_error(err)
                fp = hashlib.sha1(f"{step}\n{norm}\n{screen}".encode()).hexdigest()[:12]
                g = groups.setdefault(fp, {"fingerprint": fp, "step": step, "error": norm,
                                           "screen": screen, "count": 0, "scenarios": []})
                g["count"] += 1
                g["scenarios"].append({"platform": platform, "feature": uri, "name": el.get("name", ""),
                                       "artifacts": str(art.relative_to(root)) if art.is_dir() else None})

    out = {"schema_version": 1, "run_id": run_dir.name,
           "totals": {"scenarios": total, "failed": failed, "groups": len(groups)},
           "groups": sorted(groups.values(), key=lambda g: -g["count"])}
    dest = Path(args.out) if args.out else run_dir / "fingerprints.json"
    C.write_json(dest, out)
    print(f"시나리오 {total}개 중 실패 {failed}개 → 지문 {len(groups)}개 ({dest})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
