#!/usr/bin/env python3
"""Gate G1~G7 — 합격 판정은 LLM 이 아니라 이 스크립트가 한다.

사용:
  python3 -B .qa/scripts/gate.py --agent automation-engineer --base <git-ref>
  python3 -B .qa/scripts/gate.py --agent healer --base <git-ref> --only G3,G5
  python3 -B .qa/scripts/gate.py --agent spec-analyst,scenario-author --base <ref>   # 한 PR 에 여럿

하나라도 fail 이면 exit 1. 결과는 `.orchestrator/gate-report.json` 에 쓴다 (`--report` 로 변경).
`skip` 은 통과가 아니라 "이 실행에서 판정하지 않음" 이다 — 사유가 details 에 남는다.

G1 tsc + eslint · G2 cucumber dry-run JSON 파싱 · G3 Then 의 expect · G4 바뀐 시나리오 N회 연속
통과 · G5 쓰기 범위 diff(healer 는 expect 줄 변경 불가) · G6 @REQ ↔ requirements 양방향 · G7 비밀정보.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _scope_rules as R  # noqa: E402

TITLES = {
    "G1": "컴파일·lint", "G2": "step 정의 매칭(dry-run)", "G3": "Then 단언",
    "G4": "바뀐 시나리오 연속 통과", "G5": "쓰기 범위 diff", "G6": "요구사항 추적성",
    "G7": "비밀정보",
}


def sh(root: Path, cmd: list[str], env: dict | None = None, timeout: int = 1800):
    e = {**os.environ, **(env or {})}
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, env=e, timeout=timeout)
    except FileNotFoundError:
        return 127, f"실행 파일을 찾을 수 없다: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"시간 초과({timeout}s): {' '.join(cmd)}"
    return r.returncode, (r.stdout + r.stderr)


def tail(text: str, n: int = 8) -> list[str]:
    return [ln for ln in text.strip().splitlines() if ln.strip()][-n:]


def need_modules(root: Path) -> str | None:
    if not (root / "node_modules").is_dir():
        return "node_modules 가 없다 — `npm ci` 를 먼저 실행한다"
    return None


# ---- G1 ---------------------------------------------------------------------
def g1(root, args, cfg):
    if (m := need_modules(root)):
        return "fail", [m]
    details = []
    rc, out = sh(root, ["npx", "--no-install", "tsc", "--noEmit"])
    if rc != 0:
        details += ["tsc --noEmit 실패:"] + tail(out, 12)
    rc, out = sh(root, ["npx", "--no-install", "eslint", "."])
    if rc != 0:
        details += ["eslint 오류:"] + tail(out, 12)
    return ("fail", details) if details else ("pass", [])


# ---- G2 ---------------------------------------------------------------------
def g2(root, args, cfg):
    if (m := need_modules(root)):
        return "fail", [m]
    out_json = root / "reports" / "gate" / "dry-run.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.unlink(missing_ok=True)
    rc, out = sh(root, ["npx", "--no-install", "cucumber-js", "--dry-run",
                        "--format", f"json:{out_json.relative_to(root)}"],
                 env={"NODE_OPTIONS": "--import tsx"})
    # 종료 코드는 믿지 않는다 — 리포트 JSON 을 파싱한다. 리포트가 없으면 판정 불가라 fail.
    try:
        report = C.read_json(out_json)
    except (OSError, ValueError):
        return "fail", ["dry-run 리포트(JSON)를 만들지 못했다:"] + tail(out, 10)
    bad = []
    for feat in report:
        for el in feat.get("elements", []):
            if el.get("type") not in ("scenario", None):
                continue
            for st in el.get("steps", []):
                status = (st.get("result") or {}).get("status")
                if status in ("undefined", "ambiguous", "pending"):
                    bad.append(f"{feat.get('uri')} '{el.get('name')}' — {status}: "
                               f"{st.get('keyword', '').strip()} {st.get('name')}")
    return ("fail", bad[:40]) if bad else ("pass", [])


# ---- G3 ---------------------------------------------------------------------
def mask(src: str) -> str:
    """주석·문자열·정규식 리터럴 내용을 공백으로 가린다(길이·줄바꿈 보존). 따옴표는 남긴다."""
    out = list(src)
    i, n = 0, len(src)
    prev = ""  # 직전 비공백 문자 — 정규식 리터럴 판별용
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            while i < n and src[i] != "\n":
                out[i] = " "
                i += 1
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if src[k] != "\n":
                    out[k] = " "
            i = j
            continue
        if c in "'\"`":
            q, i = c, i + 1
            while i < n and src[i] != q:
                if src[i] == "\\":
                    if src[i + 1:i + 2] != "\n":
                        out[i] = " "
                    i += 1
                if i < n and src[i] != "\n":
                    out[i] = " "
                i += 1
            i += 1
            prev = q
            continue
        if c == "/" and prev in ("", "(", ",", "=", ":", "[", "!", "&", "|", "?", "{", "}", ";"):
            j, in_cls = i + 1, False
            while j < n and src[j] != "\n":
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "[":
                    in_cls = True
                elif src[j] == "]":
                    in_cls = False
                elif src[j] == "/" and not in_cls:
                    break
                j += 1
            for k in range(i + 1, min(j, n)):
                out[k] = " "
            i = j + 1
            prev = "/"
            continue
        if not c.isspace():
            prev = c
        i += 1
    return "".join(out)


def matching_paren(masked: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(masked)):
        if masked[i] == "(":
            depth += 1
        elif masked[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


THEN_RE = re.compile(r"(?<![\w.$])Then\s*\(")
EXPECT_CALL_RE = re.compile(r"\bexpect\s*[(.]")


def then_without_expect(src: str) -> list[tuple[int, str]]:
    masked = mask(src)
    bad = []
    for m in THEN_RE.finditer(masked):
        open_idx = m.end() - 1
        close = matching_paren(masked, open_idx)
        line = src.count("\n", 0, m.start()) + 1
        body = masked[open_idx:close + 1] if close >= 0 else masked[open_idx:]
        if not EXPECT_CALL_RE.search(body):
            text = re.match(r"\s*(['\"`/])(.*?)\1", src[open_idx + 1:], re.S)
            label = " ".join(text.group(2).split())[:60] if text else "?"
            bad.append((line, label))
    return bad


def g3(root, args, cfg):
    steps = root / "src" / "steps"
    bad = []
    for f in sorted(steps.rglob("*.ts")) if steps.is_dir() else []:
        for line, label in then_without_expect(f.read_text(encoding="utf-8")):
            bad.append(f"{f.relative_to(root)}:{line} Then '{label}' — expect 단언이 없다")
    return ("fail", bad) if bad else ("pass", [])


# ---- 변경 파일 -------------------------------------------------------------
def changed_paths(root: Path, base: str | None) -> list[str]:
    paths: set[str] = set()
    if base:
        rc, out = C.git(root, "diff", "--name-only", base)
        if rc != 0:
            raise RuntimeError(f"git diff {base} 실패: {out.strip()}")
        paths |= {p for p in out.splitlines() if p}
    rc, out = C.git(root, "ls-files", "--others", "--exclude-standard")
    if rc == 0:
        paths |= {p for p in out.splitlines() if p}
    return sorted(paths)


# ---- G4 ---------------------------------------------------------------------
def g4(root, args, cfg):
    base = args.changed_base or args.base
    if not base:
        return "skip", ["--base 가 없어 바뀐 시나리오를 알 수 없다"]
    feats = [p for p in changed_paths(root, base) if p.startswith("features/") and p.endswith(".feature")]
    feats = [p for p in feats if (root / p).is_file()]
    if not feats:
        return "skip", ["바뀐 .feature 없음"]
    platforms = C.run_platforms(args.platform.split(",") if args.platform else cfg["platforms"])
    repeat = args.repeat or C.threshold(cfg, "gate_repeat")
    run_id = f"gate-{C.now_run_id()}"
    # 플랫폼마다 그 플랫폼에서 실제로 도는 시나리오가 있는 파일만 넘긴다 — 태그 식이 전부 거르면 러너가
    # 0개를 돌리고 "통과"로 끝나 증거 없는 통과가 된다.
    changed = [s for f in feats for s in C.parse_feature(root / f, root)]
    details, ran, skipped = [], [], []
    for p in platforms:
        files = sorted({s["file"] for s in changed if C.runs_on(s["tags"], p)})
        if not files:
            skipped.append(p)
            continue
        rc, out = sh(root, [sys.executable, "-B", str(Path(__file__).resolve().parent / "run.py"),
                            "--platform", p, "--features", ",".join(files),
                            "--repeat", str(repeat), "--run-id", run_id])
        ran.append(p)
        if rc != 0:
            details += [f"{p}: {repeat}회 연속 통과 실패 (reports/{run_id}/{p}/)"] + tail(out, 6)
    if details:
        return "fail", details
    if not ran:
        return "skip", ["바뀐 시나리오 중 실행 대상 플랫폼에서 도는 것이 없다 (@manual·@pending-spec 등)"]
    note = f" · 해당 시나리오 없어 건너뜀: {', '.join(skipped)}" if skipped else ""
    return "pass", [f"{repeat}회 연속 통과: {', '.join(ran)}{note}"]


# ---- G5 ---------------------------------------------------------------------
def g5(root, args, cfg):
    if not args.agent:
        return "skip", ["--agent 가 없어 쓰기 범위를 알 수 없다"]
    try:
        agents = R.parse_agents(args.agent)
        paths = changed_paths(root, args.base)
    except (ValueError, RuntimeError) as exc:
        return "fail", [str(exc)]
    details = R.violations_any(agents, paths)
    if agents == ["healer"]:
        hits = []
        if args.base:
            rc, diff = C.git(root, "diff", "-U0", args.base, "--", "src/pages")
            hits = R.healer_expect_lines(diff) if rc == 0 else []
        rc, untracked = C.git(root, "ls-files", "--others", "--exclude-standard", "--", "src/pages")
        for rel in untracked.splitlines() if rc == 0 else []:
            for ln in (root / rel).read_text(encoding="utf-8", errors="replace").splitlines():
                if R.EXPECT_RE.search(ln):
                    hits.append(f"+{ln}")
        details += [f"healer 가 expect 줄을 바꿨다: {h.strip()[:100]}" for h in hits]
    return ("fail", details) if details else ("pass", [f"{'+'.join(agents)}: 변경 {len(paths)}개 모두 범위 안"])


# ---- G6 ---------------------------------------------------------------------
def g6(root, args, cfg):
    req_path = root / "docs" / "requirements" / "requirements.json"
    try:
        reqs = C.read_json(req_path)
        ids = {r["id"] for r in reqs["requirements"]}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return "fail", [f"docs/requirements/requirements.json 을 읽지 못했다: {exc}"]
    scenarios = C.list_scenarios(root)
    details = C.check_tags(scenarios)
    used: set[str] = set()
    for s in scenarios:
        for t in s["tags"]:
            if t.startswith("@REQ-"):
                used.add(t[1:])
                if t[1:] not in ids:
                    details.append(f"{s['file']}:{s['line']} '{s['name']}' — {t} 가 requirements.json 에 없다")
    for missing in sorted(ids - used):
        details.append(f"{missing} — 시나리오가 없다")
    return ("fail", details) if details else ("pass", [f"요구사항 {len(ids)}개 ↔ 시나리오 {len(scenarios)}개"])


# ---- G7 ---------------------------------------------------------------------
CRED_RE = re.compile(
    r"""(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|token)\b"""
    r"""\s*[:=]\s*['"](?![$<{])[^'"\s]{8,}['"]""")
SECRET_PATTERNS = [
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("hard-coded credential", CRED_RE),
]
# Page Object 의 `loginPassword = '[data-testid="login-password"]'` 같은 선택자는 비밀이 아니다.
# 값이 선택자 모양(접두어·속성 대괄호·경로)이면 건너뛴다. 접근성 id 문자열(`'login-password'`)은 구분할 수
# 없어 의심으로 남는다 — 그런 필드는 `passwordInput` 처럼 이름을 바꾸면 된다 (규칙은 \bpassword\b 만 본다).
_SELECTOR_VALUE = re.compile(r"""^(?:[\[#.~(/]|-ios |-android |android=|id=|css=|xpath=)""")
_ASSIGNED_VALUE = re.compile(r"""[:=]\s*(['"])((?:(?!\1).)*)\1""")


def _is_selector_hit(rx: re.Pattern, line: str) -> bool:
    if rx is not CRED_RE:
        return False
    m = _ASSIGNED_VALUE.search(line)
    return bool(m) and bool(_SELECTOR_VALUE.search(m.group(2)))


SKIP_DIRS = {".git", "node_modules", "reports", "triage"}
SKIP_FILES = {".env.example", "package-lock.json"}


def g7(root, args, cfg):
    rc, out = C.git(root, "ls-files", "--cached", "--others", "--exclude-standard")
    files = sorted(set(out.splitlines())) if rc == 0 else [
        str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]
    if args.base:
        only = set(changed_paths(root, args.base))
        files = [f for f in files if f in only]
    hits = []
    for rel in files:
        p = root / rel
        if set(Path(rel).parts) & SKIP_DIRS or p.name in SKIP_FILES or not p.is_file():
            continue
        try:
            if p.stat().st_size > 1_000_000:
                continue
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for no, line in enumerate(text.splitlines(), 1):
            for label, rx in SECRET_PATTERNS:
                if rx.search(line) and not _is_selector_hit(rx, line):
                    hits.append(f"{rel}:{no} — {label} 의심 (값은 환경 변수로 옮긴다)")
    return ("fail", hits[:40]) if hits else ("pass", [f"{len(files)}개 파일 검사"])


GATES = {"G1": g1, "G2": g2, "G3": g3, "G4": g4, "G5": g5, "G6": g6, "G7": g7}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Gate G1~G7")
    ap.add_argument("--agent", help="변경을 만든 에이전트 (G5 쓰기 범위)")
    ap.add_argument("--base", help="이 ref 대비 변경만 본다 (G4·G5·G7)")
    ap.add_argument("--changed-base", help="G4 만의 기준 ref — '바뀐 시나리오'를 이 ref 대비로 센다 "
                    "(머지 뒤 단계에서는 머지 커밋의 첫 부모)")
    ap.add_argument("--platform", help="G4 대상 플랫폼, 쉼표 구분 (기본: qa.config.json 의 실행 플랫폼)")
    ap.add_argument("--repeat", type=int, help="G4 연속 통과 횟수 (기본: thresholds.gate_repeat)")
    ap.add_argument("--only", help="실행할 Gate, 쉼표 구분 (예: G3,G5)")
    ap.add_argument("--report", help="리포트 경로 (기본 .orchestrator/gate-report.json)")
    args = ap.parse_args(argv)

    root = C.find_root()
    if root is None:
        print("qa.config.json 을 찾지 못했다 — qa-init 으로 만든 저장소에서 실행한다", file=sys.stderr)
        return 2
    cfg = C.load_config(root)
    wanted = [g.strip().upper() for g in args.only.split(",")] if args.only else list(GATES)
    unknown = [g for g in wanted if g not in GATES]
    if unknown:
        print(f"알 수 없는 Gate: {unknown}", file=sys.stderr)
        return 2

    results = []
    for gid in wanted:
        try:
            status, details = GATES[gid](root, args, cfg)
        except Exception as exc:  # noqa: BLE001 — 판정 불능은 통과가 아니다
            status, details = "fail", [f"Gate 실행 오류: {type(exc).__name__}: {exc}"]
        results.append({"id": gid, "status": status, "details": details})
        mark = {"pass": "✓", "fail": "✗", "skip": "-"}[status]
        print(f"{mark} {gid} {TITLES[gid]} — {status}")
        for d in details[:12]:
            print(f"    {d}")

    passed = all(r["status"] != "fail" for r in results)
    report = {"schema_version": 1, "agent": args.agent or "", "base": args.base,
              "at": C.now_iso(),
              "results": results, "passed": passed}
    C.write_json(root / (args.report or ".orchestrator/gate-report.json"), report)
    print("Gate " + ("통과" if passed else "반려"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
