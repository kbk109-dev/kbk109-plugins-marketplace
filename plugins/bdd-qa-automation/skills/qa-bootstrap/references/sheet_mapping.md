# TC 시트 열 매핑과 변환 예

## 열 대응 제안

`sheet_to_csv.py headers` 가 돌려준 열 이름을 아래 역할에 대응시킨 안을 사용자에게 보인다. 이름이 정확히
맞으면 그대로, 비슷하면 후보로 제안하고, 없으면 "없음" 으로 둔다 (AskUserQuestion — 열마다 묻지 말고 한 번에
표로 보이고 고칠 곳만 받는다).

| 역할 | 필수 | 이런 열 이름이 흔하다 |
|---|---|---|
| `tc_id` | 예 | TC ID, 케이스 번호, No. |
| `title` | 예 | 시나리오, 테스트 케이스, 제목 |
| `expected` | 예 | 기대결과, Expected, 예상 결과 |
| `requirement` | 아니오 | 요구사항, 기능, 모듈, 분류 |
| `precondition` | 아니오 | 사전조건, Precondition |
| `steps` | 아니오 | 절차, 테스트 단계, Steps |
| `priority` | 아니오 | 우선순위, Priority (P0·P1·P2) |
| `platform` | 아니오 | 플랫폼, OS (Android·iOS·Web) |

필수 역할에 열이 없으면 변환을 시작하지 않고 사용자에게 시트를 확인하라고 한다.
결과는 `docs/requirements/sheet-mapping.json` (형식은 `spec-analyze` 의 `column_mapping.md`).

## 변환 예 — 절차는 의도로 줄인다

시트 한 행:

| TC ID | 시나리오 | 사전조건 | 절차 | 기대결과 | 우선순위 | 플랫폼 |
|---|---|---|---|---|---|---|
| TC-001 | 올바른 계정으로 로그인 | 로그인 화면 | 1. 아이디 칸을 탭한다 2. 아이디를 입력한다 3. 비밀번호를 입력한다 4. 로그인 버튼을 탭한다 | 목록 화면이 열린다 | P0 | Web |

Gherkin:

```gherkin
@REQ-1 @web @P0
Scenario: 올바른 계정으로 로그인
  Given 로그인 화면이다
  When 사용자가 올바른 계정으로 로그인한다
  Then 목록 화면이 열린다
```

- `절차` 4단계는 `When` 한 줄이 된다. 조작 순서는 Page Object 가 구현한다.
- `사전조건` → `Given`, `기대결과` → `Then`, `우선순위` → `@P0`, `플랫폼` → `@web`.
- 같은 기대결과의 행(예: 틀린 비밀번호·빈 아이디)은 `Scenario Outline` 으로 묶고, `tc-mapping.csv` 에는 TC 마다
  한 행씩 (같은 `feature`·`scenario`) 남긴다 — 묶어도 TC ID 가 잃어지지 않는다.

## 점검

변환이 끝나면 `.feature` 를 훑어 `When` 에 "탭한다·입력한다·누른다" 가 둘 이상 이어지는 줄이 있는지 본다.
있으면 scenario-author 를 다시 부르고 위 변환 예를 번들 지시에 붙인다.
