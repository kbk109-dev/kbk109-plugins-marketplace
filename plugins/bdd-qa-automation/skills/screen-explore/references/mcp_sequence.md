# appium-mcp 탐색 순서 (Android·iOS)

도구 이름은 `mcp__appium-mcp__<도구>` 다. 에이전트의 `tools` 허용 목록에 있는 것만 쓴다.

1. `select_device` — 연결된 기기·에뮬레이터를 고른다 (여럿이면 번들의 지정을 따른다).
2. `appium_session_management` — 세션을 만든다. 앱 식별자(`appPackage`/`bundleId`)와 `app` 경로는
   `config/capabilities/<플랫폼>.json` 에서 읽는다 — 값을 지어내지 않는다.
3. 화면마다 반복:
   - `appium_get_page_source` — **주 증거.** 요소 속성(`content-desc`·`resource-id`·`name`·`label`)을 여기서 읽는다.
   - `appium_screenshot` — 화면 확인용 (page source 가 비어 보일 때: 웹뷰·게임 등).
   - `generate_locators` — 후보 locator 목록을 얻는다. 결과를 **그대로 믿지 않고** page source 의 속성과 대조한다.
   - `appium_find_element` — 후보 하나가 실제로 하나의 요소를 가리키는지 확인한다.
4. 다음 화면으로: `appium_gesture`(탭·스와이프), `appium_set_value`(입력), `appium_mobile_press_key`(뒤로 등).
   웹뷰가 있으면 `appium_context` 로 전환한다.
5. 끝나면 세션을 닫는다 (`appium_session_management`).

## 원칙

- 한 화면의 요소는 page source 에서 읽은 것만 `elements[]` 에 올린다.
- `evidence` 에는 읽은 속성 한 줄을 그대로 옮긴다 (예: `resource-id="com.example:id/login_submit"`).
- 도구가 실패하면 같은 호출을 되풀이하지 말고 사유를 `gaps[]` 에 적고 다음 화면으로 간다.
