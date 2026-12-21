# DECISIONS — 설계 문서와 어긋나 조정한 지점

설계 문서(플러그인 추가 프롬프트)와 이 저장소의 `AGENTS.md` 가 충돌하면 `AGENTS.md` 가 이긴다.
아래는 그 조정과, 구현 중 사실 확인으로 바뀐 결정이다. 확인 날짜는 모두 2026-12-21.

## AGENTS.md 와의 조정

| 항목 | 설계 문서 | 채택 | 이유 |
|---|---|---|---|
| 본문 집필 방식 | `harness-devkit:harness-dev` 로 | **직접 구현** | 상세 명세가 이미 있어 PRD 단계를 다시 돌릴 이유가 없었다. 대신 단위 확인 명령과 실제 서브에이전트 smoke 로 검증했다 |
| `.qa/scripts/**` 경로 | 서비스 저장소 고정 경로 | `validate-marketplace.sh` 검사 4 의 예외에 추가 | 불변식 1(`${CLAUDE_PLUGIN_ROOT}` 기준)은 플러그인이 번들한 스크립트용이다. `.qa/scripts/` 는 `qa-init` 이 서비스 저장소에 복사하고 CI 가 직접 돌리는 파일이라 `.claude/scripts/` 와 같은 "프로젝트 설치 고정 경로"다 |
| 프로젝트 훅 | 설계의 `qa_write_guard.py` | 플러그인 `hooks/` 가 아니라 **`qa-init` 이 사용자 동의로 설치** | AGENTS.md "조건 없는 hooks/ 금지" 의 예외(`commit_agent_gate.py` 와 같은 부류): 옵트인한 저장소에서만 발화하고 `qa.config.json` 이 없으면 무출력, 예외는 fail-open. 탈출구는 없다 |
| `.mcp.json` | 설계에서 appium-mcp 설치 | 플러그인에 두지 않고 **서비스 저장소에 `claude mcp add --scope project`** | AGENTS.md 가 플러그인 루트 `.mcp.json` 을 금지한다. 설치 스킬이 대상 저장소에 등록한다 |
| `commands/` | — | 두지 않음 | 스킬이 이미 `/plugin:skill` 로 호출된다 |
| `icon`·`documentationUrl` | — | 넣지 않음 | 기존 플러그인에 없다. `claude plugin validate` 가 ICON_MISSING 경고를 내지만 결과는 통과다 |

## 사실 확인으로 바뀐 것

| 항목 | 설계 | 채택 | 근거 |
|---|---|---|---|
| appium-mcp | 2.1.x | **3.3.10** 고정 | `npm view appium-mcp` — 최신 3.3.10, engines `>=22.23.4 <23 \|\| >=24.22.1 <25 \|\| >=26.12.1` |
| Appium | 3.x | `appium@3.9.1` (4.1.0 이 있지만 3.x 유지) | npm registry |
| WebdriverIO / `@wdio/*` | — | 10.2.0 | npm registry |
| `@cucumber/cucumber` | — | 13.3.0 | npm registry |
| TypeScript | — | **6.0.3** | npm 최신은 7.1.2 지만 typescript-eslint 8.76.0 의 peer 가 `<6.1.0` 이다 |
| ESLint 설정 | `.eslintrc` | **`eslint.config.mjs`** (flat config) | ESLint 10 은 `.eslintrc` 를 읽지 않는다 |
| `tsconfig` `types` | — | `["node", "@wdio/globals/types", "@wdio/cucumber-framework"]` | 없으면 `browser.saveScreenshot`·`getPageSource`·`getLogs` 가 타입 오류 (G1 이 실제로 잡았다) |
| G2 dry-run | WDIO 경유 | 독립 `cucumber-js --dry-run --format json:` + `NODE_OPTIONS=--import tsx`, **JSON 을 파싱** | 종료 코드는 undefined/ambiguous 를 구분하지 못한다. WDIO 러너는 dry-run 결과를 JSON 으로 내지 않는다 |
| Jira 검색 | `/rest/api/2/search` | **`/rest/api/3/search/jql`** + v3 ADF 본문 | Jira Cloud 의 옛 `/search` 가 제거 중이다 (developer.atlassian.com, Issue search) |
| appium-mcp 환경 | `.mcp.json` 에 `ANDROID_HOME` 참조 | env 참조 없음 — 부모 셸 환경을 물려받는다 | 값이 비면 서버 기동이 막힌다. 선행 요건에 "claude 를 띄운 셸에서 export" 를 적었다 |
| 웹 탐색 | appium-mcp | **`snapshot_web.ts` 가 DOM 저장 → screen-explorer 가 읽음** | appium-mcp 는 Android·iOS 기기 전용이다 |
| 플랫폼 | android/ios/web/sdk 동급 | android/ios/web 은 실행 대상, **`sdk` 는 플래그** | `@sdk` 시나리오는 `@android` 나 `@ios` 를 함께 달아야 한다 (G6) |
| `@pending-spec` | 실행에서 제외 | 태그 식에 `not @pending-spec` 추가 | 처음 구현에서 빠져 있었다 (실제 서브에이전트가 쓴 시나리오로 확인) |
| G4 대상 | 모든 플랫폼 | 그 플랫폼에서 도는 시나리오가 있는 플랫폼만 | 태그 식이 전부 걸러내면 러너가 0개를 돌리고 "통과"로 끝났다 |
| 코드 PR 의 G5 | `automation-engineer` | **`screen-explorer,automation-engineer`** | 코드 PR 의 diff 에는 탐색 산출물(`exploration/`)이 함께 실린다. 시나리오 PR 도 `spec-analyst,scenario-author` |
| scenario-author 쓰기 범위 | `features/`, `coverage/` | + **`docs/tc-mapping.csv`** | 매핑표의 `feature`·`scenario` 열은 시나리오를 쓴 쪽만 안다. 실제 서브에이전트가 이 열을 못 채우고 반환했다 (훅이 막았다). 열 단위 구분은 G5 가 경로 단위라 하지 않는다 |
| healer 쓰기 범위 | `src/pages/` | `src/pages/` + **`heal/`** | `heal-report.md` 를 쓸 곳이 필요하다. `triage/` 는 triage-analyst 몫이라 새로 `heal/` 을 연다 |
| 서브에이전트 커밋 | 에이전트가 커밋 | 번들 `commit: self\|delegate` | commit-agent 규칙이 있는 저장소는 게이트가 서브에이전트의 커밋도 막고 에이전트에 `Agent` 도구가 없다. 규칙이 있으면 Orchestrator 가 `commit-agent` 에 위임한다 |
| `hooks`·`mcpServers` frontmatter | — | 에이전트에 쓰지 않음 | 플러그인 서브에이전트는 이 키를 무시한다 (code.claude.com/docs/en/sub-agents.md) |

## 참고한 출처

- npm registry (`npm view <패키지> version engines peerDependencies`)
- Claude Code 문서: sub-agents.md (`skills` preload, `tools` MCP 와일드카드, 플러그인 서브에이전트 제한), hooks.md
  (`agent_id`·`agent_type` 입력), mcp.md (`claude mcp add --scope project`, `.mcp.json` 확장, 승인 프롬프트),
  plugins-reference.md
- WebdriverIO 문서 — Cucumber `cucumberOpts` (`import`·`tags`·`retry`·`format`·`dryRun`·`failAmbiguousDefinitions`)
- Jira Cloud REST v3 — Issue search (`/rest/api/3/search/jql`)

## 이 구현에서 직접 확인한 것

- `claude plugin validate` 가 스킬 11개와 에이전트 6개를 인식하고 통과한다.
- `claude -p --plugin-dir` 로 `bdd-qa-automation:spec-analyst` 를 실제로 호출했을 때 `Preloaded skill 'bdd-qa-automation:spec-analyze'`
  가 디버그 로그에 남고, 프로젝트 훅이 플러그인 접두어 `agent_type` 을 알아보고 범위 밖 쓰기를 거부했다.
- scenario-author 가 쓴 시나리오가 G5·G6·G7 을 통과했다 (미정 항목은 `@pending-spec`).
- Android: 에뮬레이터 `Pixel_10_qa` + 공개 데모 앱 + Appium 3.9.1(uiautomator2 8.7.3)에서 screen-explorer 가 appium-mcp 3.3.10 으로 화면을 읽어 `screen-map.json` 을 썼고(접근성 식별자 5개 + 식별자 없는 요소 1개는 임시 xpath 와 gap), automation-engineer 가 Page Object·step 을 쓴 뒤 Gate G4(3회 연속 통과)가 실기기 환경에서 통과했다. 이 과정에서 최신 `appium-uiautomator2-driver`(10.x)·`appium-xcuitest-driver`(13.x)의 peer 가 `appium@^4` 라 Appium 3.9.1 과 맞지 않음을 확인했고, 설치기가 고른 8.7.3·12.22.8 을 `appium:drivers` 스크립트에 고정했다.
- TC 시트 입력: spec-analyst 가 시트 4행을 요구사항 3개로 묶고, scenario-author 가 `When` 에 조작 순서 없이 의도 한 줄로 썼다.
- 웹: 최소 웹앱 + headless Chrome 으로 G1~G7 통과, `run.py` 회귀, locator-drift 지문화, `transition.py` 루프,
  healer 방식 패치 후 재통과. Jira 는 모의 서버로 생성·코멘트 확인.
