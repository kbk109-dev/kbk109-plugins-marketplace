#!/usr/bin/env python3
"""Orchestrator 전이 판정 — 결과 파일을 전이표에 대어 다음 행동을 JSON 으로 낸다. 자유 판단이 없다.

사용 (서비스 저장소에서, cwd 는 그 안):
  python3 -B "${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/scripts/transition.py" next [--until scenarios]
  python3 -B ".../transition.py" next --flow regression --run-id <run-id> [--release]
  python3 -B ".../transition.py" reset                     # 새 run 시작 (qa-scenario·qa-bootstrap 첫 단계)
  python3 -B ".../transition.py" attempt <key>             # 에이전트를 부르기 직전에 호출
  python3 -B ".../transition.py" record <key> <value>      # heal/rerun 결과 기록 (healed|heal-failed|rerun-passed|rerun-failed|dispatched)

`next` 는 읽기 전용이 아니다: 단계 완료 조건을 파일로 확인해 .orchestrator/run-state.json 의
stage 를 앞으로만 옮긴다(되돌리지 않는다). 시도 횟수 상한은 qa.config.json thresholds.rewrite_max.
출력 action: invoke-agent · run-script · merge · await-approval · rerun · blocked · done
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def find_root() -> Path:
    cur = Path.cwd().resolve()
    for c in (cur, *cur.parents):
        if (c / "qa.config.json").is_file():
            return c
    print(json.dumps({"action": "blocked", "reason": "qa.config.json 을 찾지 못했다 — qa-init 으로 만든 저장소에서 실행한다"},
                     ensure_ascii=False))
    sys.exit(1)


ROOT = find_root()
sys.path.insert(0, str(ROOT / ".qa" / "scripts"))
import _common as C  # noqa: E402
import _scope_rules as R  # noqa: E402
import validate_schema as V  # noqa: E402

PY = ["python3", "-B"]
GATE = PY + [".qa/scripts/gate.py"]
AUTHORS = "spec-analyst,scenario-author"            # features PR(시나리오 PR) 한 개에 실리는 두 에이전트의 산출물
BUILDERS = "screen-explorer,automation-engineer"    # 코드 PR 의 diff 에는 screen-explorer 가 쓴 exploration/ 도 들어 있다


def schema_errors(schema: str, rel: str):
    """None=파일 없음, []=유효, [..]=위반."""
    p = ROOT / rel
    if not p.is_file():
        return None
    try:
        data = C.read_json(p)
        sch = C.read_json(V.resolve_schema(schema))
    except (OSError, ValueError) as exc:
        return [f"{rel} 를 읽지 못했다: {exc}"]
    return V.validate(data, sch)


def gate_report() -> dict | None:
    p = ROOT / ".orchestrator" / "gate-report.json"
    try:
        return C.read_json(p) if p.is_file() else None
    except ValueError:
        return None


def gate_failures(rep: dict) -> list[str]:
    return [f"{r['id']}: {d}" for r in rep["results"] if r["status"] == "fail" for d in r["details"]]


def report_ok(rep: dict | None, agent: str, base: str | None, need: tuple[str, ...], soft: tuple[str, ...] = ()) -> bool:
    """need 의 Gate 가 모두 pass(soft 는 skip 도 허용) 이고, 같은 에이전트·같은 기준으로 돌린 리포트인가."""
    if not rep or not rep.get("passed") or rep.get("agent") != agent:
        return False
    if base is not None and rep.get("base") != base:
        return False
    got = {r["id"]: r["status"] for r in rep["results"]}
    return all(got.get(g) == "pass" or (g in soft and got.get(g) == "skip") for g in need)


def head_ref() -> str | None:
    """번들을 만드는 시점의 HEAD — 에이전트가 직접 커밋해도 Gate 의 기준이 흔들리지 않게 번들에 박는다."""
    rc, out = C.git(ROOT, "rev-parse", "HEAD")
    return out.strip() if rc == 0 else None


def bundle(agent: str, step: str, state: dict, cfg: dict, inputs: list, outputs: list, previous: list[str],
           then: list | None = None, extra: dict | None = None) -> dict:
    return {
        "action": "invoke-agent", "agent": f"bdd-qa-automation:{agent}", "step": step,
        "attempt": state["attempts"].get(step, 0) + 1, "max_attempts": C.threshold(cfg, "rewrite_max"),
        "base_ref": head_ref(), "platforms": state["platforms"], "inputs": inputs, "outputs": outputs,
        "write_scope": list(R.AGENT_SCOPES[agent]), "human_only": list(R.HUMAN_ONLY),
        # commit-agent 규칙이 있으면 에이전트에게 Agent 도구가 없고 게이트가 서브에이전트 커밋도 막으므로 위임한다
        "commit": "delegate" if (ROOT / ".claude" / "rules" / "commit-agent.md").is_file() else "self",
        "previous_failures": previous[:30], "then": then or [],
        **(extra or {}),
    }


def blocking_gaps(screen_map: dict) -> list[dict]:
    """코드 작성을 막는 gap 만 — 요소 자체를 읽지 못한 것. 임시 locator(xpath 등)가 screen-map 에 있으면 진행을 막지 않는다."""
    have = {(s["id"], e["name"]) for s in screen_map["screens"] for e in s["elements"]}
    return [g for g in screen_map["gaps"] if (g["screen"], g["element"]) not in have]


def blocked(state: dict, reason: str) -> dict:
    state["blocked_reason"] = reason
    C.set_stage(state, "blocked", reason)
    return {"action": "blocked", "reason": reason}


# ---- build: init → requirements → scenarios → merged → explored → implemented -----------------------
def build(cfg: dict, state: dict, until: str | None) -> dict:
    lim = C.threshold(cfg, "rewrite_max")
    att = state["attempts"]
    while True:
        s = state["stage"]
        if s == "blocked":
            return {"action": "blocked", "reason": state.get("blocked_reason")}
        if until and s == until:
            return {"action": "await-approval", "stage": s,
                    "message": "features PR 이 열려 있다. QA 가 /bdd-qa-automation:qa-build 를 실행하는 것이 승인이다"}
        if s == "init":
            errs = schema_errors("requirements", "docs/requirements/requirements.json")
            if errs == [] and att.get("requirements", 0) >= 1:  # 이번 run 에서 한 번은 분석했어야 한다
                C.set_stage(state, "requirements")
                continue
            if att.get("requirements", 0) >= lim:
                return blocked(state, f"requirements.json 이 {lim}회 시도 뒤에도 유효하지 않다: {(errs or ['없음'])[:3]}")
            return bundle("spec-analyst", "requirements", state, cfg,
                          ["prd/", "docs/requirements/sheet-mapping.json (TC 시트일 때)"],
                          ["docs/requirements/requirements.json", "docs/tc-mapping.csv"], errs or [],
                          then=PY + [".qa/scripts/validate_schema.py", "requirements", "docs/requirements/requirements.json"])
        if s == "requirements":
            gate = GATE + ["--agent", AUTHORS, "--base", "<기준 브랜치>", "--only", "G5,G6,G7"]
            rep = gate_report()
            feats = (ROOT / "features").is_dir() and any((ROOT / "features").rglob("*.feature"))
            if att.get("scenarios", 0) >= 1 and report_ok(rep, AUTHORS, None, ("G5", "G6", "G7")):
                C.set_stage(state, "scenarios")
                continue
            if feats and att.get("scenarios", 0) and (rep is None or rep.get("agent") != AUTHORS):
                return {"action": "run-script", "cmd": gate, "note": "<기준 브랜치> 는 features PR 의 base ref 로 바꾼다"}
            if att.get("scenarios", 0) >= lim:
                return blocked(state, f"시나리오가 {lim}회 시도 뒤에도 Gate 를 통과하지 못했다: {(gate_failures(rep) if rep else ['리포트 없음'])[:3]}")
            return bundle("scenario-author", "scenarios", state, cfg,
                          ["docs/requirements/requirements.json", "prd/"], ["features/", "coverage/coverage.md"],
                          gate_failures(rep) if rep else [], then=gate)
        if s == "scenarios":
            if state.get("merge_sha"):
                C.set_stage(state, "merged")
                continue
            return {"action": "merge", "message": "qa-build 가 '이 PR 을 승인하고 머지합니다' 를 보여 주고 확인받은 뒤 merge.py 를 실행한다",
                    "cmd": PY + [".qa/scripts/merge.py", "--pr", "<N>"]}
        if s == "merged":
            todo, failures, gaps, soft = [], [], [], []
            for p in state["platforms"]:
                rel = f"exploration/{p}/screen-map.json"
                errs = schema_errors("screen-map", rel)
                if errs:
                    failures += [f"[{p}] {e}" for e in errs]
                if errs is None or errs or att.get("explore", 0) == 0:  # 이번 run 에서 한 번은 탐색해 지도를 갱신한다
                    todo.append(p)
                else:
                    sm = C.read_json(ROOT / rel)
                    hard = blocking_gaps(sm)
                    gaps += [f"[{p}] {g['screen']}/{g['element']}: {g['reason']}" for g in hard]
                    soft += [f"[{p}] {g['screen']}/{g['element']}" for g in sm["gaps"] if g not in hard]
            if "web" in todo:
                req = ROOT / "exploration" / "web" / "requests.json"
                snaps = ROOT / "exploration" / "web" / "snapshots"
                if req.is_file():
                    want = [r["screen"] for r in C.read_json(req).get("requests", [])]
                    if any(not (snaps / f"{w}.html").is_file() for w in want):
                        return {"action": "run-script", "cmd": ["npx", "--no-install", "tsx", ".qa/scripts/snapshot_web.ts"],
                                "note": "웹 화면 스냅샷을 만든다 (QA_BASE_URL 필요). 끝나면 screen-explorer 를 2차로 부른다"}
            if todo:
                if att.get("explore", 0) >= lim * len(state["platforms"]):
                    return blocked(state, f"screen-map 이 시도 상한({lim}회/플랫폼) 뒤에도 유효하지 않다: {failures[:3]}")
                return bundle("screen-explorer", "explore", state, cfg,
                              ["features/", "docs/requirements/requirements.json"],
                              [f"exploration/{p}/screen-map.json" for p in todo], failures,
                              then=PY + [".qa/scripts/validate_schema.py", "screen-map", "<screen-map.json>"],
                              extra={"explore_platforms": todo,
                                     "web_two_pass": "web" in todo,
                                     "web_pass": 2 if (ROOT / "exploration/web/requests.json").is_file() else 1})
            if gaps:
                return blocked(state, "접근성 식별자 gap — 개발팀 요청이 필요하다 (exploration/<플랫폼>/gap-report.md): " + "; ".join(gaps[:5]))
            if soft:  # 임시 locator 로 진행하는 gap — 최종 보고에 남긴다
                state["soft_gaps"] = soft
            C.set_stage(state, "explored")
            continue
        if s == "explored":
            sha = state.get("merge_sha")
            who = BUILDERS  # 두 에이전트 범위의 합으로 본다
            full = GATE + ["--agent", who, "--base", sha, "--changed-base", f"{sha}^1"]
            fast = full + ["--only", "G1,G2,G3,G5,G6,G7"]  # 에이전트가 돌린다. G4 는 기기가 필요해 Orchestrator 가 돈다
            rep = gate_report()
            if att.get("implement", 0) and report_ok(rep, who, sha, ("G1", "G2", "G3", "G4", "G5", "G6", "G7"), soft=("G4",)):
                C.set_stage(state, "implemented")
                continue
            mine = rep if rep and rep.get("agent") == who else None
            ran = {r["id"]: r["status"] for r in mine["results"]} if mine and mine.get("base") == sha else {}
            if att.get("implement", 0) and "G4" not in ran and all(ran.get(g) == "pass" for g in ("G1", "G2", "G3", "G5", "G6", "G7")):
                return {"action": "run-script", "cmd": full,
                        "note": "전 Gate(G4 포함) 를 한 번 돌린다 — 바뀐 시나리오를 실제 기기·브라우저에서 연속 실행한다. 이 결과가 합격 판정이다"}
            if att.get("implement", 0) >= lim:
                return blocked(state, f"코드가 {lim}회 시도 뒤에도 Gate 를 통과하지 못했다: {(gate_failures(rep) if rep else ['리포트 없음'])[:3]}")
            return bundle("automation-engineer", "implement", state, cfg,
                          ["features/", *[f"exploration/{p}/screen-map.json" for p in state["platforms"]]],
                          ["src/steps/", "src/pages/", "src/fixtures/"],
                          gate_failures(mine) if mine else [], then=fast)
        if s == "implemented":
            return {"action": "done", "message": "build 완료 — 코드 PR 은 사람이 머지한다. 회귀는 CI(run.py)가 돈다"}
        return blocked(state, f"알 수 없는 stage: {s}")


# ---- regression: run → fingerprint → triage → heal/rerun → dispatch -----------------------------------
def regression(cfg: dict, state: dict, run_id: str, release: bool) -> dict:
    lim = C.threshold(cfg, "rewrite_max")
    att, out = state["attempts"], state.setdefault("outcomes", {})
    rd = f"reports/{run_id}"
    errs = schema_errors("fingerprints", f"{rd}/fingerprints.json")
    if errs is None:
        return {"action": "run-script", "cmd": PY + [".qa/scripts/fingerprint.py", "--run-dir", rd],
                "note": f"{rd}/<platform>/cucumber.json 이 없으면 먼저 run.py --platform <p> --run-id {run_id} 를 돈다"}
    if errs:
        return blocked(state, f"fingerprints.json 이 유효하지 않다: {errs[:3]}")
    fps = C.read_json(ROOT / rd / "fingerprints.json")
    if fps["totals"]["failed"] == 0:
        return {"action": "done", "message": "실패 없음"}
    key = f"triage:{run_id}"
    t_rel = f"triage/{run_id}/triage.json"
    terrs = schema_errors("triage", t_rel)
    if terrs != []:
        if att.get(key, 0) >= lim:
            return blocked(state, f"triage.json 이 {lim}회 시도 뒤에도 유효하지 않다: {(terrs or ['없음'])[:3]}")
        return bundle("triage-analyst", key, state, cfg, [f"{rd}/fingerprints.json", f"{rd}/"], [t_rel, f"triage/{run_id}/rca/"],
                      terrs or [], then=PY + [".qa/scripts/validate_schema.py", "triage", t_rel],
                      extra={"run_id": run_id, "release_run": release})
    tri = C.read_json(ROOT / t_rel)
    by_fp = {g["fingerprint"]: g for g in fps["groups"]}
    for g in tri["groups"]:
        fp, cat = g["fingerprint"], g["category"]
        done_key = f"{run_id}:{fp}"
        scenarios = by_fp.get(fp, {}).get("scenarios", [])
        if cat == "locator-drift" and out.get(done_key) not in ("healed", "heal-failed"):
            if att.get(f"heal:{done_key}", 0) >= lim:
                out[done_key] = "heal-failed"
                continue
            return bundle("healer", f"heal:{done_key}", state, cfg,
                          [t_rel, f"triage/{run_id}/rca/", "src/pages/", f"{rd}/"], ["src/pages/", f"heal/{run_id}/{fp}/heal-report.md"],
                          [], then=GATE + ["--agent", "healer", "--base", head_ref() or "HEAD", "--only", "G1,G2,G3,G5,G7"],
                          extra={"fingerprint": fp, "scenarios": scenarios,
                                     "verify": "healer 가 돌아오면 run.py --repeat 로 해당 시나리오를 다시 돌리고 "
                                               "transition.py record <run>:<fp> healed|heal-failed"})
        if cat in ("flaky", "env") and done_key not in out:
            cap = C.threshold(cfg, "flaky_rerun_max") if cat == "flaky" else 1
            if att.get(f"rerun:{done_key}", 0) < cap:
                return {"action": "rerun", "fingerprint": fp, "category": cat, "remaining": cap - att.get(f"rerun:{done_key}", 0),
                        "scenarios": scenarios,
                        "note": "재실행 결과는 통과 판정에 쓰지 않는다 — triage 근거로만 기록한다"}
            out[done_key] = "rerun-passed" if cat == "flaky" else "rerun-failed"
    if out.get(f"dispatch:{run_id}") != "dispatched":
        cmd = PY + [".qa/scripts/dispatch.py", "--triage", t_rel]
        return {"action": "run-script", "cmd": cmd, "then_record": f"dispatch:{run_id} dispatched"}
    return {"action": "done", "message": "triage·복구·결함 등록까지 끝났다"}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("next")
    n.add_argument("--flow", choices=("build", "regression"), default="build")
    n.add_argument("--run-id")
    n.add_argument("--until", choices=("scenarios",))
    n.add_argument("--release", action="store_true")
    sub.add_parser("reset")
    a = sub.add_parser("attempt")
    a.add_argument("key")
    r = sub.add_parser("record")
    r.add_argument("key")
    r.add_argument("value")
    args = ap.parse_args(argv)

    cfg = C.load_config(ROOT)
    state = C.load_state(ROOT, cfg)
    if args.cmd == "reset":  # 새 run — 이전 상태는 .orchestrator/history/ 로 보관한다
        old = ROOT / C.STATE_PATH
        if old.is_file():
            C.write_json(ROOT / ".orchestrator" / "history" / f"{state['run_id']}.json", state)
        state = C.new_state(cfg)
        res = {"reset": True, "run_id": state["run_id"]}
    elif args.cmd == "attempt":
        state["attempts"][args.key] = state["attempts"].get(args.key, 0) + 1
        res = {"key": args.key, "attempts": state["attempts"][args.key]}
    elif args.cmd == "record":
        state.setdefault("outcomes", {})[args.key] = args.value
        res = {"key": args.key, "outcome": args.value}
    elif args.flow == "build":
        res = build(cfg, state, args.until)
    else:
        if not args.run_id:
            print("--flow regression 에는 --run-id 가 필요하다", file=sys.stderr)
            return 2
        res = regression(cfg, state, args.run_id, args.release)
    C.save_state(ROOT, state)
    res["stage"] = state["stage"]
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("action") != "blocked" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
