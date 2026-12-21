# ASSUMPTIONS — 확정하지 못한 것

값을 정하지 못해 가정으로 둔 것과, 구현했지만 검증하지 못한 것. 바꾸려면 아래 위치를 고친다.

## 기준값 (qa.config.json `thresholds`)

| 값 | 기본 | 근거 |
|---|---|---|
| `gate_repeat` — G4 연속 통과 횟수 | 3 | 간헐 실패를 걸러내려는 최소 반복. 느리면 줄이고, flaky 가 새면 늘린다 |
| `rewrite_max` — 한 단계 재작성 상한 | 2 | 같은 접근의 3회째는 전략 전환이 필요하다는 저장소 규칙에서 한 번 덜 |
| `flaky_rerun_max` — flaky 재실행 상한 | 3 | G4 와 같은 횟수 |
| `rca_repeat_min` — RCA 를 쓰는 반복 횟수 | 3 | 이전 run 에서 이 지문이 3회 이상이면 반복 결함으로 본다 |
| `dispatch.routes.env.min_repeats` | 2 | 환경 문제는 한 번 나고 사라지는 일이 많다 |

## 구현하지 않았다

- **영상 프레임 차이 임계값** — 설계 문서가 임계값을 정하지 않았고 영상 아티팩트는 수집하지 않는다. 스크린샷·page source·콘솔만 쓴다.
- **알림** — 알림 채널(Slack 등)은 만들지 않았다.
- **Jira Cloud 외** — Server/Data Center, OAuth 는 없다. basic auth(`JIRA_USER` + `JIRA_TOKEN`)만.

## 검증하지 못했다

- **iOS** — 파일(`wdio.ios.conf.ts`, capabilities)은 만들었지만 실기기·시뮬레이터로 돌려 보지 못했다. WebDriverAgent 서명은 사람 몫.
- **appium-mcp 허용 목록의 빠진 도구** — Android 에뮬레이터 탐색은 실행해 통과했지만(`select_device`·`appium_session_management`·`appium_find_element`·`appium_get_page_source`·`generate_locators`·`appium_gesture`·`appium_set_value` 사용) iOS·웹뷰 컨텍스트 전환 등에 다른 도구가 필요하면 에이전트 `tools` 에 더한다.
- **CI 의 triage 잡** — `regression.yml` 은 run → fingerprint 까지 돌고 triage → dispatch 잡은 선택(`vars.QA_TRIAGE_ENABLED`)이다. `claude -p` 호출 형식과 API 키 처리는 실제 CI 에서 확인하지 않았다.
- **`browser.getLogs`** — Chrome 은 동작을 확인했다(`console.json` 생성). Android `logcat`·iOS `syslog` 타입은 에뮬레이터/기기에서 확인하지 않았다.
- **`actions/download-artifact`** — `v7` 태그가 있음을 확인했다 (최신은 v8.0.2). `upload-artifact@v7` 과 짝을 맞춰 v7 을 썼고 v8 로 올리는 것은 하지 않았다. 워크플로 자체를 GitHub 에서 돌려 보지는 못했다.
- **Windows** — 경로·셸 명령은 macOS/Linux 를 가정한다.

## 관찰

- **같은 원인이 단계별로 갈라진다.** 지문에 실패한 step 이 들어가므로, 같은 locator 가 사라져도 그 요소를 거치는 step 이
  다르면 지문이 여럿이 된다 (실험: 3개 시나리오 → 3개 지문). 이슈가 늘어나는 쪽이라 안전하지만, 묶음 수를 줄이려면
  triage-analyst 가 묶음들의 `hypothesis` 를 같게 쓰고 `dispatch.py` 가 라벨로 중복을 합치게 하는 방법이 있다. 아직 하지 않았다.
- **서브에이전트 Bash 권한.** 비대화형(`claude -p`) 에서는 허용되지 않은 `python3 -B .qa/scripts/…` 가 막혀 에이전트가
  검증을 못 돌렸다. 대화형에서는 승인 프롬프트가 뜬다. README 선행 요건에 허용 규칙을 적었다.
