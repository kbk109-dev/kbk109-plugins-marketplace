#!/usr/bin/env python3
"""PreToolUse 훅: 서브에이전트가 자기 쓰기 범위 밖을 Write/Edit 하는 것을 막는다.

이 훅은 플러그인이 아니라 **서비스 저장소**가 설치한다 (`bdd-qa-automation:qa-init` 이 사용자
동의를 받아 `.claude/settings.json` 에 등록). 그래서 harness-devkit 의 전역 훅과 달리 탈출구
(같은 위반은 한 번만 차단)가 없다 — 발화 조건(저장소에 `qa.config.json` 이 있는가) 자체가
안전장치다. 판정 규칙은 `.qa/scripts/_scope_rules.py` 를 Gate G5 와 공유한다.

- `agent_type` 이 비었으면 메인 세션(사람·Orchestrator)이라 통과시킨다.
- 알려진 6개 에이전트가 아니면(Explore 등) 판정하지 않는다.
- Bash 로 파일을 쓰는 경로는 이 훅이 못 잡는다 — 최종 방어선은 Gate G5 의 diff 검사다.

stdin: {session_id, agent_id?, agent_type?, cwd, hook_event_name, tool_name, tool_input}
차단할 때만 stdout 에 hookSpecificOutput 을 쓴다. 언제나 exit 0, 예외는 전부 fail-open.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def find_root(start: Path) -> Path | None:
    cur = start.resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / "qa.config.json").is_file():
            return candidate
    return None


def run() -> None:
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    if not raw.strip():
        return
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        return
    if payload.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
        return
    cwd = payload.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        return
    tool_input = payload.get("tool_input")
    file_path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(file_path, str) or not file_path:
        return
    agent_type = payload.get("agent_type")
    if not isinstance(agent_type, str) or not agent_type:
        return  # 메인 세션
    root = find_root(Path(cwd))
    if root is None:
        return  # 이 저장소가 qa-init 으로 만든 저장소가 아니다 — 발화하지 않는다
    sys.path.insert(0, str(root / ".qa" / "scripts"))
    import _scope_rules as rules  # noqa: PLC0415

    agent = rules.agent_name(agent_type)
    if agent is None:
        return
    rel = rules.normalize(file_path, str(root))
    if rel is None:
        return  # 저장소 밖 경로(예: /tmp)는 이 훅의 대상이 아니다
    why = rules.violation(agent, rel)
    if why is None:
        return
    sys.stdout.write(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                f"쓰기 범위 위반 ({agent}): {why}\n"
                "범위 밖 변경이 필요하면 쓰지 말고 Orchestrator 에게 보고하세요. "
                "경로 규칙: .qa/scripts/_scope_rules.py"
            ),
        }
    }))


def main() -> int:
    try:
        run()
    except Exception:  # noqa: BLE001 — 전 구간 fail-open
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
