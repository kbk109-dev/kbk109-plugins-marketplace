"""공용 헬퍼 — .qa/scripts/* 가 함께 쓴다. 표준 라이브러리만 쓴다.

이 파일들은 bdd-qa-automation:qa-init 이 서비스 저장소에 바이트 그대로 복사한다.
저장소에서 직접 고치지 말 것 — `qa-init` 점검 모드가 정본과 sha256 으로 비교한다.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PLATFORMS = ("android", "ios", "web", "sdk")
PLATFORM_TAGS = tuple(f"@{p}" for p in PLATFORMS)
# 실행 대상(runner target). sdk 는 실행 대상이 아니라 "SDK 샘플앱 검증" 표지다 — 샘플앱은
# android/ios 에서 돌므로 @sdk 시나리오는 @android 또는 @ios 를 함께 단다 (check_tags).
RUN_PLATFORMS = ("android", "ios", "web")
CONFIG_NAME = "qa.config.json"


def find_root(start: str | Path | None = None) -> Path | None:
    cur = Path(start or os.getcwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / CONFIG_NAME).is_file():
            return candidate
    return None


def read_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: str | Path, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def load_config(root: Path) -> dict:
    cfg = read_json(root / CONFIG_NAME)
    if not isinstance(cfg, dict):
        raise ValueError(f"{CONFIG_NAME} 가 객체가 아니다")
    return cfg


def threshold(cfg: dict, key: str) -> int | float:
    return cfg["thresholds"][key]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_platforms(names) -> list[str]:
    """실행 대상(android|ios|web)만 남긴다 — sdk 는 표지라 실행 대상이 아니다."""
    return [p for p in names if p in RUN_PLATFORMS]


def now_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def git(root: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return r.returncode, (r.stdout if r.returncode == 0 else r.stdout + r.stderr)


EXCLUDED_TAGS = ("@manual", "@deprecated", "@quarantine", "@pending-spec")


def tag_expression(platform: str) -> str:
    """플랫폼별 실행 태그 식. 플랫폼 태그 없는 시나리오는 모든 플랫폼에서 돈다."""
    if platform not in RUN_PLATFORMS:
        raise ValueError(f"실행 플랫폼이 아니다: {platform} (android|ios|web)")
    skip = " and ".join(f"not {t}" for t in EXCLUDED_TAGS)
    return f"{skip} and (@{platform} or not ({' or '.join(PLATFORM_TAGS)}))"


def runs_on(tags: list[str], platform: str) -> bool:
    """tag_expression(platform) 이 이 태그 집합을 실행 대상으로 보는가 — 식과 같은 규칙이어야 한다."""
    t = set(tags)
    if t & set(EXCLUDED_TAGS):
        return False
    return f"@{platform}" in t or not (t & set(PLATFORM_TAGS))


# ---- .feature 파서 ---------------------------------------------------------
# Gherkin 키워드는 영어만 지원한다 — 시나리오 이름·step 문장은 어느 언어든 된다.
_TAG_LINE = re.compile(r"^\s*(@\S+(?:\s+@\S+)*)\s*(?:#.*)?$")
_FEATURE = re.compile(r"^\s*Feature:\s*(.*)$")
_SCENARIO = re.compile(r"^\s*(Scenario Outline|Scenario Template|Scenario|Example):\s*(.*)$")
_STOP = re.compile(r"^\s*(Background|Rule|Examples|Scenarios):")


def parse_feature(path: Path, root: Path | None = None) -> list[dict]:
    """[{file, name, tags, line}] — 시나리오의 영구 식별자는 (file, name) 이다."""
    return parse_feature_text(path.read_text(encoding="utf-8"),
                              str(path.relative_to(root)) if root else str(path))


def parse_feature_text(text: str, file: str) -> list[dict]:
    out: list[dict] = []
    feature_tags: list[str] = []
    pending: list[str] = []
    seen_feature = False
    for no, line in enumerate(text.splitlines(), 1):
        m = _TAG_LINE.match(line)
        if m:
            pending.extend(m.group(1).split())
            continue
        if _FEATURE.match(line):
            seen_feature = True
            feature_tags, pending = pending, []
            continue
        s = _SCENARIO.match(line)
        if s and seen_feature:
            out.append({"file": file, "name": s.group(2).strip(),
                        "tags": sorted(set(feature_tags + pending)), "line": no})
            pending = []
            continue
        if _STOP.match(line):
            pending = []
            continue
        if line.strip() and not line.lstrip().startswith("#"):
            # step·description 줄 — 태그 누적은 끊긴다
            pending = []
    return out


def list_scenarios(root: Path, features_dir: str = "features") -> list[dict]:
    out: list[dict] = []
    base = root / features_dir
    for f in sorted(base.rglob("*.feature")) if base.is_dir() else []:
        out.extend(parse_feature(f, root))
    return out


def check_tags(scenarios: list[dict]) -> list[str]:
    """태그 규칙 위반을 사람이 읽을 문장으로 돌려준다."""
    errs = []
    for s in scenarios:
        tags = set(s["tags"])
        where = f"{s['file']}:{s['line']} '{s['name']}'"
        if not any(t.startswith("@REQ-") for t in tags):
            errs.append(f"{where} — @REQ-<id> 태그가 없다")
        if "@sdk" in tags and not ({"@android", "@ios"} & tags):
            errs.append(f"{where} — @sdk 는 @android 또는 @ios 를 함께 달아야 한다 (샘플앱 실행 기기)")
    return errs


# ---- run-state --------------------------------------------------------------
STATE_PATH = ".orchestrator/run-state.json"


def new_state(cfg: dict) -> dict:
    return {
        "schema_version": 1,
        "run_id": now_run_id(),
        "stage": "init",
        "merge_sha": None,
        "platforms": run_platforms(cfg.get("platforms", [])),
        "attempts": {},
        "outcomes": {},
        "history": [],
        "blocked_reason": None,
    }


def load_state(root: Path, cfg: dict) -> dict:
    p = root / STATE_PATH
    return read_json(p) if p.is_file() else new_state(cfg)


def save_state(root: Path, state: dict) -> None:
    write_json(root / STATE_PATH, state)


def set_stage(state: dict, stage: str, note: str = "") -> None:
    state["stage"] = stage
    entry = {"stage": stage, "at": now_iso()}
    if note:
        entry["note"] = note
    state["history"].append(entry)
