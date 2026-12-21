# TC 시트 열 매핑 (`docs/requirements/sheet-mapping.json`)

시트마다 열 이름이 다르므로 사용자가 확인한 대응을 파일로 남긴다 (`qa-bootstrap` 이 만든다).

```json
{
  "schema_version": 1,
  "file": "docs/requirements/tc-sheet.csv",
  "columns": {
    "tc_id": "TC ID",
    "requirement": "요구사항",
    "title": "시나리오",
    "precondition": "사전조건",
    "steps": "절차",
    "expected": "기대결과",
    "priority": "우선순위",
    "platform": "플랫폼"
  }
}
```

| 역할 | 필수 | 쓰임 |
|---|---|---|
| `tc_id` | 예 | `tc-mapping.csv` 의 `tcid` |
| `title` | 예 | 시나리오 이름의 재료 |
| `expected` | 예 | `Then` 의 재료. 요구사항 도출의 근거 |
| `requirement` | 아니오 | 있으면 `REQ` 묶음의 기준 |
| `precondition` | 아니오 | `Given` 의 재료 |
| `steps` | 아니오 | **조작 순서.** `When` 에 옮기지 않는다 — 의도를 한 줄로 요약하는 재료일 뿐이다 |
| `priority` | 아니오 | `P0`·`P1`·`P2` → 같은 이름의 태그 `@P0`·`@P1`·`@P2` |
| `platform` | 아니오 | 플랫폼 태그 (`Android`·`iOS`·`Web` → `@android`·`@ios`·`@web`) |

대응하는 열이 없는 역할은 키를 생략한다. `columns` 에 없는 열은 무시한다.
