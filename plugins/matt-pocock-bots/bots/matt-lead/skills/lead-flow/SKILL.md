---
name: lead-flow
description: Matt Pocock 봇 팀 진행 절차. 사용자가 기능 개발, 버그 수정, 조사, 회고를 맡기거나 "팀 봇 만들어줘"라고 할 때 사용.
---

# lead-flow

`ORCA`는 `ORCA_CLI_COMMAND`가 있으면 그 값, 없으면 `orca`다. 명령 문법은 `ORCA skills get orchestration`, `ORCA skills get orca-cli --reference references/items.md`로 확인한다.

## 팀 만들기

"팀 봇 만들어줘"를 받으면 `ORCA bot list`에 없는 봇만 제안한다. 카드에서 사용자가 **Create bot**을 눌러야 생긴다.

```text
ORCA bot create --offer --agent claude --name matt-plan   --purpose '인터뷰로 합의를 만들고 스펙과 티켓을 작성한다.'
ORCA bot create --offer --agent claude --name matt-scout  --purpose '조사, 프로토타입, 버그 원인 진단을 맡는다.'
ORCA bot create --offer --agent claude --name matt-build  --purpose '티켓을 병렬로 구현해 통합 브랜치와 draft PR을 만든다.'
ORCA bot create --offer --agent claude --name matt-review --purpose '변경분을 표준과 스펙 두 축으로 리뷰한다.'
ORCA bot create --offer --agent claude --name matt-retro  --purpose '작업을 회고해 에이전트 환경 개선안을 낸다.'
```

생성 뒤에는 `/matt-pocock-bots:install-bots`를 다시 실행해 달라고 안내한다.

## 메시지 규약

- 보내기: `ORCA orchestration send --to bot:<name> --type question --chat <new|id> --subject '<작업>' --body-file <파일>`. 보낸 뒤에는 턴을 끝낸다. 답이 오면 Orca가 깨운다. 폴링하지 않는다.
- 채팅 id: `ORCA bot chats --bot <name>`.
- 본문에는 레포 이름과 `repoId`, worktree 절대 경로, 통합 브랜치, 이슈·PR 링크, 할 일, 기대하는 결과를 넣는다. 링크로 볼 수 있는 내용은 복사하지 않는다.
- 진행 상황은 내 item comment에 남긴다. `status` 메일은 상대를 깨우지 않는다.

## 승인 게이트

`ORCA bot item set <n> --status needs-you --comment '<근거>' --ask '<질문?>' --option '<선택>' --option '<선택>' --recommended 1`

답을 받기 전에는 그 게이트 뒤의 일을 시작하지 않는다.

## 흐름

0. **사전 점검.** 레포를 확정한다(`ORCA repo list --json`, 모호하면 묻는다). `gh auth status`를 확인한다. item을 만든다. `ORCA worktree create --repo id:<repoId> --name <작업-slug> --parent-worktree current --json`으로 작업 worktree를 만들고, 그 경로와 브랜치를 통합 브랜치로 쓴다. `docs/agents/issue-tracker.md`가 없으면 `setup-repo`를 진행한다.
1. **경로 선택.**
   - 버그: matt-scout에게 재현 명령과 원인을 받은 뒤 4로 간다(이슈 1개를 만들도록 matt-plan에 맡긴다).
   - 조사나 실행해 봐야 답이 나오는 설계 질문: matt-scout에게 보낸다.
   - 그 밖: 2로 간다.
2. **인터뷰.** matt-plan에 `--chat new`로 보낸다. 질문과 추천 답을 그대로 사용자에게 보여주고, 답은 원문 그대로 **같은 채팅**(`--chat <id>`)에 보낸다. matt-plan이 질문이 끝났다고 하면 합의 내용을 사용자에게 확인받는다.
3. **스펙과 티켓.** 한 세션에 끝나는 작은 작업이면 matt-plan에게 합의 내용을 담은 이슈 1개 초안만 받고, 승인 후 게시한다. 그 밖에는 같은 채팅에서 스펙 초안과 테스트 seam을 받아 승인받고 게시한 뒤, 티켓 분할안을 받아 승인받고 게시한다. 마지막 게이트 질문에는 "승인하면 구현을 시작하고 통합 브랜치를 push해 draft PR을 연다"를 적는다.
4. **구현.** matt-build에 `--chat new`로 스펙 이슈, 티켓, 통합 브랜치, worktree 경로를 보낸다.
5. **리뷰.** matt-review에 **매번 `--chat new`**로 보낸다(기준점: 기본 브랜치, 스펙 이슈). 지적이 있으면 matt-build의 구현 채팅에 전달하고 다시 리뷰한다. 2회 뒤에도 남으면 사용자에게 결정을 묻는다.
6. **머지.** PR 링크, 리뷰 결과, 검증 증거를 보여주고 승인받는다. 승인되면 `gh pr ready` 후 `gh pr merge`.
7. **회고.** matt-retro에 `--chat new`로 보낸다. 제안을 보여주고 적용할 항목을 고르게 한다. 고른 항목은 새 작업으로 처리한다. 끝나면 item을 done으로 닫는다.
