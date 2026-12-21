# 접근성 식별자 계약 (개발팀 ↔ QA)

QA 자동화의 locator 는 화면 구조가 아니라 **개발팀이 약속한 식별자**에 묶인다. 이 문서가 그 약속이다.
`screen-explorer` 가 찾지 못한 요소는 `exploration/<platform>/gap-report.md` 로 올라오고,
이 문서의 규칙을 어긴 항목이 개발팀 요청이 된다.

## 규칙

| 플랫폼 | 식별자 | 비고 |
|---|---|---|
| Android | `content-desc` (accessibility id) | `resource-id` 는 보조. xpath 는 쓰지 않는다 |
| iOS | `accessibilityIdentifier` | `label` 은 번역에 따라 바뀌므로 locator 로 쓰지 않는다 |
| Web | `data-testid` | CSS 클래스·DOM 순서에 기대지 않는다 |

- 이름은 `<화면>-<요소>` kebab-case: `login-submit`, `list-item-title`. 같은 의미의 요소는 플랫폼이
  달라도 같은 이름을 쓴다.
- 이름은 한 번 정하면 바꾸지 않는다. 바꿔야 하면 PR 설명에 알리고 QA 에게 먼저 공유한다
  (바뀌면 `locator-drift` 로 잡히고 healer 가 고치지만, 의미가 달라진 변경은 결함으로 분류된다).
- 목록의 각 항목에는 고유 식별자를 붙인다 (`list-item-<id>`).

## 이 저장소의 화면·요소

(서비스에 맞게 채운다 — 사람만 고치는 파일이다.)
