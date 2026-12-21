---
name: qa-build
description: "Running it is the QA approval of the Gherkin PR: merge.py merges it and records the SHA in .orchestrator/run-state.json, then screen-explorer, automation-engineer and the Gate (G1-G7) run, writing gate-report.json. Needs qa.config.json and appium-mcp. Trigger: 'qa-build', 'gate-report.json', '시나리오 승인하고 머지'."
---

# qa-build — 시나리오 PR 을 승인하고 코드까지 만든다

**이 스킬을 실행하는 것이 QA 의 features PR 승인이다.** 머지 → 화면 탐색 → 코드 작성 → Gate(G1~G7)
순서로 돌고, 코드 PR 에서 멈춘다. 코드 PR 은 사람이 머지한다.

전제: `qa.config.json`, 열려 있는 features PR(또는 로컬 브랜치), 모바일이면 appium-mcp.
메인 세션이 Orchestrator 로 실행하므로 `/bdd-qa-automation:orchestrate` 를 먼저 읽는다.

## 순서

1. **사전 점검.** `python3 -B "${CLAUDE_PLUGIN_ROOT}/skills/qa-build/scripts/preflight.py"` — `ok:false` 면
   `problems[]` 를 `fix` 와 함께 한꺼번에 보이고 멈춘다. 일부만 고쳐서 진행하지 않는다.
2. **승인 확인.** 머지할 PR(또는 브랜치)과 시나리오 수·요구사항 커버를 보이고, AskUserQuestion 으로
   "이 PR 을 승인하고 머지합니다" 를 확인받는다. 거부하면 멈춘다.
3. **머지.** `python3 -B .qa/scripts/merge.py --pr <N>` (remote 없으면 `--branch <이름>`).
   - exit 2 = 시나리오 이름이 바뀌거나 사라졌다. 목록을 보이고 AskUserQuestion 으로 따로 확인받은 뒤에만
     `--accept-renames` 로 다시 실행한다 (매핑표·이슈 이력이 그 이름에 묶여 있다).
   - exit 1 = 실패. 사유를 보이고 멈춘다. SHA 없이 다음 단계로 가지 않는다.
4. **루프.** `transition.py next` 를 부르고 `action` 을 실행한다 (`orchestrate` 의 전이표).
   - `invoke-agent` → 작업 번들을 서브에이전트에게 넘긴다. 부르기 직전 `transition.py attempt <step>`.
   - `run-script` 의 웹 스냅샷은 `QA_BASE_URL` 이 필요하다. 끝나면 screen-explorer 를 2차로 부른다.
   - `blocked` → 요소를 읽지 못한 gap 이면 `exploration/<플랫폼>/gap-report.md` 를 개발팀 요청으로 보이고 멈춘다.
     임시 locator(xpath 등)로 진행한 gap 은 막지 않는다 — 7번 보고에 `soft_gaps` 로 올린다.
5. **Gate.** 에이전트는 G4 를 뺀 Gate 를 돌려 돌아온다. `transition.py next` 가 `run-script` 로 **전 Gate(G4 포함)** 를
   돌리라고 하면 그대로 실행한다 — G4 는 바뀐 시나리오를 실제 기기·브라우저에서 연속 실행하므로 에뮬레이터·시뮬레이터가
   켜져 있어야 한다. 통과 여부는 `gate-report.json` 이 정한다 — 에이전트의 "통과했다" 는 말은 증거가 아니다.
6. **커밋·PR.** `qa/build/<주제>` 브랜치에서 `qa-scenario` 6 단계와 같이 처리한다.
7. **보고.** 플랫폼별 screen-map 의 화면·요소 수, gap 개수(`soft_gaps` 는 개발팀 요청 대상으로 따로), Gate 결과 표(G1~G7), 코드 PR 링크.

## 하지 않는 것

- 코드 PR 을 머지하지 않는다. 회귀 실행은 CI(`regression.yml`)가 한다.
- Gate 를 건너뛰거나 에이전트가 낸 통과 보고를 그대로 믿지 않는다.
