---
name: qa-bootstrap
description: "Converts an existing TC sheet (CSV/XLSX) into Gherkin .feature files and docs/tc-mapping.csv via spec-analyst then scenario-author, ending in a features PR. Needs qa.config.json. Trigger: 'qa-bootstrap', 'tc-mapping.csv', 'TC 시트 Gherkin 변환'. For a PRD instead of a sheet use /bdd-qa-automation:qa-scenario."
---

# qa-bootstrap — 기존 TC 시트를 Gherkin 으로 옮긴다

CSV/XLSX TC 시트를 읽어 `docs/requirements/requirements.json`, `docs/tc-mapping.csv`(TC ID ↔ 시나리오),
`features/*.feature` 를 만들고 **features PR** 에서 멈춘다. 이후는 `qa-scenario` 와 같다 —
QA 가 `/bdd-qa-automation:qa-build` 를 실행하면 승인이다.

전제: `qa.config.json` 이 있다 (없으면 `/bdd-qa-automation:qa-init`). 시트 없이 기획서만 있으면
`/bdd-qa-automation:qa-scenario` 다. 메인 세션이 Orchestrator 로 실행하므로
`/bdd-qa-automation:orchestrate` 를 먼저 읽는다.

## 순서

1. **시트 읽기.** 파일 경로를 받는다 (Google Sheets 는 CSV/XLSX 로 내려받은 파일).
   `python3 -B "${CLAUDE_PLUGIN_ROOT}/skills/qa-bootstrap/scripts/sheet_to_csv.py" headers <파일> [--sheet 이름]`
   으로 열 이름과 견본 3행을 본다. XLSX 의 시트가 여럿이면 어느 시트인지 묻는다.
2. **열 매핑 확인 (AskUserQuestion).** 시트마다 열 이름이 다르다 — 추측으로 정하지 않는다.
   `references/sheet_mapping.md` 의 표준 역할(`tc_id`, `requirement`, `title`, `precondition`, `steps`,
   `expected`, `priority`, `platform`)에 열을 대응시킨 안을 보여 주고 사용자가 고친다.
   확정되면 `docs/requirements/sheet-mapping.json` 으로 저장한다 — 다음 번에는 묻지 않는다.
3. **CSV 로 정규화.** XLSX 면 `sheet_to_csv.py convert <파일> docs/requirements/tc-sheet.csv`. CSV 는 그대로 쓴다.
4. **새 run + 브랜치.** `qa/features/<주제>` 를 만들고 `transition.py reset` (qa-scenario 2~3 단계와 같다).
5. **루프.** `transition.py next --until scenarios`. spec-analyst 는 `prd/` 대신 시트와
   `sheet-mapping.json` 을 입력으로 받는다 (번들의 `inputs` 에 적는다).
6. **조작 순서 점검.** 시트의 "절차" 열은 조작 순서다 — `When` 에 옮기면 안 된다. 끝난 `.feature` 를
   훑어 `When` 이 클릭·입력 나열이면 scenario-author 를 다시 부른다 (`references/sheet_mapping.md` 의 변환 예).
7. **커밋·PR·보고** 는 `qa-scenario` 6~7 단계와 같다. 보고에 `tc-mapping.csv` 의 TC 수와 시나리오 수를 더한다.

## 하지 않는 것

- 시트의 TC 를 일대일로 Scenario 로 만들지 않는다 — 같은 행동의 변형은 `Scenario Outline` 으로 묶는다.
  대신 `tc-mapping.csv` 가 TC ↔ 시나리오 대응을 잃지 않게 한다.
- 시트 내용(실제 TC)을 플러그인 쪽에 남기지 않는다.
