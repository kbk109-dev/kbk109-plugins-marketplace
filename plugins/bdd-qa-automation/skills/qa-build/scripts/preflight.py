#!/usr/bin/env python3
"""qa-build 시작 전 점검 — 빠진 선행 조건을 한꺼번에 보여 주고, 하나라도 있으면 exit 1 로 멈추게 한다.

사용 (서비스 저장소에서): python3 -B "${CLAUDE_PLUGIN_ROOT}/skills/qa-build/scripts/preflight.py"
출력: JSON {ok, platforms, problems:[{id, message, fix}]}. 점검은 읽기뿐이다 (설치·수정 없음).
appium-mcp 는 모바일(Android·iOS) 플랫폼이 있을 때만 요구한다 — 웹은 WebdriverIO 로 탐색한다.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def find_root() -> Path | None:
    cur = Path.cwd().resolve()
    for c in (cur, *cur.parents):
        if (c / "qa.config.json").is_file():
            return c
    return None


def sh(cmd: list[str], cwd: Path) -> int:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30).returncode
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 127


def main() -> int:
    root = find_root()
    if root is None:
        print(json.dumps({"ok": False, "problems": [{"id": "config", "message": "qa.config.json 이 없다",
                                                     "fix": "/bdd-qa-automation:qa-init"}]}, ensure_ascii=False, indent=2))
        return 1
    cfg = json.loads((root / "qa.config.json").read_text(encoding="utf-8"))
    platforms = [p for p in cfg.get("platforms", []) if p in ("android", "ios", "web")]
    probs: list[dict] = []

    def bad(pid: str, msg: str, fix: str) -> None:
        probs.append({"id": pid, "message": msg, "fix": fix})

    if not (root / ".git").exists():
        bad("git", "git 저장소가 아니다", "git init")
    if not (root / "node_modules").is_dir():
        bad("node_modules", "의존성이 설치되지 않았다 (Gate G1·G2·G4 가 돌지 않는다)", "npm ci")
    if shutil.which("python3") is None:
        bad("python3", "python3 가 없다", "python3 를 설치한다")
    remotes = subprocess.run(["git", "remote"], cwd=root, capture_output=True, text=True)
    if remotes.returncode == 0 and remotes.stdout.strip():
        if shutil.which("gh") is None or sh(["gh", "auth", "status"], root) != 0:
            bad("gh", "remote 가 있는데 gh 인증이 없다 (PR 머지 불가). remote 없이 로컬 머지만 쓸 거면 무시한다", "gh auth login")
    if set(platforms) & {"android", "ios"}:
        want = cfg.get("appium_mcp_version")
        try:
            entry = json.dumps(json.loads((root / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["appium-mcp"])
            m = re.search(r"appium-mcp@([^\"\s]+)", entry)
            have = m.group(1) if m else None
        except (OSError, ValueError, KeyError):
            have = None
        # .mcp.json 에 항목이 없을 때만 user scope 등록을 본다 (claude mcp get 은 health check 라 느리다)
        if have is None and not (shutil.which("claude") and sh(["claude", "mcp", "get", "appium-mcp"], root) == 0):
            bad("appium-mcp", "appium-mcp 가 등록돼 있지 않다 (screen-explorer·triage-analyst·healer 가 쓴다)",
                f"claude mcp add --scope project appium-mcp -- npx -y appium-mcp@{want}")
        elif have is not None and have != want:
            bad("appium-mcp-version", f".mcp.json 의 appium-mcp@{have} ≠ qa.config.json({want})", "/bdd-qa-automation:qa-init (점검 모드)")
    if "android" in platforms and not os.environ.get("ANDROID_HOME"):
        bad("android-home", "ANDROID_HOME 이 없다 — claude 를 띄운 셸에서 export 해야 appium-mcp 가 SDK 를 찾는다",
            "export ANDROID_HOME=$HOME/Library/Android/sdk")
    if "web" in platforms and not os.environ.get("QA_BASE_URL"):
        bad("qa-base-url", "QA_BASE_URL 이 없다 — 웹 탐색(스냅샷)과 실행의 대상 URL", "export QA_BASE_URL=https://<대상>")
    print(json.dumps({"ok": not probs, "platforms": platforms, "problems": probs}, ensure_ascii=False, indent=2))
    return 0 if not probs else 1


if __name__ == "__main__":
    sys.exit(main())
