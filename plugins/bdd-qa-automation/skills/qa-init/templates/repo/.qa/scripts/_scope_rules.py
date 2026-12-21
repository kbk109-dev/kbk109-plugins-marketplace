"""에이전트별 쓰기 범위 규칙 — 훅(qa_write_guard.py)과 Gate G5 가 같은 판정을 하도록 공유한다.

사람만 쓰는 경로와 에이전트 범위를 한 곳에 둔다. 두 판정이 갈라지면 "훅은 통과시켰는데
Gate 는 반려"가 되어 에이전트가 원인을 모른 채 헤맨다.
"""
from __future__ import annotations

import re
from pathlib import PurePosixPath

# 에이전트 이름(서브에이전트 파일명) → 쓸 수 있는 경로 접두사(디렉토리는 '/' 로 끝낸다).
AGENT_SCOPES: dict[str, tuple[str, ...]] = {
    "spec-analyst": ("docs/requirements/", "docs/tc-mapping.csv"),
    "scenario-author": ("features/", "coverage/", "docs/tc-mapping.csv"),   # tc-mapping 의 feature·scenario 열은 시나리오를 쓴 쪽만 안다
    "screen-explorer": ("exploration/",),
    "automation-engineer": ("src/steps/", "src/pages/", "src/fixtures/"),
    "triage-analyst": ("triage/",),
    "healer": ("src/pages/", "heal/"),   # heal/ — 복구 근거(heal-report.md) 전용. triage/ 는 healer 가 못 쓴다
}

# 어느 에이전트도 쓰지 못하는 경로. 고치면 모든 회귀의 기준선이 흔들린다.
HUMAN_ONLY: tuple[str, ...] = (
    "src/support/", "config/", "prd/", "docs/a11y-contract.md",
    "qa.config.json", ".qa/", ".claude/", ".mcp.json",
)

# healer 는 expect 줄을 바꾸지 못한다 — 단언을 약화해 통과시키는 길을 막는다.
EXPECT_RE = re.compile(r"\bexpect\b")


def agent_name(agent_type) -> str | None:
    """'bdd-qa-automation:healer' · 'healer' → 'healer'. 모르는 에이전트·빈 값은 None."""
    if not isinstance(agent_type, str) or not agent_type:
        return None
    name = agent_type.rsplit(":", 1)[-1]
    return name if name in AGENT_SCOPES else None


def normalize(path: str, root: str) -> str | None:
    """root 기준 상대 POSIX 경로. root 밖이면 None."""
    p = PurePosixPath(path.replace("\\", "/"))
    r = PurePosixPath(root.replace("\\", "/"))
    if p.is_absolute():
        try:
            p = p.relative_to(r)
        except ValueError:
            return None
    parts: list[str] = []
    for part in p.parts:
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(part)
    return "/".join(parts) if parts else None


def _under(rel: str, prefixes: tuple[str, ...]) -> bool:
    for pre in prefixes:
        if pre.endswith("/"):
            if rel.startswith(pre) or rel == pre.rstrip("/"):
                return True
        elif rel == pre:
            return True
    return False


def violation(agent: str, rel: str) -> str | None:
    """위반 사유 문장. 통과면 None."""
    if _under(rel, HUMAN_ONLY):
        return f"{rel} — 사람만 쓰는 경로다"
    if not _under(rel, AGENT_SCOPES[agent]):
        allowed = ", ".join(AGENT_SCOPES[agent])
        return f"{rel} — {agent} 의 쓰기 범위 밖이다 (허용: {allowed})"
    return None


def parse_agents(arg: str) -> list[str]:
    """'spec-analyst,scenario-author' → 이름 목록. 한 PR 에 여러 에이전트의 산출물이 함께 실릴 때 쓴다."""
    names = [a.strip().rsplit(":", 1)[-1] for a in arg.split(",") if a.strip()]
    unknown = [n for n in names if n not in AGENT_SCOPES]
    if unknown or not names:
        raise ValueError(f"알 수 없는 에이전트: {unknown or arg} (허용: {', '.join(AGENT_SCOPES)})")
    return names


def violations_any(agents: list[str], rels: list[str]) -> list[str]:
    """경로가 agents 중 하나의 범위에 들면 통과. 사람 전용 경로는 누구에게도 허용되지 않는다."""
    out = []
    for rel in rels:
        if _under(rel, HUMAN_ONLY):
            out.append(f"{rel} — 사람만 쓰는 경로다")
        elif not any(_under(rel, AGENT_SCOPES[a]) for a in agents):
            out.append(f"{rel} — {'+'.join(agents)} 의 쓰기 범위 밖이다")
    return out


def healer_expect_lines(diff_text: str) -> list[str]:
    """`git diff -U0` 출력에서 expect 가 든 변경 줄(+/-)만 돌려준다."""
    hits = []
    for line in diff_text.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line.startswith(("+", "-")) and EXPECT_RE.search(line):
            hits.append(line)
    return hits
