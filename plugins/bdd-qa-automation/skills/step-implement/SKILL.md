---
name: step-implement
description: "Rules for the automation-engineer subagent: write src/steps, src/pages/<platform> and src/fixtures from .feature plus screen-map.json; every Then needs an expect. Preloaded by that subagent only; /bdd-qa-automation:qa-build is the default entry. Trigger: 'Page Object', 'step 정의'."
---

# step-implement — 시나리오와 화면 지도로 테스트 코드를 쓴다

automation-engineer 서브에이전트가 시작할 때 주입되는 규칙이다. 입력은 `features/` 와
`exploration/<플랫폼>/screen-map.json` 이다. **locator 는 screen-map 에 있는 것만** 쓴다.

## 구조 (상세 `references/page_object_pattern.md`)

```
src/steps/<주제>.steps.ts      step 정의 — 플랫폼을 모른다
src/pages/<화면>.ts            화면 인터페이스 (플랫폼 공통)
src/pages/<platform>/<화면>.ts 플랫폼별 Page Object — locator 는 여기만
src/pages/index.ts             팩토리 registry (화면을 추가하면 한 줄 넣는다)
src/fixtures/                  테스트 데이터·상태 준비
```

- step 정의는 `getPage<LoginPage>(this, 'login')` 로 화면을 얻고, 인터페이스의 메서드만 부른다.
  플랫폼 분기(`if (world.platform === ...)`)는 step 에 쓰지 않는다 — 분기는 팩토리 몫이다.
- locator 문자열은 Page Object 파일 안에서만 쓴다. step·fixture 에 흩어지면 healer 가 `src/pages/` 만
  고쳐서는 복구할 수 없다.
- 요소 이름은 screen-map 의 `name` 을 그대로 쓴다 (`username` → `get username()`).

## step 규칙 (상세 `references/step_rules.md`)

1. **모든 `Then` step 에는 `expect` 가 있어야 한다.** 값을 읽기만 하고 단언하지 않는 `Then` 은 항상
   통과해 시나리오가 아무것도 검증하지 않는다 — Gate G3 가 정규식으로 반려한다.
2. **`Then` 의 `expect` 는 Page Object 안으로 숨기지 않는다.** healer 는 `expect` 줄을 건드릴 수 없고
   `src/pages/` 만 고친다. 단언이 Page Object 안에 있으면 healer 가 단언을 바꾸게 되는 구조가 된다.
   Page Object 는 값을 돌려주고, `expect` 는 step 에서 한다.
3. **고정 대기 금지.** `browser.pause()` 대신 `waitForDisplayed`·`waitUntil` 같은 조건 대기를 쓴다.
4. **step 문장과 `.feature` 문장이 정확히 일치해야 한다.** 일치하지 않으면 undefined step (Gate G2).
   기존 step 을 재사용할 수 있으면 새로 만들지 않는다 (모호한 정의도 G2 반려).
5. **비밀을 쓰지 않는다.** 계정·URL 은 `process.env.*` 로 읽는다 (Gate G7).
6. `src/support/`·`config/` 는 사람 전용이라 읽기만 한다. 훅·월드가 부족하면 반환에 적는다.

## 순서

1. `features/*.feature` 에서 step 문장을 모은다 → 중복을 합친다.
2. 화면 id 마다 인터페이스 + 플랫폼별 Page Object 를 쓰고 `index.ts` registry 에 등록한다.
3. step 정의를 쓴다.
4. `then` 의 Gate 명령(G1·G2·G3·G5·G6·G7)을 실행한다. 실패하면 **출력의 첫 위반부터** 고친다.
   같은 위반이 두 번 반복되면 접근을 바꾼다 (번들의 `previous_failures` 참조).

## 구현 불가능한 시나리오

screen-map 에 요소가 없거나 `gaps[]` 에 있는 동작은 코드를 지어내지 않는다. 해당 step 은 구현하지
않고 반환에 "구현 불가: <시나리오> — <사유>" 로 적는다 (Orchestrator 가 처리한다). 미구현 step 이 남으면
G2 가 반려하므로 이 경우 그 시나리오에 `@manual` 이 필요하다는 의견을 함께 적는다 — 태그는 직접 달지 않는다
(`features/` 는 이 에이전트의 쓰기 범위가 아니다).
