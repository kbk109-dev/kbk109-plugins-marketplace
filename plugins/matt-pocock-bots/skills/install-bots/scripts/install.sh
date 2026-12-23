#!/usr/bin/env bash
# 이미 만들어진 Orca 봇에 SOUL.md와 skills/를 복사한다. 봇을 새로 만들지 않는다.
# AGENTS.md, CLAUDE.md, bot.json, MEMORY.md는 건드리지 않는다.
set -euo pipefail

src=$(cd "$(dirname "$0")/../../../bots" && pwd)
bots_dir=${ORCA_BOTS_DIR:-$HOME/.orca/bots}
stamp=$(date +%Y%m%d-%H%M%S)

bot_home() {
  python3 -I - "$bots_dir" "$1" <<'PY'
import json, pathlib, sys
hits = []
for f in sorted(pathlib.Path(sys.argv[1]).glob("*/bot.json")):
    if json.loads(f.read_text()).get("name") == sys.argv[2]:
        hits.append(str(f.parent))
if len(hits) > 1:
    sys.exit(f"같은 이름의 봇이 여러 개입니다: {sys.argv[2]}: {hits}")
print(hits[0] if hits else "")
PY
}

# 내용이 다른 기존 파일만 <봇>/backups/<시각>/ 에 남기고 교체한다.
put() {
  local from=$1 home=$2 rel=$3
  local to="$home/$rel"
  if [ -e "$to" ]; then
    diff -rq "$from" "$to" >/dev/null 2>&1 && return 0
    mkdir -p "$home/backups/$stamp/$(dirname "$rel")"
    mv "$to" "$home/backups/$stamp/$rel"
  fi
  mkdir -p "$(dirname "$to")"
  cp -R "$from" "$to"
}

missing=()
for dir in "$src"/matt-*/; do
  name=$(basename "$dir")
  home=$(bot_home "$name")
  if [ -z "$home" ]; then
    missing+=("$name")
    continue
  fi
  put "$dir/SOUL.md" "$home" SOUL.md
  if [ -d "$dir/skills" ]; then
    for skill in "$dir"skills/*/; do
      put "${skill%/}" "$home" "skills/$(basename "$skill")"
    done
  fi
  echo "설치: $name -> $home"
done

if [ ${#missing[@]} -gt 0 ]; then
  echo "아직 없는 봇(건너뜀): ${missing[*]}"
fi
