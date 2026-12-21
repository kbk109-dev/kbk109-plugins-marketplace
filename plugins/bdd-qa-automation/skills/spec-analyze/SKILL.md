---
name: spec-analyze
description: "Rules for the spec-analyst subagent: map TC-sheet columns or PRD sections to docs/requirements/requirements.json and tc-mapping.csv; ambiguity goes to open_questions[]. Preloaded by that subagent only; /bdd-qa-automation:qa-scenario is the default entry. Trigger: 'requirements.json', 'open_questions'."
---

# spec-analyze — 기획서·TC 시트를 requirements.json 으로 옮긴다

spec-analyst 서브에이전트가 시작할 때 주입되는 규칙이다. 작업 번들이 입력·출력·쓰기 범위를 정한다.

## 하는 일

1. 입력(`prd/` 의 기획서 또는 TC 시트 + `docs/requirements/sheet-mapping.json`)을 읽는다.
2. 기능 요구사항을 **관찰 가능한 단위**로 쪼개 `docs/requirements/requirements.json` 에 쓴다.
3. TC 시트면 `docs/tc-mapping.csv`(`tcid,requirement,feature,scenario`)의 `tcid`·`requirement` 열을 채운다.
   `feature`·`scenario` 열은 scenario-author 가 채운다.

## requirements.json

```json
{
  "schema_version": 1,
  "source": "prd/login.md",
  "requirements": [
    {"id": "REQ-1", "title": "올바른 계정으로 로그인하면 목록 화면이 열린다",
     "source": "prd/login.md#로그인", "platforms": ["android", "web"]}
  ],
  "open_questions": [
    {"requirement": "REQ-2", "question": "비밀번호 5회 오류 시 잠금 시간은 몇 분인가?"}
  ]
}
```

- `id` 는 `REQ-<숫자>` 이고 한 번 정하면 바꾸지 않는다 (시나리오 태그 `@REQ-1` 이 가리킨다). 기존 파일이
  있으면 읽고 이어 쓴다 — 이미 있는 ID 의 의미를 바꾸지 않고, 새 요구사항은 다음 번호를 쓴다.
- `title` 은 한 문장, 사용자가 보는 결과로 쓴다. 구현 방법·화면 요소는 쓰지 않는다.
- `platforms` 를 생략하면 모든 플랫폼에 해당한다. 기획서가 플랫폼을 구분하면 그대로 옮긴다.
- 스키마 검증: `python3 -B .qa/scripts/validate_schema.py requirements docs/requirements/requirements.json`.

## 모호함은 추측하지 않는다

기획서에 없거나 서로 모순되는 수치·조건·예외는 요구사항에 채워 넣지 말고 `open_questions[]` 에
**요구사항 ID + 질문 한 문장**으로 쓴다. 질문이 있는 요구사항도 `requirements[]` 에는 올린다 — 확정된
부분만 title 에 쓴다. 이 질문은 Orchestrator 가 사용자에게 전달하고, 답이 오기 전까지 scenario-author 는
해당 시나리오에 `@pending-spec` 을 달아 실행 대상에서 뺀다.

## TC 시트 입력일 때

- `sheet-mapping.json` 의 열 대응(`references/column_mapping.md`)만 믿는다. 열 이름을 다시 추측하지 않는다.
- TC 한 행 = 요구사항 하나가 아니다. 같은 요구사항을 검증하는 행들은 한 `REQ` 로 묶고, 각 행의 TC ID 를
  `tc-mapping.csv` 에 그 `REQ` 와 함께 적는다.
- "절차" 열의 조작 순서는 요구사항이 아니다 — 기대 결과(`expected`)에서 요구사항을 뽑는다.
- 시트에 요구사항 ID 열이 없으면 `REQ` 를 새로 부여한다.

## 끝내기 전에

`then` 의 검증 명령을 실행해 통과를 확인한다. 실패하면 첫 위반부터 고친다.
