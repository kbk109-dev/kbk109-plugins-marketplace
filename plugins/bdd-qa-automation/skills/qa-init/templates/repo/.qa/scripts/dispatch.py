#!/usr/bin/env python3
"""D Dispatcher — triage.json 을 라우팅 표대로 Jira 이슈로 옮긴다. 수신자·이슈 유형은 표가 정한다.

사용:
  python3 -B .qa/scripts/dispatch.py --triage triage/<run-id>/triage.json [--dry-run] [--no-manual]

- 라우팅 표는 qa.config.json 의 dispatch.routes 다. LLM 이 이슈 유형을 고르지 않는다.
  product-defect·env·unknown 이 이슈가 된다. flaky(quarantine 제안은 triage.json 에만 남는다)와
  locator-drift(healer 몫)는 이슈를 만들지 않는다. env 는 triage.json 의 repeats 가
  routes.env.min_repeats 이상일 때만 이슈로 올린다 ("반복되면 인프라 티켓").
- 같은 지문의 열린 이슈(label qa-fp-<지문>)가 있으면 새로 만들지 않고 코멘트만 단다.
- @manual 시나리오는 결함이 아니라 실행 기록이다: run-id 마다 이슈 하나(label qa-run-<run-id>),
  이슈 유형은 routes.manual 의 것이다. --no-manual 로 끈다.
- 접속 정보는 환경 변수로만 받는다: JIRA_BASE_URL · JIRA_USER · JIRA_TOKEN (Jira Cloud 기본 인증).
  프로젝트 키는 qa.config.json 의 dispatch.project (비밀이 아니다).
- --dry-run 은 네트워크 없이 계획만 JSON 으로 출력한다 (기존 이슈 조회는 건너뛴다).
알림 채널(Slack 등)은 만들지 않았다.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

TICKET_CATEGORIES = ("product-defect", "env", "unknown")


def adf(text: str) -> dict:
    """Jira v3 의 description·comment 본문은 ADF 다. 문단 단위의 최소 문서를 만든다."""
    paras = [p.strip("\n") for p in text.split("\n\n") if p.strip()]
    return {"type": "doc", "version": 1, "content": [
        {"type": "paragraph", "content": [{"type": "text", "text": p}]} for p in paras]}


class Jira:
    def __init__(self) -> None:
        self.base = os.environ["JIRA_BASE_URL"].rstrip("/")
        token = base64.b64encode(f"{os.environ['JIRA_USER']}:{os.environ['JIRA_TOKEN']}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "Accept": "application/json",
                        "Content-Type": "application/json"}

    def call(self, method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(self.base + path, method=method, headers=self.headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Jira {method} {path} → HTTP {exc.code}: {exc.read()[:300]!r}") from exc
        return json.loads(raw) if raw else {}

    def find_open(self, project: str, label: str) -> str | None:
        jql = f'project = "{project}" AND labels = "{label}" AND statusCategory != Done'
        res = self.call("GET", "/rest/api/3/search/jql?" + urllib.parse.urlencode(
            {"jql": jql, "fields": "key", "maxResults": 1}))
        issues = res.get("issues", [])
        return issues[0]["key"] if issues else None

    def create(self, project: str, issue_type: str, summary: str, description: str, labels: list[str]) -> str:
        res = self.call("POST", "/rest/api/3/issue", {"fields": {
            "project": {"key": project}, "issuetype": {"name": issue_type},
            "summary": summary[:250], "description": adf(description), "labels": labels}})
        return res["key"]

    def comment(self, key: str, text: str) -> None:
        self.call("POST", f"/rest/api/3/issue/{key}/comment", {"body": adf(text)})


def describe(group: dict, fp_group: dict | None, run_id: str) -> str:
    lines = [f"run: {run_id}", f"분류: {group['category']} (확신도 {group['confidence']})",
             f"원인 가설: {group['hypothesis']}", "근거:"] + [f"- {e}" for e in group["evidence"]]
    if group.get("suggested_action"):
        lines += ["", f"제안(적용은 개발팀 판단): {group['suggested_action']}"]
    if group.get("rca"):
        lines += ["", f"RCA 초안: {group['rca']}"]
    if fp_group:
        lines += ["", f"실패 step: {fp_group['step']}", f"오류: {fp_group['error']}", f"화면: {fp_group['screen']}",
                  f"영향 시나리오 {fp_group['count']}개:"]
        lines += [f"- [{s['platform']}] {s['feature']} — {s['name']}" for s in fp_group["scenarios"][:20]]
    return "\n".join(lines)


def plan(cfg: dict, triage: dict, fps: dict, root: Path, manual: bool) -> list[dict]:
    routes = cfg["dispatch"]["routes"]
    by_fp = {g["fingerprint"]: g for g in fps.get("groups", [])}
    items: list[dict] = []
    for g in triage["groups"]:
        cat = g["category"]
        route = routes.get(cat)
        if cat not in TICKET_CATEGORIES or route is None:
            items.append({"kind": "group", "fingerprint": g["fingerprint"], "category": cat,
                          "action": "none", "reason": "이 분류는 이슈를 만들지 않는다"})
            continue
        min_rep = route.get("min_repeats", 1)
        if g.get("repeats", 1) < min_rep:
            items.append({"kind": "group", "fingerprint": g["fingerprint"], "category": cat, "action": "none",
                          "reason": f"반복 {g.get('repeats', 1)}회 < {min_rep}회"})
            continue
        fp_group = by_fp.get(g["fingerprint"])
        title = (fp_group["step"] + " — " + fp_group["error"]) if fp_group else g["hypothesis"]
        items.append({"kind": "group", "fingerprint": g["fingerprint"], "category": cat, "action": "ticket",
                      "issue_type": route["issue_type"], "labels": route["labels"] + [f"qa-fp-{g['fingerprint']}"],
                      "summary": f"[QA][{cat}] {title}", "description": describe(g, fp_group, triage["run_id"])})
    if manual and "manual" in routes:
        scen = [s for s in C.list_scenarios(root) if "@manual" in s["tags"] and "@deprecated" not in s["tags"]]
        if scen:
            run_id = triage["run_id"]
            items.append({"kind": "manual", "action": "ticket", "issue_type": routes["manual"]["issue_type"],
                          "labels": routes["manual"]["labels"] + [f"qa-run-{run_id}"],
                          "match_label": f"qa-run-{run_id}", "summary": f"[QA][manual] 수동 검증 {run_id}",
                          "description": "사람 판단이 필요한 시나리오:\n" + "\n".join(
                              f"- {s['file']} — {s['name']}" for s in scen)})
    return items


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--triage", required=True)
    ap.add_argument("--fingerprints", help="기본: reports/<run-id>/fingerprints.json")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-manual", action="store_true")
    args = ap.parse_args(argv)

    root = C.find_root()
    if root is None:
        print("qa.config.json 을 찾지 못했다", file=sys.stderr)
        return 2
    cfg = C.load_config(root)
    try:
        triage = C.read_json(root / args.triage)
        fp_path = Path(args.fingerprints) if args.fingerprints else root / "reports" / triage["run_id"] / "fingerprints.json"
        fps = C.read_json(fp_path) if fp_path.is_file() else {"groups": []}
    except (OSError, ValueError, KeyError) as exc:
        print(f"입력을 읽지 못했다: {exc}", file=sys.stderr)
        return 2

    items = plan(cfg, triage, fps, root, manual=not args.no_manual)
    project = cfg["dispatch"].get("project", "")
    if args.dry_run:
        print(json.dumps({"dry_run": True, "project": project, "items": items}, ensure_ascii=False, indent=2))
        return 0
    if all(it["action"] == "none" for it in items):  # 만들거나 달 것이 없으면 접속 정보 없이도 끝난다
        print(json.dumps({"project": project, "items": items}, ensure_ascii=False, indent=2))
        return 0
    missing = [k for k in ("JIRA_BASE_URL", "JIRA_USER", "JIRA_TOKEN") if not os.environ.get(k)]
    if missing or not project:
        print("Jira 접속 정보가 부족하다: " + ", ".join(missing + ([] if project else ["qa.config.json dispatch.project"])),
              file=sys.stderr)
        return 2

    jira, results = Jira(), []
    try:
        for it in items:
            if it["action"] == "none":
                results.append(it)
                continue
            label = it.get("match_label") or next(lb for lb in it["labels"] if lb.startswith("qa-fp-"))
            existing = jira.find_open(project, label)
            if existing and it["kind"] == "manual":
                res = {**it, "action": "exists", "key": existing}
            elif existing:
                jira.comment(existing, f"같은 지문이 run {triage['run_id']} 에서 다시 발생했다.\n\n{it['description']}")
                res = {**it, "action": "commented", "key": existing}
            else:
                res = {**it, "action": "created",
                       "key": jira.create(project, it["issue_type"], it["summary"], it["description"], it["labels"])}
            results.append({k: v for k, v in res.items() if k != "description"})
    except RuntimeError as exc:
        print(f"중단: {exc}", file=sys.stderr)
        print(json.dumps({"partial": results}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"project": project, "items": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
