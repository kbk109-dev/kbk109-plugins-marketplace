# 전이표 (build 흐름)

`transition.py next` 가 따르는 표다. stage 는 앞으로만 간다 — 되돌리면 이미 끝난 단계의 산출물과
상태가 어긋난다. 처음부터 다시 하려면 `reset` 으로 새 run 을 연다.

| stage | 완료 조건 (파일로 확인) | 아직이면 행동 | 상한 초과 |
|---|---|---|---|
| `init` | `docs/requirements/requirements.json` 이 스키마 통과, 이 run 에서 한 번은 분석함 | `spec-analyst` | `blocked` |
| `requirements` | `gate-report.json` 이 `spec-analyst,scenario-author` 로 G5·G6·G7 통과 | `scenario-author` → Gate | `blocked` |
| `scenarios` | `run-state.json` 에 `merge_sha` 가 있음 (`merge.py` 가 기록) | `merge` (`--until scenarios` 면 `await-approval`) | — |
| `merged` | 플랫폼마다 `screen-map.json` 이 스키마 통과, **코드를 막는 gap 없음** (gap 이라도 screen-map 에 같은 `screen`·`name` 의 임시 locator 가 있으면 진행하고 `run-state.json` 의 `soft_gaps` 에 남긴다) | 웹이면 스냅샷 `run-script` → `screen-explorer` | `blocked` (gap 이면 개발팀 요청) |
| `explored` | `gate-report.json` 이 `screen-explorer,automation-engineer` 로 **G1~G7 전부** 통과(G4 는 해당 시나리오가 없을 때 skip 허용), 기준이 `merge_sha` (코드 PR 에 탐색 산출물이 함께 실리므로 두 범위의 합) | `automation-engineer`(G4 제외 Gate 를 돌려 돌아온다) → Orchestrator 가 전 Gate 실행 | `blocked` (G4 실패는 `previous_failures` 로 재작성) |
| `implemented` | — | `done` | — |

- Gate 리포트는 **누가·어느 기준으로** 돌렸는지(`agent`, `base`)까지 맞아야 인정한다. 다른 에이전트나
  옛 기준으로 만든 리포트로 통과시킬 수 없다.
- 상한은 단계마다 `rewrite_max`(탐색은 플랫폼 수 배)다. `attempt` 는 에이전트를 부르기 직전에만 올린다.
