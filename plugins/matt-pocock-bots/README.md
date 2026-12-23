# matt-pocock-bots

[mattpocock/skills](https://github.com/mattpocock/skills) **v1.3.1**의 흐름을 Orca Bot 6개로 옮긴 것. 사용자는 `matt-lead`하고만 대화한다.

| 봇 | 맡는 일 | 봇 전용 스킬 |
|---|---|---|
| `matt-lead` | 대화, 레포 초기 설정, 승인 게이트, 봇 간 전달 | `lead-flow`, `setup-repo` |
| `matt-plan` | 인터뷰, 스펙, 티켓 | `to-spec`, `to-tickets` |
| `matt-scout` | 조사, 프로토타입, 버그 진단 | 없음 |
| `matt-build` | 병렬 구현, draft PR | `implement-spec` |
| `matt-review` | Standards·Spec 리뷰 | 없음 |
| `matt-retro` | 회고 | `retro` |

## 전제

- Claude Code에 `mattpocock-skills` 플러그인 설치
- Orca, `python3`
- `gh` 로그인, 대상 레포가 Orca에 등록돼 있고 GitHub remote가 있음

## 설치

```
/plugin install matt-pocock-bots@kbk109-plugins-marketplace
```

1. Orca에서 `matt-lead` 봇을 Claude 에이전트로 만든다.
2. `/matt-pocock-bots:install-bots` 실행.
3. `matt-lead` 채팅에 "팀 봇 만들어줘". 카드 5개에서 각각 **Create bot**.
4. `/matt-pocock-bots:install-bots` 다시 실행.

`bots/` 를 고치거나 플러그인을 업데이트하면 2번을 다시 실행해야 봇에 반영된다.

## 사용

`matt-lead`에게 "`<레포>`에 `<기능>` 추가해줘"처럼 말한다. 인터뷰 답변, 스펙, 티켓, 머지, 회고 항목에서 승인을 묻는다.

## 메시지 규약

- 역할 봇에 보낼 때는 `question`, 답은 `reply --id`. `status`는 상대를 깨우지 않는다.
- 인터뷰·스펙·티켓은 `matt-plan`의 같은 채팅, 리뷰는 매번 새 채팅.
- 역할 봇끼리는 직접 보내지 않는다.

## 한계

- "머지 금지"는 지시문일 뿐이다. 강제하려면 GitHub branch protection을 쓴다.
- 토큰 사용량이 크다. 작은 작업부터 시작한다.
- 옮긴 스킬 5개(`setup-repo`, `to-spec`, `to-tickets`, `implement-spec`, `retro`)는 플러그인 업데이트를 따라가지 않는다. 업데이트 후 `~/.claude/plugins/cache/claude-plugins-official/mattpocock-skills/<버전>/skills/`의 원본과 비교한다.

원본 라이선스는 [LICENSE](LICENSE)(MIT, Matt Pocock).
