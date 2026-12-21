# bdd-qa-automation

TC 시트나 기획서에서 Gherkin 시나리오와 TypeScript 테스트 코드(Cucumber · WebdriverIO · Appium)를
에이전트가 쓰게 하고, **합격 판정·회귀 실행·실패 지문·Jira 등록은 LLM 없는 스크립트가 하게 한다.**
서비스마다 QA 저장소를 하나 만들고(`qa-init`), 그 저장소 안에서 모든 작업을 한다.

## 설치

```
/plugin install bdd-qa-automation@kbk109-plugins-marketplace
```

## 왜 이렇게 나눴나

에이전트는 코드를 쓰고, 스크립트가 통과를 정한다. 에이전트가 자기 결과를 "통과했다" 고 말하는 것은
증거가 아니다 — Gate(G1~G7)가 같은 입력에서 같은 결과를 내는 코드로 합격을 판정한다.
각 에이전트는 쓸 수 있는 경로가 정해져 있고(훅과 Gate G5 가 같은 규칙 파일로 검사), 회귀 실패는
지문(fingerprint)으로 묶여 분류된 뒤에야 에이전트가 읽는다. 설계 근거는
[`docs/adr/0001-llm-writes-scripts-judge.md`](./docs/adr/0001-llm-writes-scripts-judge.md).

## 흐름

```
qa-init ──▶ qa-scenario (기획서) ─┐
            qa-bootstrap (TC 시트) ┴▶ features PR  ──(QA 가 qa-build 실행 = 승인)──▶
qa-build: merge → screen-explorer → automation-engineer → Gate G1~G7 ──▶ 코드 PR (사람이 머지)
회귀(CI) ──▶ run.py → fingerprint.py → triage-analyst → healer | 재실행 | dispatch.py(Jira)
```

사람이 개입하는 지점: features PR 승인(`qa-build` 실행), 시나리오 이름 변경 확인, 접근성 식별자 gap
요청, 코드 PR 머지.

## 스킬

| 스킬 | 역할 | 트리거 예 |
|---|---|---|
| `qa-init` | 서비스 QA 저장소 생성 (플랫폼 선택, appium-mcp 설치, 훅 설치, 점검) | "qa-init", "BDD QA 저장소 만들어줘" |
| `qa-bootstrap` | TC 시트(CSV/XLSX) → Gherkin + `tc-mapping.csv` | "qa-bootstrap", "TC 시트 Gherkin 변환" |
| `qa-scenario` | 기획서 → `requirements.json` + Gherkin | "qa-scenario", "기획서로 시나리오" |
| `qa-build` | PR 승인·머지 → 화면 탐색 → 코드 → Gate | "qa-build", "시나리오 승인하고 머지" |
| `orchestrate` | 메인 세션의 전이 규칙 (`transition.py`) | — (진입 스킬이 읽는다) |
| `spec-analyze` `scenario-write` `screen-explore` `step-implement` `failure-triage` `locator-heal` | 서브에이전트가 시작할 때 주입되는 작업 규칙 | — (서브에이전트 preload 전용) |

에이전트 6개: `spec-analyst` · `scenario-author` · `screen-explorer` · `automation-engineer` ·
`triage-analyst` · `healer` (호출명 `bdd-qa-automation:<이름>`). 서브에이전트는 서로를 부를 수 없고
사용자와 대화하지 않는다 — 부르는 것은 메인 세션(Orchestrator)뿐이다.

## 서비스 저장소가 갖는 것

`qa-init` 이 만든다. 이 중 **`.qa/scripts/`** 는 CI 가 직접 돌리므로 플러그인이 아니라 저장소에 복사된다
(플러그인 캐시 경로에 CI 가 의존하지 않게). 정본과 어긋나는지는 `qa-init` 점검 모드가 sha256 으로 본다.

| 경로 | 쓰는 이 |
|---|---|
| `prd/` | 사람 |
| `docs/requirements/`, `docs/tc-mapping.csv` 의 `tcid`·`requirement` 열 | spec-analyst |
| `features/`, `coverage/`, `docs/tc-mapping.csv` 의 `feature`·`scenario` 열 | scenario-author |
| `exploration/<플랫폼>/` | screen-explorer |
| `src/steps/`, `src/pages/`, `src/fixtures/` | automation-engineer (healer 는 `src/pages/` 만) |
| `triage/` | triage-analyst |
| `heal/` | healer (복구 근거 `heal-report.md`) |
| `src/support/`, `config/`, `qa.config.json`, `.qa/`, `.claude/`, `.mcp.json` | 사람 |

쓰기 범위 훅(`qa_write_guard.py`)은 **사용자가 `qa-init` 에서 설치를 고른 저장소에만** 들어가고,
`qa.config.json` 이 없는 곳에서는 아무것도 하지 않는다. 훅이 없어도 Gate G5 가 PR 에서 같은 규칙으로
잡는다.

## Gate (`.qa/scripts/gate.py`)

| Gate | 판정 |
|---|---|
| G1 | `tsc --noEmit` + `eslint` |
| G2 | step 정의 매칭 — `cucumber-js --dry-run` 의 JSON 에서 undefined·ambiguous 를 센다 (종료 코드를 믿지 않는다) |
| G3 | 모든 `Then` 에 `expect` 가 있다 (주석·문자열 안의 `expect` 는 세지 않는다) |
| G4 | 바뀐 시나리오가 N 회 연속 통과 (기본 3, 그 플랫폼에서 도는 시나리오가 있을 때만) |
| G5 | 쓰기 범위 diff — healer 는 `expect` 줄을 바꾸지 못한다 |
| G6 | 요구사항 ↔ 시나리오 추적성, `@sdk` 는 `@android`/`@ios` 와 함께 |
| G7 | 비밀정보 검사 |

## 선행 요건

| 요건 | 비고 |
|---|---|
| Node `>=22.23.4 <23` · `>=24.22.1 <25` · `>=26.12.1` | appium-mcp 3.3.10 의 engines 와 같다. 서비스 저장소 `package.json` 도 같은 범위를 건다 |
| `python3` | 스크립트 전부. 표준 라이브러리만 쓴다 |
| `git`, `gh` (선택) | PR 머지에 `gh` 를 쓴다. remote 가 없으면 로컬 `--no-ff` 머지로 대체한다 |
| Android SDK + `ANDROID_HOME` | Android. **`claude` 를 띄운 셸에서 export 돼 있어야 한다** — appium-mcp 는 부모 셸 환경을 물려받는다 |
| Xcode + WebDriverAgent 서명 | iOS 실기기. 자동 검증하지 못한다 (사람 몫) |
| Chrome (또는 WDIO 가 받는 브라우저 드라이버) | Web |
| [appium-mcp](https://github.com/appium/appium-mcp) `3.3.10` | `qa-init` 이 `claude mcp add --scope project appium-mcp -- npx -y appium-mcp@3.3.10` 로 등록한다. 실패해도 초기화는 계속되고 수동 명령을 보여 준다. project scope 서버는 처음 쓸 때 승인 프롬프트가 뜬다 |
| 에이전트 Bash 권한 | 서브에이전트가 검증 명령(`python3 -B .qa/scripts/…`)을 실행하려면 `Bash(python3 -B .qa/scripts/*)` 허용이 필요하다. 프로젝트 `.claude/settings.json` 의 `permissions.allow` 에 넣는다 (자동으로 넣지 않는다) |
| Jira (선택) | `JIRA_BASE_URL` `JIRA_USER` `JIRA_TOKEN` 환경 변수 + `qa.config.json` 의 `dispatch.project`. Jira Cloud(basic auth + v3 API)만 지원 |

## 한계

- 웹은 appium-mcp 가 다루지 않는다. screen-explorer 는 `snapshot_web.ts` 가 저장한 DOM 스냅샷을 읽는다.
- Android 는 에뮬레이터에서 탐색·smoke 까지 검증했다. iOS 는 검증하지 못했다.
- 미확정·가정은 [`docs/ASSUMPTIONS.md`](./docs/ASSUMPTIONS.md), 설계와 `AGENTS.md` 가 어긋나 조정한 지점은
  [`docs/DECISIONS.md`](./docs/DECISIONS.md).
