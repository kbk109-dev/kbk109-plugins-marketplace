# run-state.json

`.orchestrator/run-state.json` — 로컬 상태라 커밋하지 않는다 (`.gitignore`). 스키마는
`.qa/scripts/schemas/run-state.schema.json`.

| 키 | 뜻 |
|---|---|
| `schema_version` | 1 |
| `run_id` | 새 run 마다 UTC 타임스탬프 |
| `platforms` | `qa.config.json` 의 실행 플랫폼 |
| `stage` | `init` → `requirements` → `scenarios` → `merged` → `explored` → `implemented` (또는 `blocked`) |
| `attempts` | 단계·키별 에이전트 호출 횟수 (`attempt` 가 올린다) |
| `outcomes` | `<run>:<지문>` → `healed`·`heal-failed`·`rerun-passed`·`rerun-failed`, `dispatch:<run>` → `dispatched` |
| `merge_sha` | `merge.py` 가 기록한 머지 커밋 SHA. 이후 Gate 의 기준 |
| `blocked_reason` | `blocked` 일 때 사유 |
| `soft_gaps` | 임시 locator(xpath 등)로 진행하는 gap 목록 — 최종 보고에 남긴다. 진행을 막지 않는다 |
| `history` | stage 이동 기록 (시각·단계·메모) |

손으로 고치지 않는다. 고쳐야 할 상황(예: 잘못된 `merge_sha`)이면 `reset` 으로 새 run 을 연다.
