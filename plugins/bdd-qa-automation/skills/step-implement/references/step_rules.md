# step 규칙 상세

## Then 에 expect — Gate G3 가 보는 것

G3 는 `Then(...)` 정의 본문에서 `expect` 호출을 찾는다. 주석·문자열·정규식 리터럴 안의 `expect` 는 세지 않는다.
`Then` 이 `expect` 없이 Page Object 메서드만 부르면 반려된다.

```ts
// 반려: 읽기만 하고 단언 없음
Then('오류 메시지가 보인다', async function (this: QaWorld) { await getPage<LoginPage>(this, 'login').errorText(); });
// 통과
Then('오류 메시지가 보인다', async function (this: QaWorld) {
  expect(await getPage<LoginPage>(this, 'login').errorText()).not.toBe('');
});
```

## 대기

```ts
await $(sel).waitForDisplayed({ timeout: 10_000 });   // 좋다
await browser.pause(3000);                            // 쓰지 않는다 — 느리고 깨진다
```

## 재사용

새 step 을 쓰기 전에 `src/steps/` 를 검색한다. 같은 문장의 정의가 둘이면 cucumber 가 모호하다고
거부한다 (Gate G2 의 `failAmbiguousDefinitions`).

## 상태 준비

시나리오가 전제로 삼는 상태(로그인됨·데이터 있음)는 `Given` 이 `src/fixtures/` 의 함수를 불러 만든다. UI 로
매번 로그인하면 느리고 로그인 실패가 모든 시나리오로 번진다 — 가능하면 API·딥링크·저장된 세션으로 준비한다.
