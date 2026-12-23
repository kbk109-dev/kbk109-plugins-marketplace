---
name: implement-spec
description: 스펙과 티켓을 Orca worker로 병렬 구현해 통합 브랜치 하나에 모은다. matt-lead가 구현을 맡길 때 사용.
---

# implement-spec (Orca worker판)

mattpocock/skills v1.3.1 `implement-spec`을 Orca worker용으로 옮긴 것이다. 명령 문법은 `ORCA skills get orchestration`으로 확인한다.

목표: 스펙 전체를 통합 브랜치 하나에 구현하고, 트래커 방식대로 모든 티켓을 해소한다. 티켓은 순서 목록이 아니라 선후 관계가 있는 task graph다. 언제나 지금 시작할 수 있는 frontier가 있다.

worker와의 전달은 짧게 한다. 스펙, 티켓, 조사 노트, 커밋은 링크와 경로로 가리킨다.

1. 스펙과 티켓을 읽어 task graph를 파악한다. blocker는 본문 글자가 아니라 실제 링크로 확인한다.
2. (선택) 탐색이 필요하면 subagent가 레포 밖 폴더에 노트를 저장하게 한다.
3. 통합 브랜치와 그 worktree는 `matt-lead`가 준 것을 쓴다.
4. frontier의 티켓마다 worker를 띄운다. 동시에 최대 4개.

```text
ORCA orchestration worker-start --environment local --agent claude --item <n> \
  --worktree new-child --repo id:<repoId> --base-branch <통합 브랜치> --name <티켓-slug> --spec-file <파일>
```

`--item`은 내 item이 있을 때만 붙인다. spec에는 다음을 적는다.

- 티켓과 스펙 링크
- worktree가 통합 브랜치 기준인지 확인하고, 아니면 그 위로 reset한 뒤 시작
- `mattpocock-skills:tdd` 스킬로 구현
- 보고 전에 통합 브랜치 최신 커밋을 자기 브랜치에 merge
- 보고에 브랜치 이름과 커밋 SHA 포함. push와 PR은 하지 않음

띄운 뒤에는 턴을 끝낸다. Orca가 `worker_done`으로 깨운다.

5. 끝난 worker의 브랜치를 통합 worktree에서 merge한다. 실패 보고는 완료로 치지 않는다.
6. frontier가 넓어지면 4를 반복한다.
7. 전부 끝나면 typecheck와 전체 테스트를 통합 worktree에서 실행한다.
8. 통합 브랜치를 push하고 `pr` 스킬로 본문을 써 draft PR을 연다(스펙과 티켓을 닫도록 표시).
9. `matt-lead`에게 PR 링크, 검증 결과, 남은 문제를 reply한다. 리뷰는 matt-review가 한다.
