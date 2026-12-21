# locator 우선순위

| 순위 | 모바일 | 웹 | 안정성 |
|---|---|---|---|
| 1 | `accessibility id` (Android `content-desc`, iOS `accessibilityIdentifier`) | `data-testid` | 개발자가 테스트용으로 고정한 값이라 UI 개편에 견딘다 |
| 2 | `id` (Android resource-id) | `id` | 안정적이지만 리팩터링에 바뀔 수 있다 |
| 3 | iOS `class chain` / `predicate string` | `css` | 구조에 의존한다 |
| 4 | `xpath` | `xpath` | 마지막 수단. 구조가 바뀌면 깨진다 |

- 텍스트(보이는 문자열) locator 는 번역·문구 변경에 깨지므로 쓰지 않는다. 문구를 검증하는 것은 `Then` 의 몫이다.
- 접근성 식별자는 접근성 계약(`docs/a11y-contract.md`)이 정한다. 계약에 있는데 화면에 없으면 개발 결함이고,
  계약에 없는 요소면 계약 추가 요청이다 — 어느 쪽이든 `gaps[]` 에 적는다.
