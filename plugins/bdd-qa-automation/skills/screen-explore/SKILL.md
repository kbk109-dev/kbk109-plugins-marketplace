---
name: screen-explore
description: "Rules for the screen-explorer subagent: read page source through appium-mcp and write exploration/<platform>/screen-map.json; missing elements go to gap-report.md, never guessed. Preloaded by that subagent only; /bdd-qa-automation:qa-build is the default entry. Trigger: 'screen-map.json', 'gap-report.md'."
---

# screen-explore — 화면을 읽어 screen-map.json 을 쓴다

screen-explorer 서브에이전트가 시작할 때 주입되는 규칙이다. 시나리오가 닿는 화면의 요소를 **실제로
읽어서** 기록한다. 읽지 못한 것은 `gaps[]` 로 남기고 추측으로 채우지 않는다 — 추측한 locator 는
automation-engineer 가 그대로 코드에 옮겨 나중에 locator-drift 로 보이게 된다.

## 플랫폼별 방법

| 플랫폼 | 방법 |
|---|---|
| Android · iOS | appium-mcp 로 기기 세션을 열어 실제 화면을 읽는다 (`references/mcp_sequence.md`) |
| Web | **appium-mcp 를 쓰지 않는다**(기기 전용). 2단계로 한다 — 아래 |

### Web 2단계

1. **1차:** `features/` 가 닿는 화면을 정해 `exploration/web/requests.json` 에 요청을 쓰고 끝낸다
   (형식은 `.qa/scripts/snapshot_web.ts` 머리 주석). Orchestrator 가 스크립트를 돌려
   `exploration/web/snapshots/<화면>.html` 을 만든다.
2. **2차:** 스냅샷 HTML 을 읽어 `exploration/web/screen-map.json` 을 쓴다.
   번들의 `web_pass` 가 몇 차인지 알려 준다.

## screen-map.json

```json
{
  "schema_version": 1,
  "platform": "web",
  "screens": [
    {"id": "login", "elements": [
      {"name": "username", "locator": {"strategy": "data-testid", "value": "login-username"},
       "evidence": "snapshots/login.html: <input data-testid=\"login-username\">"}
    ]}
  ],
  "gaps": [
    {"screen": "list", "element": "삭제 버튼", "reason": "접근성 식별자도 data-testid 도 없다"}
  ]
}
```

- `screens[].id` 는 Page Object 의 화면 id 와 같다 (소문자·kebab). 시나리오 문장에서 읽은 화면 이름을 쓴다.
- 요소마다 **`evidence`**(어디서 읽었는지: 스냅샷 파일·page source 의 해당 줄)가 필수다. 증거 없는 요소는 올리지 않는다.
- 정본 스키마는 `.qa/scripts/schemas/screen-map.schema.json`. 검증:
  `python3 -B .qa/scripts/validate_schema.py screen-map exploration/<플랫폼>/screen-map.json`.

## appium-mcp 순서 (모바일, 상세 `references/mcp_sequence.md`)

1. `select_device` → `appium_session_management` 로 세션 생성. 앱·기기 값은 `config/capabilities/<플랫폼>.json` 에서 읽는다 (지어내지 않는다).
2. 화면마다: `appium_get_page_source`(주 증거) → `generate_locators`·`appium_find_element` 로 후보가 정확히 1건인지 확인.
3. 다음 화면: `appium_gesture`(탭)·`appium_set_value`(입력). 끝나면 세션을 닫는다.
4. 앱 상태를 지우는 설정(`noReset: false` 등)은 번들의 지시를 따른다. 설정 파일은 고치지 않는다.

## locator 우선순위 (`references/locator_priority.md`)

모바일: `accessibility id` → `id`(resource-id) → `class chain`/`predicate string`(iOS) → `xpath`(마지막 수단).
웹: `data-testid` → `id` → `css` → `xpath`. 위에 후보가 있으면 아래를 쓰지 않는다.
**접근성 식별자가 없으면** 아래 단계로 내려가기 전에 `gaps[]` 에도 적는다 — 개발팀에 식별자를 요청할 근거가 된다.

## gap

`exploration/<플랫폼>/gap-report.md` 에 `gaps[]` 를 사람이 읽을 표(화면·요소·사유·**개발팀 요청 내용**)로 쓴다.

| 상황 | 처리 |
|---|---|
| 요소를 **읽지 못했다** (화면에서 찾을 수 없다) | `gaps[]` 에만 올린다. Orchestrator 는 `blocked` 로 멈추고 이 파일을 개발팀 요청으로 보인다 |
| 요소는 읽었지만 **접근성 식별자가 없어** xpath·텍스트로만 잡힌다 | `gaps[]` 에도 올리고 **같은 `screen`·`name` 으로 `elements[]` 에도** 임시 locator 를 둔다. 코드 작성은 진행된다 (최종 보고의 `soft_gaps`). 식별자가 오면 교체한다 |

임시 locator 가 깨지기 쉬운 이유(문구 변경·다국어)를 `reason` 에 적는다.

## 안전

- 시나리오가 요구하는 화면까지 가는 데만 입력한다. 결제·삭제·전송 같은 되돌릴 수 없는 동작은 하지 않는다.
- 자격증명은 환경 변수(`QA_USER`·`QA_PASSWORD`)로만 받고, 파일·로그·`evidence` 에 값을 쓰지 않는다.
- appium-mcp 는 전달된 허용 목록의 도구만 쓴다. 테스트 코드를 생성해 주는 도구(`appium_generate_tests`)는
  Java/TestNG 용이라 쓰지 않는다.
