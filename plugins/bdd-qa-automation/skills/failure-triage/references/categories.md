# 분류 신호표

| 신호 | 가리키는 분류 |
|---|---|
| `no such element` / `NoSuchElementError` / `element wasn't found`, 같은 화면의 다른 요소는 정상 | `locator-drift` (대체 요소가 화면에 있으면) / `product-defect` (기능이 사라졌으면) |
| `expect(...).toBe(...)` 불일치, 잘못된 화면, 화면에 오류 메시지 | `product-defect` |
| `stale element reference`, `timeout`, `element not interactable` 인데 요소는 보인다 | `flaky` |
| `session not created`, `ECONNREFUSED`, `Could not find a connected Android device`, `ERR_CONNECTION`, 5xx | `env` |
| 근거 부족, 아티팩트 없음 (`artifacts: null`) | `unknown` |

## 반복 실행 증거

`run.py --repeat N` 으로 돌린 결과에서 일부만 실패했다면 `flaky` 의 강한 근거다 (고체·불안정·고장 분할:
전부 통과 / 일부 통과 / 전부 실패). 전부 실패하는데 재현도 되면 `flaky` 가 아니다.

## 근거 없는 분류 금지

아티팩트가 없는 묶음(`artifacts: null`)은 화면 증거를 볼 수 없다. 이 경우 로그 한 줄만으로 `locator-drift`
라고 하지 않는다 — `unknown` 이거나, 오류 문자열이 `env` 신호표에 명확히 맞을 때만 `env` 다.
