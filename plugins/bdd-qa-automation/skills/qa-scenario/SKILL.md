---
name: qa-scenario
description: "Reads prd/ (or a product-planning:create-prd PRD) and writes docs/requirements/requirements.json plus Gherkin .feature files, ending in a features PR. Needs qa.config.json. Trigger: 'qa-scenario', 'requirements.json', '기획서로 시나리오'. Starting from an existing TC sheet: use /bdd-qa-automation:qa-bootstrap."
---

# qa-scenario — 기획서에서 Gherkin 시나리오 PR 을 만든다

`prd/` 의 기획서(또는 `product-planning:create-prd` 가 만든 PRD)를 읽어 `docs/requirements/requirements.json`
과 `features/*.feature` 를 만들고 **features PR** 에서 멈춘다. PR 을 승인하고 머지하는 것은 QA 가
`/bdd-qa-automation:qa-build` 를 실행하는 행위다.

전제: `qa.config.json` 이 있다. 없으면 `/bdd-qa-automation:qa-init` 을 안내하고 멈춘다.
이미 TC 시트가 있으면 이 스킬이 아니라 `/bdd-qa-automation:qa-bootstrap` 이다.

이 스킬은 **메인 세션이 Orchestrator 로 실행한다.** 먼저 `/bdd-qa-automation:orchestrate` 를 읽어
전이표와 작업 번들 형식을 따른다.

## 순서

1. **입력 확인.** `prd/` 에 기획서가 있는지 본다. PRD 파일을 사용자가 다른 경로로 주면 `prd/` 로
   복사하지 말고 그 경로를 번들의 `inputs` 에 적는다 (`prd/` 는 사람 전용 경로라 에이전트가 쓰지 못한다).
2. **브랜치.** 기점 브랜치에서 `qa/features/<주제>` 를 만든다 (CI 가 이름으로 G5 쓰기 범위를 읽는다).
3. **새 run.** `python3 -B "${CLAUDE_PLUGIN_ROOT}/skills/orchestrate/scripts/transition.py" reset`.
4. **루프.** `transition.py next --until scenarios` 를 부르고, 돌려준 `action` 을 그대로 실행한다.
   - `invoke-agent` → 작업 번들 그대로 서브에이전트(`bdd-qa-automation:spec-analyst`,
     `bdd-qa-automation:scenario-author`)에게 넘긴다. 부르기 직전 `transition.py attempt <step>` 을 호출한다.
   - `run-script` → 명령을 실행한다. `<기준 브랜치>` 같은 자리표시는 실제 ref 로 바꾼다.
   - `await-approval` → 루프를 끝낸다.
   - `blocked` → 사유를 사용자에게 그대로 보이고 멈춘다.
5. **open_questions 처리.** `requirements.json` 의 `open_questions[]` 가 비어 있지 않으면 사용자에게
   (AskUserQuestion) 묻고, 답으로 요구사항이 확정되기 전까지 해당 요구사항의 시나리오는
   `@pending-spec` 로 남긴다. 모호한 것을 에이전트가 추측으로 채우지 않는다.
6. **커밋·PR.** 번들의 `commit` 이 `delegate` 면 바뀐 경로를 모아 `project-conventions:commit-agent` 에
   위임한다 (규칙이 없으면 에이전트가 직접 커밋했다). 사용자 승인 없이 커밋하지 않는다.
   remote 가 있고 `gh` 인증이 있으면 push 승인 후 PR 을 연다. 없으면 브랜치 이름만 알린다.
7. **보고.** 요구사항 수, 시나리오 수, 요구사항별 커버 현황, `@pending-spec` 개수, PR 링크(또는 브랜치).

## 하지 않는 것

- features PR 을 스스로 머지하지 않는다 — 승인은 QA 몫이다.
- 화면 요소·locator 를 시나리오에 쓰지 않는다 (탐색 단계 전이라 알 수 없다).
