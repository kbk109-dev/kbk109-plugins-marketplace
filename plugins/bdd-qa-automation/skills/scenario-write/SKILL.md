---
name: scenario-write
description: "Rules for the scenario-author subagent: write .feature files from requirements.json, one Scenario per behavior, Scenario Outline for variants, @REQ-* tags. Preloaded by that subagent only; /bdd-qa-automation:qa-scenario is the default entry. Trigger: '.feature', '@REQ-', '@pending-spec'."
---

# scenario-write — requirements.json 으로 .feature 를 쓴다

scenario-author 서브에이전트가 시작할 때 주입되는 규칙이다. 시나리오는 **사용자 행동과 관찰 가능한
결과**만 담는다. 화면 요소·locator·좌표는 이 단계에서 알 수 없고 쓰지 않는다 — 탐색 뒤에
automation-engineer 가 코드에서 해결한다.

## 쓰는 것

- `features/<주제>.feature` — 파일 하나에 `Feature` 하나. 요구사항 묶음 단위로 나눈다.
- `coverage/coverage.md` — 요구사항 ID → 시나리오 목록 표. `@pending-spec` 인 것은 따로 표시한다.
- TC 시트 입력이면 `docs/tc-mapping.csv` 의 `feature`·`scenario` 열을 채운다 (spec-analyst 가 `tcid`·`requirement` 를 채워 뒀다).

## 규칙 (예시는 `references/gherkin_rules.md`)

1. **Gherkin 키워드는 영어**(`Feature`/`Scenario`/`Given`/`When`/`Then`)다. 이름과 문장은 어느 언어든 된다.
2. **행동 하나에 `Scenario` 하나.** 입력값만 다른 변형은 `Scenario Outline` + `Examples`.
3. **`Then` 은 화면에서 관찰되는 결과**다. "오류가 표시된다", "목록에 3개 항목이 보인다".
   내부 상태·API 응답·DB 값은 `Then` 이 아니다.
4. **`When` 은 의도 한 줄**이다 — "사용자가 올바른 계정으로 로그인한다". 클릭·입력의 나열("아이디 칸을 누른다,
   입력한다, 버튼을 누른다")은 구현 세부라 `When` 에 쓰지 않는다. 시트의 "절차" 열을 그대로 옮기지 않는다.
5. **`Given` 은 상태**다 ("로그인 화면이다"). 상태를 만드는 조작은 코드(fixture)가 한다.
6. **자격증명·URL·계정은 쓰지 않는다.** 필요하면 "올바른 계정" 같은 역할 이름으로 쓰고 코드가
   환경 변수로 해결한다 (Gate G7 이 비밀을 잡는다).

## 태그 (Gate G6 이 검사한다)

| 태그 | 규칙 |
|---|---|
| `@REQ-<id>` | **모든 시나리오에 필수.** `requirements.json` 에 있는 ID 여야 한다. 요구사항마다 시나리오가 하나 이상 |
| `@android` `@ios` `@web` | 그 플랫폼에서만 돈다. **하나도 안 달면 모든 플랫폼에서 돈다** |
| `@sdk` | SDK 샘플 앱 시나리오. **반드시 `@android` 나 `@ios` 를 함께** 단다 (실행 기기가 필요하다) |
| `@manual` | 자동화하지 않는다 (사람이 확인) |
| `@pending-spec` | `open_questions[]` 가 풀리기 전. 실행에서 뺀다 |
| `@quarantine` · `@deprecated` | 사람·Orchestrator 가 단다. 새로 쓰지 않는다 |
| `@P0` `@P1` `@P2` | 우선순위 (선택) |

플랫폼 태그는 실행 태그 식(`.qa/scripts/_common.py` 의 `tag_expression`)이 읽는다 — 임의의 태그를
쓰지 않는다.

## 모호한 요구사항

`open_questions[]` 에 걸린 요구사항은 확정된 부분만 시나리오로 쓰고 나머지는 `@pending-spec` 시나리오로
뼈대만 둔다 (`Then` 은 `# TODO: <질문>` 주석). 숫자·조건을 추측해 채우지 않는다.

## 이름은 영구 식별자다

시나리오 이름은 `(feature 파일 경로, 시나리오 이름)` 으로 이력(매핑표·이슈·quarantine)에 묶인다.
이미 머지된 시나리오의 이름을 바꾸거나 파일을 옮기면 `merge.py` 가 멈춘다. 기존 `.feature` 를 고칠 때는
이름을 그대로 두고 단계만 수정한다.

## 끝내기 전에

`then` 의 Gate 명령(G5·G6·G7)을 실행한다. 위반이 나오면 첫 줄부터 고친다.
