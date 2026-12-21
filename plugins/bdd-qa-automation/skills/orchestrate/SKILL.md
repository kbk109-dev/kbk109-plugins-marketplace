---
name: orchestrate
description: "Orchestrator rules for the main session: transition table, retry limits, work bundle format, run-state.json schema, transition.py. Load only while driving qa-build or the regression-failure loop; /bdd-qa-automation:qa-scenario is the default entry. Trigger: 'run-state.json', 'transition.py', '작업 번들'."
---

# orchestrate — Orchestrator 의 전이 규칙

메인 세션이 `qa-scenario`·`qa-bootstrap`·`qa-build` 를 실행하거나 회귀 실패를 처리할 때 읽는다.
**판단은 `transition.py` 가 하고 Orchestrator 는 그 출력을 실행한다.** 전이를 직접 추론하면 같은
입력에서 다른 행동이 나온다 — 상태 소실·조기 완료 선언을 막으려고 전이를 코드로 고정했다.

```
T="${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/scripts/transition.py"   # cwd 는 서비스 저장소
python3 -B "$T" reset                          # 새 run (이전 상태는 .orchestrator/history/ 로)
python3 -B "$T" next [--until scenarios]       # build 흐름의 다음 행동
python3 -B "$T" next --flow regression --run-id <id> [--release]
python3 -B "$T" attempt <step>                 # 에이전트를 부르기 직전에 호출 (횟수 기록)
python3 -B "$T" record <key> <value>           # heal·rerun·dispatch 결과 기록
```

## `action` 별 처리

| action | Orchestrator 가 하는 일 |
|---|---|
| `invoke-agent` | `attempt` 를 호출하고, 출력 JSON(작업 번들)을 **그대로** 프롬프트에 넣어 `agent` 를 부른다 |
| `run-script` | `cmd` 를 실행한다. `then_record` 가 있으면 성공 뒤 `record` 한다 |
| `merge` | `qa-build` 가 승인 확인 뒤 `merge.py` 를 실행한다 |
| `await-approval` | 루프를 끝내고 사용자에게 넘긴다 |
| `rerun` | `run.py --platform <p> --features <해당 .feature 경로>` 로 다시 돌린다. 통과해도 **합격 판정이 아니다** — triage 근거로만 기록한다 (`record <run>:<fp> rerun-passed\|rerun-failed`) |
| `blocked` | 사유를 그대로 보이고 멈춘다. 상한을 늘리거나 우회하지 않는다 |
| `done` | 요약을 보고한다 |

`transition.py` 는 호출할 때마다 `.orchestrator/run-state.json` 을 갱신한다. 세션이 끊겨도 같은
저장소에서 `next` 를 다시 부르면 이어진다 — 대화 기억에 의존하지 않는다.

## 작업 번들

`invoke-agent` 가 돌려주는 JSON. 서브에이전트는 이 번들과 자기 스킬만 알고 시작한다 (이전 대화를
모른다).

| 필드 | 뜻 |
|---|---|
| `agent`, `step`, `attempt`, `max_attempts` | 누구에게 무슨 일을 몇 번째로 시키는가 |
| `platforms` | 이 run 의 대상 플랫폼 |
| `inputs`, `outputs` | 읽을 곳, 쓸 곳 |
| `write_scope`, `human_only` | 쓰기 범위 (훅·G5 와 같은 표) |
| `previous_failures` | 직전 시도의 Gate 위반·스키마 오류 — 같은 실수를 반복하지 않게 |
| `base_ref` | 번들을 만든 시점의 HEAD. Gate 의 `--base` 에 쓴다 — 에이전트가 직접 커밋해도 기준이 흔들리지 않는다 |
| `then` | 끝내기 전에 에이전트가 실행할 검증 명령 |
| `commit` | `self`(에이전트가 직접 커밋) / `delegate`(변경 경로만 반환, Orchestrator 가 commit-agent 에 위임) |

## 재시도·상한

- 한 단계의 재작성 상한은 `qa.config.json` `thresholds.rewrite_max`(기본 2)다. 상한에 닿으면 `blocked`.
- 같은 위반이 반복되면 접근을 바꿔야 한다 — 번들의 `previous_failures` 가 같은 줄로 두 번 나오면
  프롬프트에 "이전과 다른 접근을 쓴다" 를 덧붙인다.
- 상태 값과 키는 `references/run_state.md`, 전이표는 `references/transition_table.md`.

## 커밋 위임

프로젝트에 `.claude/rules/commit-agent.md` 가 있으면 commit-agent 게이트가 서브에이전트의 커밋도
막고, 이 플러그인의 에이전트에는 `Agent` 도구가 없어 위임할 수도 없다. 그래서 번들의 `commit` 이
`delegate` 이고, 에이전트가 돌아오면 Orchestrator 가 `project-conventions:commit-agent` 를 부른다.
사용자 승인은 그대로 필요하다 — 위임은 실행 방식만 바꾼다.

## 회귀 실패 루프 (`--flow regression`)

회귀 run 이 끝나고 실패가 있을 때:
`run.py` → `fingerprint.py` → triage-analyst → 분류별 처리 → `dispatch.py`.
- `locator-drift` → healer (번들의 `verify` 대로 Gate 와 반복 실행으로 확인한 뒤 `record healed|heal-failed`)
- `flaky` → 최대 `flaky_rerun_max` 번 재실행
- `env` → 1회 재실행 후 `dispatch.py` 가 같은 지문이 `min_repeats` 번 반복될 때만 이슈를 만든다
- `product-defect` · `unknown` → healer 를 부르지 않고 `dispatch.py` 로 간다
- 릴리스 회귀(`--release`)의 `product-defect` 는 RCA 초안을 쓰게 한다 (`failure-triage` 의 조건)

에이전트가 돌아오면 산출물을 커밋한 뒤 다음 에이전트를 부른다 — 다음 번들의 `base_ref` 가 앞 에이전트의 산출물을
포함해야 Gate G5 가 그 에이전트의 변경만 본다 (예: triage-analyst 의 `triage/` 를 먼저 커밋하고 healer 를 부른다).

사람이 개입해야 하는 지점은 정해져 있다: features PR 승인(`qa-build` 실행), 시나리오 이름 변경 확인,
접근성 gap 요청, 코드 PR 머지. 그 밖에서 사용자에게 묻지 않는다.
