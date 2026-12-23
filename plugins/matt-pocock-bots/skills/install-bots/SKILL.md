---
name: install-bots
description: "matt-* Orca 봇에 SOUL.md 와 봇 전용 skills/ 를 설치·갱신한다. 봇은 만들지 않는다. Use for: \"matt 봇 설치\", \"install matt-pocock bots\", \"matt-lead SOUL.md 갱신\"."
---

# install-bots

```bash
bash "${CLAUDE_PLUGIN_ROOT}/skills/install-bots/scripts/install.sh"
```

출력의 "설치"와 "아직 없는 봇" 목록을 그대로 알린다. 내용이 다른 기존 파일은 `<봇 폴더>/backups/<시각>/` 에 남는다.

없는 봇이 있으면:

- `matt-lead` 가 없으면 사용자가 Orca UI 의 "새 봇"에서 Claude 에이전트로 만든다. `~/.orca/bots` 에 폴더를 직접 만들지 않는다.
- 나머지는 `matt-lead` 채팅에 "팀 봇 만들어줘"라고 보내고 카드마다 **Create bot** 을 누른다.
- 그다음 이 스킬을 다시 실행한다.
