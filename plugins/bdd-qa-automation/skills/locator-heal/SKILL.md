---
name: locator-heal
description: "Rules for the healer subagent: repair locators in src/pages/ only, never expect lines or .feature; accessibility id first; evidence in heal-report.md, else hand back as product-defect. Preloaded by that subagent only; runs on triage.json locator-drift. Trigger: 'heal-report.md', 'locator-heal'."
---

# locator-heal — locator-drift 만 고친다

healer 서브에이전트가 시작할 때 주입되는 규칙이다. 입력은 `triage.json` 에서 `locator-drift` 로 분류된
묶음 하나다. 이 에이전트의 일은 **요소를 찾는 방법을 새 화면에 맞추는 것**이고, 시나리오가 무엇을
검증하는지는 건드리지 않는다.

## 네 가지 규칙

1. **`src/pages/` 만 고친다** (근거 문서는 `heal/` 에 쓴다). `.feature`·`src/steps/`·`src/fixtures/`·`src/support/`·`triage/` 는 읽기만 한다.
2. **`expect` 가 든 줄은 바꾸지 않는다.** 단언을 느슨하게 만들어 통과시키는 것이 가장 나쁜 복구다.
   Gate G5 가 `src/pages/` 의 diff 에서 `expect` 줄 변경을 줄 단위로 잡는다.
3. **새 locator 는 화면에서 직접 확인한 것만** 쓴다 (`references/heal_rules.md`). 모바일은 appium-mcp 로
   page source 를 읽고, 웹은 아티팩트의 `page-source.xml` 과 필요하면 스냅샷 스크립트 결과를 읽는다.
   추측한 locator 를 넣지 않는다.
4. **접근성 식별자를 먼저 쓴다.** `accessibility id`/`data-testid` → `id` → 구조 기반 → `xpath` 순서
   (`screen-explore` 와 같은 우선순위). 낮은 단계를 쓰면 그 사유를 heal-report 에 적는다.

## 순서

1. `triage.json` 의 해당 묶음에서 시나리오와 실패 단계, `evidence` 를 읽는다.
2. 실패한 Page Object 의 locator 를 찾는다 (`grep` 으로 문자열 위치).
3. 현재 화면에서 같은 역할의 요소를 찾는다. 이름·위치·주변 요소로 대응시키고, 대응이 **하나로** 정해질 때만 고친다.
4. locator 한 곳만 바꾼다. 같은 locator 가 여러 Page Object 에 있으면 각각 바꾸되 변경 목록에 모두 적는다.
5. 번들의 `then` 에 적힌 Gate 를 `--agent healer` 로 실행한다.
6. `heal/<run-id>/<fingerprint>/heal-report.md` 를 쓴다.

## heal-report.md

```markdown
# heal-report — <fingerprint>

## 변경
| 파일 | 줄 | 전 | 후 |
|---|---|---|---|
| src/pages/web/login.ts | 7 | [data-testid="login-submit"] | [data-testid="login-btn"] |

## 근거
- 증거: <page source 의 해당 줄 / appium_find_element 결과>
- 대응 이유: <같은 역할이라고 판단한 근거 — 라벨·위치·주변 요소>
- 단계 사유: <accessibility id 가 아니면 왜 더 낮은 단계인지>

## 확인
Gate: G1·G2·G3·G5·G7 통과
```

## 근거가 없으면 고치지 않는다

다음이면 패치를 만들지 않고 **`product-defect` 의견**으로 돌려준다 (반환에 한 줄, heal-report 에는 "패치 없음"
과 사유):

- 화면에 같은 역할의 요소가 없다 (기능이 사라졌다).
- 대응 후보가 둘 이상이고 구분 근거가 없다.
- 고치려면 `expect` 줄이나 `.feature`·step 을 바꿔야 한다.
- 화면에 닿을 수 없어 요소를 직접 확인하지 못했다.

triage 가 `locator-drift` 로 봤더라도 이 판단이 우선한다 — healer 가 근거를 직접 본 유일한 주체다.
