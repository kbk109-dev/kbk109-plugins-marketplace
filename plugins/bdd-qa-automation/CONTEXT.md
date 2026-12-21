# 용어 (bdd-qa-automation)

| 용어 | 뜻 |
|---|---|
| 서비스 QA 저장소 | 서비스 하나당 하나. `qa-init` 이 만든다. 이 플러그인의 모든 스킬은 그 안에서 돈다 |
| Orchestrator | 메인 세션. `transition.py` 의 출력을 실행하고 서브에이전트를 부른다 |
| 작업 번들 | `transition.py` 가 에이전트마다 만드는 JSON (입력·출력·쓰기 범위·이전 실패·`then`) |
| Gate | `.qa/scripts/gate.py` 의 G1~G7. 코드가 정하는 합격 판정 |
| 지문 (fingerprint) | 실패를 같은 원인끼리 묶는 12자 해시 = sha1(단계 + 정규화한 첫 오류 줄 + 화면 id) |
| 분류 (category) | `flaky` · `product-defect` · `locator-drift` · `env` (+ 근거 부족은 `unknown`) |
| 시나리오 식별자 | (feature 파일 경로, 시나리오 이름). 이력이 여기에 묶여 있어 이름 변경은 `merge.py` 가 멈춘다 |
| 실행 플랫폼 | `android` · `ios` · `web`. `sdk` 는 실행 대상이 아니라 SDK 샘플 앱을 뜻하는 **플래그** |
| screen-map | 화면 id → 요소 → locator(증거 포함). 탐색의 산출물이고 코드 작성의 유일한 locator 출처 |
| gap | 화면에서 읽지 못한 요소. 추측하지 않고 개발팀 요청으로 올린다 |
| work skill | 서브에이전트가 `skills:` 로 preload 하는 규칙 스킬 6개 |
