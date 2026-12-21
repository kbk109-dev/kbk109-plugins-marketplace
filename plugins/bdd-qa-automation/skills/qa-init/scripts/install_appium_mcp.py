#!/usr/bin/env python3
"""서비스 저장소에 appium-mcp 를 project scope 로 등록한다 — 판정·설치는 이 스크립트가, 스킬은 결과만 읽는다.

사용:
  python3 -B install_appium_mcp.py --repo DIR [--version 3.3.10] [--on-conflict ask|keep|replace]
                                   [--node-bin node] [--claude-bin claude] [--dry-run] [--force]

결과는 stdout 에 JSON 한 덩어리: {status, message, manual_command, details}. 어느 단계가 실패해도
exit 0 이다 — 초기화를 멈추지 않고 결과 표에 "미설치"와 수동 설치 명령을 남기는 것이 계약이다.
status: installed · already-project · already-connected · conflict · not-needed ·
        node-too-old · node-missing · claude-not-found · failed

순서: ① 모바일 플랫폼이 있는가(appium-mcp 는 Android·iOS 기기 전용이다) ② Node 버전
③ `claude mcp get` 으로 user·local·project scope 중복 확인 ④ `claude mcp add --scope project` ⑤ 확인.
버전은 @latest 가 아니라 고정한다 — 회귀 기준선이 모르는 사이에 바뀌지 않게.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_VERSION = "3.3.10"
SERVER = "appium-mcp"
# appium-mcp 3.3.10 package.json engines.node (2026-12-21 npm view). 버전을 올릴 때 함께 확인한다.
NODE_RANGES = (((22, 23, 4), (23, 0, 0)), ((24, 22, 1), (25, 0, 0)), ((26, 12, 1), None))
NODE_REQ = ">=22.23.4 <23 | >=24.22.1 <25 | >=26.12.1"


def parse_ver(text: str) -> tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    return tuple(int(x) for x in m.groups()) if m else None  # type: ignore[return-value]


def node_ok(v: tuple[int, int, int]) -> bool:
    return any(v >= lo and (hi is None or v < hi) for lo, hi in NODE_RANGES)


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 90) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, ""
    except subprocess.TimeoutExpired:
        return 124, "시간 초과"
    return r.returncode, r.stdout + r.stderr


def mcp_get(claude: str, repo: Path) -> dict | None:
    """`claude mcp get appium-mcp` 를 해석한다. 없으면 None."""
    rc, out = run([claude, "mcp", "get", SERVER], cwd=repo)
    if rc != 0 or "Scope:" not in out:
        return None
    scope = re.search(r"Scope:\s*(\w+)", out)
    ver = re.search(rf"{SERVER}@(\S+)", out)
    return {"scope": (scope.group(1).lower() if scope else "unknown"),
            "version": ver.group(1) if ver else None, "raw": out.strip()[:400]}


def project_entry_version(repo: Path) -> str | None:
    """.mcp.json 의 appium-mcp 고정 버전 — `claude mcp get` 이 신뢰 안 된 폴더에서 '확인 안 함'이어도 읽힌다."""
    try:
        data = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))
        text = json.dumps(data["mcpServers"][SERVER])
    except (OSError, ValueError, KeyError):
        return None
    m = re.search(rf"{SERVER}@([^\"\s]+)", text)
    return m.group(1) if m else ""


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--version")
    ap.add_argument("--on-conflict", choices=("ask", "keep", "replace"), default="ask")
    ap.add_argument("--node-bin", default="node")
    ap.add_argument("--claude-bin", default="claude")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="모바일 플랫폼이 없어도 설치")
    args = ap.parse_args(argv)

    repo = Path(args.repo).resolve()
    cfg: dict = {}
    try:
        cfg = json.loads((repo / "qa.config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    version = args.version or cfg.get("appium_mcp_version") or DEFAULT_VERSION
    manual = f"claude mcp add --scope project {SERVER} -- npx -y {SERVER}@{version}"
    out = {"status": "", "message": "", "manual_command": manual, "details": {"version": version}}

    def done(status: str, message: str, **details) -> int:
        out.update(status=status, message=message)
        out["details"].update(details)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    platforms = set(cfg.get("platforms", []))
    if cfg and not (platforms & {"android", "ios"}) and not args.force:
        return done("not-needed", "Android·iOS 플랫폼이 없어 appium-mcp 가 필요 없다 (웹은 WebdriverIO 로 탐색한다). "
                    "나중에 모바일을 추가하면 qa-init 을 다시 실행한다")

    node = shutil.which(args.node_bin) or (args.node_bin if Path(args.node_bin).is_file() else None)
    if not node:
        return done("node-missing", f"Node 를 찾지 못했다. appium-mcp {version} 은 Node "
                    f"{NODE_REQ} 이 필요하다. 설치 뒤 qa-init 점검 모드를 다시 실행한다")
    rc, nv = run([node, "--version"])
    v = parse_ver(nv)
    if rc != 0 or v is None or not node_ok(v):
        return done("node-too-old", f"Node {nv.strip() or '?'} 는 appium-mcp {version} 요구 버전 미달이다 "
                    f"({NODE_REQ}). Node 를 올린 뒤 qa-init 점검 모드를 다시 실행한다",
                    node_version=nv.strip())
    claude = shutil.which(args.claude_bin) or (args.claude_bin if Path(args.claude_bin).is_file() else None)
    if not claude:
        return done("claude-not-found", "claude CLI 를 찾지 못해 등록하지 못했다. 저장소 루트에서 수동 설치 명령을 실행한다")

    found = mcp_get(claude, repo)
    proj_ver = project_entry_version(repo)
    if found is None and proj_ver is not None:
        found = {"scope": "project", "version": proj_ver or None, "raw": ".mcp.json 항목"}
    if found:
        same = found["version"] == version
        if found["scope"] == "project" and same:
            return done("already-project", f"이 저장소 .mcp.json 에 이미 {SERVER}@{version} 가 등록돼 있다", found=found)
        if same or args.on_conflict == "keep":
            return done("already-connected", f"{SERVER} 가 이미 {found['scope']} scope 로 연결돼 있어 project scope 에 넣지 않았다 "
                        f"(버전 {found['version'] or '미고정'})", found=found)
        if args.on_conflict == "ask":
            return done("conflict", f"같은 이름의 {SERVER} 가 {found['scope']} scope 에 다른 버전({found['version'] or '미고정'})으로 "
                        f"있다. 기존 것을 쓸지(keep), {version} 을 project scope 에 둘지(replace) 사용자에게 묻는다", found=found)
        if found["scope"] == "project" and not args.dry_run:
            run([claude, "mcp", "remove", "--scope", "project", SERVER], cwd=repo)

    if args.dry_run:
        return done("installed", f"[dry-run] 실행할 명령: {manual}")
    rc, text = run([claude, "mcp", "add", "--scope", "project", SERVER, "--", "npx", "-y", f"{SERVER}@{version}"], cwd=repo)
    if rc != 0:
        return done("failed", f"claude mcp add 실패(exit {rc}) — 수동으로 실행한다: {manual}", output=text.strip()[-300:])
    if project_entry_version(repo) != version:
        return done("failed", ".mcp.json 에 항목이 생기지 않았다 — 수동으로 실행한다: " + manual, output=text.strip()[-300:])
    _, check = run([claude, "mcp", "get", SERVER], cwd=repo)
    return done("installed", f"{SERVER}@{version} 를 project scope(.mcp.json)로 등록했다. "
                "project scope 서버는 처음 쓸 때 승인 프롬프트가 뜬다 — claude 를 이 폴더에서 열어 승인한다. "
                "claude 를 띄우는 셸에 ANDROID_HOME 이 export 돼 있어야 한다", check=check.strip()[:300])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
