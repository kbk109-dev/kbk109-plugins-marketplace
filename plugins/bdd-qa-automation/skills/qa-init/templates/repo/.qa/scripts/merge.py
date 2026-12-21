#!/usr/bin/env python3
"""features PR 을 머지하고 머지 커밋 SHA 를 run-state.json 에 기록한다 — qa-build 가 부른다.

사용:
  python3 -B .qa/scripts/merge.py --pr 12
  python3 -B .qa/scripts/merge.py --branch qa/scenario-author/login      # remote 가 없을 때 로컬 머지
  python3 -B .qa/scripts/merge.py --pr 12 --accept-renames               # 이름이 바뀐 시나리오를 확인받은 뒤

시나리오의 영구 식별자는 (feature 파일 경로, 시나리오 이름)이다. 머지 결과에서 사라지는 식별자가
있으면(이름 변경·삭제) 머지하지 않고 목록을 출력한 뒤 exit 2 로 멈춘다 — 이후 단계의 이력
(매핑표·이슈·quarantine 기록)이 그 이름에 묶여 있기 때문이다. 사람이 확인하면 --accept-renames.
SHA 를 얻지 못하면 상태를 바꾸지 않고 exit 1 이다 — SHA 없이는 이후 단계로 가지 않는다.
종료 코드: 0 머지됨 · 1 실패 · 2 이름 변경 확인 필요.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402


def identities(root: Path, ref: str) -> set[tuple[str, str]]:
    rc, out = C.git(root, "ls-tree", "-r", "--name-only", ref, "--", "features")
    if rc != 0:
        return set()
    ids: set[tuple[str, str]] = set()
    for path in (p for p in out.splitlines() if p.endswith(".feature")):
        rc, text = C.git(root, "show", f"{ref}:{path}")
        if rc == 0:
            ids |= {(s["file"], s["name"]) for s in C.parse_feature_text(text, path)}
    return ids


def run(cmd: list[str], root: Path) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    except FileNotFoundError:
        return 127, f"실행 파일을 찾을 수 없다: {cmd[0]}"
    return r.returncode, r.stdout + r.stderr


def emit(**kw) -> None:
    print(json.dumps(kw, ensure_ascii=False, indent=2))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--pr", type=int)
    g.add_argument("--branch")
    ap.add_argument("--accept-renames", action="store_true")
    ap.add_argument("--gh-bin", default="gh")
    args = ap.parse_args(argv)

    root = C.find_root()
    if root is None:
        emit(status="error", message="qa.config.json 을 찾지 못했다")
        return 1
    cfg = C.load_config(root)

    _, cur = C.git(root, "rev-parse", "--abbrev-ref", "HEAD")
    base_branch = cur.strip()

    if args.pr is not None:
        rc, out = run([args.gh_bin, "pr", "view", str(args.pr), "--json",
                       "headRefName,baseRefName,headRefOid"], root)
        if rc != 0:
            emit(status="error", message=f"gh pr view 실패: {out.strip()[:300]}")
            return 1
        info = json.loads(out)
        base_branch = info["baseRefName"]
        run(["git", "fetch", "-q", "origin", info["headRefOid"]], root)
        head_ref = info["headRefOid"]
        base_ref = f"origin/{base_branch}"
        if C.git(root, "rev-parse", "--verify", "-q", base_ref)[0] != 0:
            base_ref = base_branch
    else:
        head_ref, base_ref = args.branch, base_branch
        if C.git(root, "rev-parse", "--verify", "-q", head_ref)[0] != 0:
            emit(status="error", message=f"브랜치가 없다: {head_ref}")
            return 1

    before, after = identities(root, base_ref), identities(root, head_ref)
    removed, added = sorted(before - after), sorted(after - before)
    if removed and not args.accept_renames:
        emit(status="rename-confirmation-required",
             message="사라지는 시나리오가 있다. 이름 변경·삭제가 맞는지 확인받은 뒤 --accept-renames 로 다시 실행한다",
             removed=[{"file": f, "name": n} for f, n in removed],
             added=[{"file": f, "name": n} for f, n in added])
        return 2

    if args.pr is not None:
        rc, out = run([args.gh_bin, "pr", "merge", str(args.pr), "--merge"], root)
        if rc != 0:
            emit(status="error", message=f"gh pr merge 실패: {out.strip()[:300]}")
            return 1
        sha = None
        for _ in range(5):
            rc, out = run([args.gh_bin, "pr", "view", str(args.pr), "--json", "mergeCommit"], root)
            try:
                sha = (json.loads(out).get("mergeCommit") or {}).get("oid") if rc == 0 else None
            except ValueError:
                sha = None
            if sha:
                break
            time.sleep(1)
        if sha:
            run(["git", "pull", "-q", "--ff-only"], root)  # 로컬에도 머지 결과를 받는다 (실패해도 SHA 는 유효)
    else:
        rc, out = C.git(root, "merge", "--no-ff", "-m", f"merge: {args.branch}", args.branch)
        if rc != 0:
            C.git(root, "merge", "--abort")
            emit(status="error", message=f"git merge 실패: {out.strip()[:300]}")
            return 1
        sha = C.git(root, "rev-parse", "HEAD")[1].strip()

    if not sha:
        emit(status="error", message="머지 커밋 SHA 를 얻지 못했다 — run-state.json 을 바꾸지 않았다")
        return 1

    state = C.load_state(root, cfg)
    state["merge_sha"] = sha
    C.set_stage(state, "merged", f"{'PR #' + str(args.pr) if args.pr is not None else args.branch} → {base_branch}")
    C.save_state(root, state)
    emit(status="merged", merge_sha=sha, base=base_branch,
         removed=[{"file": f, "name": n} for f, n in removed],
         added=[{"file": f, "name": n} for f, n in added])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
