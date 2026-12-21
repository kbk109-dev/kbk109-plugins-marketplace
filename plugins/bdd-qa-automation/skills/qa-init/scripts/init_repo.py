#!/usr/bin/env python3
"""qa-init 의 파일 설치기 — 서비스 QA 저장소를 만들거나, 플랫폼을 더하거나, 복사본을 정본에 맞춘다.

사용:
  python3 -B init_repo.py --repo DIR --service NAME --platforms android,web [--hook on|off]
  python3 -B init_repo.py --repo DIR --add-platforms ios [--hook on|off]
  python3 -B init_repo.py --repo DIR --sync

결과는 stdout 에 JSON 한 덩어리로 낸다 (스킬이 표로 보여 준다). appium-mcp 설치는
install_appium_mcp.py, 점검은 check_repo.py 가 맡는다 — 이 스크립트는 파일만 다룬다.

바이트 복사 대상(SYNCED)은 `.qa/scripts/**` 와 훅이다. 이 파일들이 정본과 어긋나면 Gate 와 훅이
저장소마다 다른 규칙으로 판정하게 되므로 check_repo.py 가 sha256 으로 비교한다.
기존 파일은 덮어쓰지 않는다 (--sync 만 SYNCED 를 덮어쓴다).
"""
from __future__ import annotations

import argparse
import functools
import json
import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "repo"
PLATFORMS = ("android", "ios", "web", "sdk")
RUN_PLATFORMS = ("android", "ios", "web")

# 플랫폼을 고른 저장소에만 설치하는 파일.
PLATFORM_FILES = {
    "android": ("config/wdio.android.conf.ts", "config/capabilities/android.json"),
    "ios": ("config/wdio.ios.conf.ts", "config/capabilities/ios.json"),
    "web": ("config/wdio.web.conf.ts",),
    "sdk": ("src/support/console-reader.ts", "src/support/server-log-client.ts"),
}
APPIUM_DEPS = ("appium", "@wdio/appium-service")
PLATFORM_SCRIPTS = {"android": "test:android", "ios": "test:ios", "web": "test:web"}
HOOK_MARKER = "qa_write_guard.py"
HOOK_ENTRY = {
    "matcher": "Write|Edit|MultiEdit",
    "hooks": [{
        "type": "command",
        "command": 'python3 -B "$CLAUDE_PROJECT_DIR/.claude/hooks/qa_write_guard.py"',
        "timeout": 5,
    }],
}
# 빈 디렉토리는 git 이 추적하지 않으므로 .gitkeep 을 둔다.
EMPTY_DIRS = ("prd", "docs/requirements", "features", "coverage", "src/steps", "src/fixtures",
              "triage")


def substituted(text: str, service: str) -> str:
    return text.replace("{{service}}", service)


@functools.cache
def synced_files() -> list[str]:
    """CI·훅이 직접 돌려 바이트가 같아야 하는 파일 — init 이 덮어쓰고 check 가 sha256 으로 비교한다."""
    out = [str(p.relative_to(TEMPLATE)) for p in sorted((TEMPLATE / ".qa" / "scripts").rglob("*"))
           if p.is_file() and "__pycache__" not in p.parts]
    return out + [".claude/hooks/qa_write_guard.py"]


def template_files() -> list[str]:
    return [str(p.relative_to(TEMPLATE)) for p in sorted(TEMPLATE.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts]


def wanted(rel: str, platforms: set[str]) -> bool:
    for plat, files in PLATFORM_FILES.items():
        if rel in files:
            return plat in platforms
    return True


def load_json_object(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"{path.name} 파싱 실패 — 손으로 고친 뒤 다시 실행하세요: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"{path.name} 의 최상위가 객체가 아닙니다.")
    return data


def dump_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def adjust_package(pkg: dict, platforms: set[str]) -> dict:
    """플랫폼에 필요 없는 의존성·스크립트를 뺀다."""
    mobile = bool(platforms & {"android", "ios"})
    if not mobile:
        for dep in APPIUM_DEPS:
            pkg["devDependencies"].pop(dep, None)
        pkg["scripts"].pop("appium:drivers", None)
    for plat, script in PLATFORM_SCRIPTS.items():
        if plat not in platforms:
            pkg["scripts"].pop(script, None)
    return pkg


def merge_package(existing: dict, platforms: set[str]) -> list[str]:
    """add 모드: 새 플랫폼에 필요한 키만 채운다. 기존 값은 건드리지 않는다."""
    tmpl = adjust_package(load_json_object(TEMPLATE / "package.json"), platforms)
    added = []
    for section in ("scripts", "devDependencies"):
        have = existing.setdefault(section, {})
        for k, v in tmpl[section].items():
            if k not in have:
                have[k] = v
                added.append(f"package.json {section}.{k}")
    return added


def install_hook(root: Path, dry_run: bool) -> str:
    path = root / ".claude" / "settings.json"
    data = load_json_object(path) if path.is_file() else {}
    pre = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
    pre[:] = [e for e in pre if not any(HOOK_MARKER in h.get("command", "") for h in e.get("hooks", []))]
    pre.append(HOOK_ENTRY)
    if not dry_run:
        dump_json(path, data)
    return "installed"


def ensure_git(root: Path, dry_run: bool) -> str:
    if (root / ".git").exists():
        return "existing"
    if not dry_run:
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    return "initialized"


def copy_file(rel: str, root: Path, service: str, platforms: set[str], res: dict, dry_run: bool,
              overwrite: bool = False) -> None:
    src, dest = TEMPLATE / rel, root / rel
    if dest.exists() and not overwrite:
        res["skipped"].append(rel)
        return
    res["updated" if dest.exists() else "created"].append(rel)
    if dry_run:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if rel == "qa.config.json":
        cfg = json.loads(substituted(src.read_text(encoding="utf-8"), service))
        cfg["platforms"] = [p for p in PLATFORMS if p in platforms]
        dump_json(dest, cfg)
    elif rel == "package.json":
        pkg = json.loads(substituted(src.read_text(encoding="utf-8"), service))
        dump_json(dest, adjust_package(pkg, platforms))
    elif rel in synced_files():
        dest.write_bytes(src.read_bytes())
        if rel.endswith(".py"):
            dest.chmod(dest.stat().st_mode | 0o111)
    else:
        dest.write_text(substituted(src.read_text(encoding="utf-8"), service), encoding="utf-8")


def make_dirs(root: Path, platforms: set[str], res: dict, dry_run: bool) -> None:
    dirs = list(EMPTY_DIRS)
    for p in platforms & set(RUN_PLATFORMS):
        dirs += [f"exploration/{p}", f"src/pages/{p}"]
    for d in dirs:
        keep = root / d / ".gitkeep"
        if keep.exists() or ((root / d).is_dir() and any((root / d).iterdir())):
            continue
        res["created"].append(f"{d}/.gitkeep")
        if not dry_run:
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.touch()


def parse_platforms(raw: str) -> list[str]:
    items = [x.strip() for x in raw.split(",") if x.strip()]
    bad = [x for x in items if x not in PLATFORMS]
    if bad:
        raise ValueError(f"알 수 없는 플랫폼: {bad} (허용: {', '.join(PLATFORMS)})")
    return items


def check_sdk(platforms: set[str]) -> None:
    if "sdk" in platforms and not (platforms & {"android", "ios"}):
        raise ValueError("sdk 는 샘플앱을 돌릴 android 또는 ios 와 함께 고른다")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--service")
    ap.add_argument("--platforms")
    ap.add_argument("--add-platforms")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--hook", choices=("on", "off"), default="off",
                    help="qa_write_guard.py 훅 등록 (사용자 동의를 받은 뒤 on)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.repo).resolve()
    res = {"mode": "", "repo": str(root), "created": [], "updated": [], "skipped": [],
           "hook": "off", "git": "", "notes": []}
    try:
        if args.sync:
            res["mode"] = "sync"
            if not (root / "qa.config.json").is_file():
                raise ValueError("qa.config.json 이 없다 — qa-init 으로 만든 저장소가 아니다")
            for rel in synced_files():
                src, dest = TEMPLATE / rel, root / rel
                if dest.exists() and dest.read_bytes() == src.read_bytes():
                    res["skipped"].append(rel)
                else:
                    copy_file(rel, root, "", set(), res, args.dry_run, overwrite=True)
        elif args.add_platforms:
            res["mode"] = "add-platforms"
            cfg_path = root / "qa.config.json"
            if not cfg_path.is_file():
                raise ValueError("qa.config.json 이 없다 — 먼저 --service/--platforms 로 만든다")
            cfg = load_json_object(cfg_path)
            new = set(parse_platforms(args.add_platforms))
            platforms = set(cfg.get("platforms", [])) | new
            check_sdk(platforms)
            for rel in template_files():
                if any(rel in PLATFORM_FILES[p] for p in new):
                    copy_file(rel, root, cfg.get("service", ""), platforms, res, args.dry_run)
            make_dirs(root, platforms, res, args.dry_run)
            cfg["platforms"] = [p for p in PLATFORMS if p in platforms]
            pkg_path = root / "package.json"
            if pkg_path.is_file():
                pkg = load_json_object(pkg_path)
                res["notes"] += merge_package(pkg, platforms)
                if not args.dry_run:
                    dump_json(pkg_path, pkg)
            if not args.dry_run:
                dump_json(cfg_path, cfg)
            res["notes"].append(f"qa.config.json platforms → {cfg['platforms']}")
        else:
            res["mode"] = "init"
            if not args.service or not args.platforms:
                raise ValueError("init 에는 --service 와 --platforms 가 필요하다")
            if (root / "qa.config.json").exists():
                raise ValueError("이미 qa.config.json 이 있다 — 플랫폼 추가는 --add-platforms, 점검은 check_repo.py")
            platforms = set(parse_platforms(args.platforms))
            check_sdk(platforms)
            if not platforms:
                raise ValueError("플랫폼을 하나 이상 고른다")
            if not args.dry_run:
                root.mkdir(parents=True, exist_ok=True)
            res["git"] = ensure_git(root, args.dry_run)
            for rel in template_files():
                if wanted(rel, platforms):
                    copy_file(rel, root, args.service, platforms, res, args.dry_run)
            make_dirs(root, platforms, res, args.dry_run)
        if args.hook == "on" and res["mode"] != "sync":
            res["hook"] = install_hook(root, args.dry_run)
        elif args.hook == "off" and res["mode"] != "sync":
            res["notes"].append("훅 미설치 — 쓰기 범위는 Gate G5 만 지킨다 (--hook on 으로 나중에 설치)")
    except (ValueError, RuntimeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
