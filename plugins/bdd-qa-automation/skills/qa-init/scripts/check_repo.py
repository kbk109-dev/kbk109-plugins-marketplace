#!/usr/bin/env python3
"""qa-init 점검 모드 — 서비스 저장소의 복사본이 정본과 갈라졌는지, appium-mcp 가 맞게 등록됐는지 본다.

사용: python3 -B check_repo.py --repo DIR      (문제가 있으면 exit 1, 고치는 법을 한 줄씩 낸다)

검사:
  1. qa.config.json 이 있고 platforms 가 올바르다
  2. .qa/scripts/** 와 훅이 정본(플러그인 templates)과 sha256 이 같다 → 고치기: init_repo.py --sync
  3. 선택한 플랫폼의 파일(config/wdio.<p>.conf.ts, src/pages/<p>/ 등)이 있다 → 고치기: --add-platforms
  4. 훅이 .claude/settings.json 에 등록돼 있다 (훅 파일이 있을 때) — 없으면 안내만 (동의 사항이라 실패는 아니다)
  5. 모바일 플랫폼이 있으면 .mcp.json 의 appium-mcp 고정 버전이 qa.config.json 의 appium_mcp_version 과 같다
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import init_repo as I  # noqa: E402
import install_appium_mcp as M  # noqa: E402


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def check(root: Path) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    notes: list[str] = []
    try:
        cfg = json.loads((root / "qa.config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"qa.config.json 을 읽지 못했다: {exc} — qa-init 으로 만든 저장소가 아니다"], notes
    platforms = set(cfg.get("platforms", []))
    bad = platforms - set(I.PLATFORMS)
    if bad or not platforms:
        errs.append(f"qa.config.json platforms 가 올바르지 않다: {sorted(platforms)}")

    for rel in I.synced_files():
        want, have = sha(I.TEMPLATE / rel), sha(root / rel)
        if have is None:
            errs.append(f"{rel} 가 없다 → init_repo.py --sync")
        elif have != want:
            errs.append(f"{rel} 가 정본과 다르다 → init_repo.py --sync (직접 고쳤다면 정본(플러그인)에 반영한다)")

    for plat in platforms & set(I.PLATFORMS):
        for rel in I.PLATFORM_FILES.get(plat, ()):
            if not (root / rel).is_file():
                errs.append(f"{plat}: {rel} 가 없다 → init_repo.py --add-platforms {plat}")
        if plat in I.RUN_PLATFORMS and not (root / "src" / "pages" / plat).is_dir():
            errs.append(f"{plat}: src/pages/{plat}/ 가 없다 → init_repo.py --add-platforms {plat}")

    hook = root / ".claude" / "hooks" / "qa_write_guard.py"
    reg = False
    try:
        settings = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
        reg = any(I.HOOK_MARKER in h.get("command", "")
                  for e in settings.get("hooks", {}).get("PreToolUse", []) for h in e.get("hooks", []))
    except (OSError, ValueError):
        pass
    if hook.is_file() and not reg:
        errs.append("훅 파일은 있는데 .claude/settings.json 에 등록돼 있지 않다 → init_repo.py --hook on")
    elif not hook.is_file() and not reg:
        notes.append("쓰기 범위 훅 미설치 — Gate G5 만 범위를 지킨다 (init_repo.py --hook on 으로 설치)")

    if platforms & {"android", "ios"}:
        want = cfg.get("appium_mcp_version")
        have = M.project_entry_version(root)
        if have is None:
            errs.append(f".mcp.json 에 {M.SERVER} 가 없다 → install_appium_mcp.py --repo . (이미 user scope 에 있으면 정상일 수 있다)")
        elif have != want:
            errs.append(f".mcp.json 의 {M.SERVER}@{have or '미고정'} ≠ qa.config.json appium_mcp_version({want})")
    return errs, notes


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    args = ap.parse_args(argv)
    errs, notes = check(Path(args.repo).resolve())
    for e in errs:
        print(f"✗ {e}")
    for n in notes:
        print(f"- {n}")
    print("점검 통과" if not errs else f"문제 {len(errs)}건")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
