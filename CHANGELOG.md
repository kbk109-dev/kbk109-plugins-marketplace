# Changelog

## 1.27.0

`matt-pocock-bots` 1.0.0 신설 — 8번째 플러그인. [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.1 의
인터뷰·스펙·티켓·구현·리뷰·회고 흐름을 Orca Bot 6개(`matt-lead` + 역할 봇 5)로 운영한다. 사용자 전용이라 봇이
부를 수 없는 스킬(`setup-matt-pocock-skills`·`to-spec`·`to-tickets`·`implement-spec`·`retro`)은 봇 전용 스킬로
옮겼다(원본 MIT 고지는 플러그인의 `LICENSE`).

- 플러그인 스킬은 `install-bots` 1개. 봇 정의는 `bots/` 에 있어 설치해도 세션 컨텍스트에 실리지 않는다.

## 1.26.0

`bdd-qa-automation` 1.0.0 신설 — 7번째 플러그인. TC 시트나 기획서에서 Gherkin 시나리오와 Cucumber ·
WebdriverIO · Appium(TypeScript) 코드를 서브에이전트가 쓰게 하고, **합격 판정·회귀 실행·실패 지문·Jira 등록은
LLM 없는 스크립트가 하게 한다.** 에이전트의 "통과했다" 는 증거가 아니라서 Gate(G1~G7)가 같은 입력에서 같은
결과를 내는 코드로 합격을 정하고, 에이전트마다 쓸 수 있는 경로를 정해 훅(일찍 막기)과 Gate G5(PR 에서 잡기)가
같은 규칙 파일로 검사한다.

- 스킬 11개: 진입 4개(`qa-bootstrap`·`qa-scenario`·`qa-build` + 저장소를 만드는 `qa-init`), 메인 세션 규칙 `orchestrate`,
  서브에이전트가 preload 하는 작업 스킬 6개. 에이전트 6개(`spec-analyst`·`scenario-author`·`screen-explorer`·
  `automation-engineer`·`triage-analyst`·`healer`).
- `qa-init` 이 서비스 저장소를 만든다 — 플랫폼(Android·iOS·Web, SDK 는 플래그) 선택, `.qa/scripts/`(Gate·Runner·
  지문·Jira Dispatcher) 복사, appium-mcp 3.3.10 을 project scope 로 등록(실패해도 초기화는 계속), 선택적으로 쓰기 범위
  훅 `qa_write_guard.py` 설치. 복사본이 정본과 갈라졌는지는 점검 모드가 sha256 으로 본다.
- 전이는 `orchestrate/scripts/transition.py` 가 `run-state.json` 으로 정한다 — 세션이 끊겨도 같은 저장소에서 이어진다.
- 검증: 실제 서브에이전트 호출로 skills preload·훅 거부·시나리오 Gate 통과를 확인했고, 웹(headless Chrome)과
  Android(에뮬레이터 + Appium 3.9.1 + appium-mcp 3.3.10)에서 탐색 → 코드 → G4 3회 연속 통과까지 돌렸다.
  iOS 와 CI 의 triage 잡은 검증하지 못했다 (`docs/ASSUMPTIONS.md`).
- `validate-marketplace.sh` 검사 4 가 `.qa/scripts/` 를 프로젝트 설치 고정 경로로 예외 처리한다 (`.claude/scripts|hooks` 와 같은 부류).
- 설계 문서와 어긋나 조정한 지점과 사실 확인 결과는 `plugins/bdd-qa-automation/docs/DECISIONS.md`.

## 1.25.0

`harness-devkit` 2.1.0 — `harness-dev` 의 소요 시간을 줄인다. 실제 실행 기록 1건(에픽 13 · 기능 132 ·
TC 2,140 · 활성 86시간)의 `PROGRESS.md` 시각을 집계하니 evaluator 32%, generator 30%, TC 작성·검토
20%, 에픽 종료 14% 였다. 안전장치(Generator/Evaluator 분리, 기본 `fail`, 증거 로그, 구현 전 TC 잠금,
한 번에 한 기능)는 그대로 두고, 판단이 필요 없는 일을 LLM 턴에서 스크립트로 옮겼다.

**TC 러너 `run_tc.py` 추가.** evaluator 는 TC 명령을 한 턴에 하나씩 돌리고 TC 마다 로그 파일을 손으로
썼다(105 TC 에픽의 회귀에서 로그 680개). 이제 러너가 확정 TC 의 `command` 를 실행해
`logs/<FID>/<n>.log` 와 `summary.json` 을 쓴다. TC 잠금이 맞을 때만 실행하고, TC 마다 timeout 을 걸어
프로세스 그룹째 정리하고, Bash 도구의 10분 상한 전에 멈춰 `--resume` 으로 이어 간다. evaluator 는
실행자에서 감사자가 된다 — 통과한 TC 가 부르는 테스트가 `expected` 를 정말 단언하는지 확인하고
`파일:줄` 을 보고서에 남긴다. 이에 맞춰 TC 규칙에 "`command` 는 `expected` 를 종료 코드로 답한다" 를
더했고, 끝을 `|| true` 로 가린 명령은 `validate_harness_doc.py tc` 가 위반으로 잡는다.

**제약 11 강화.** 새 `pass` 는 `logs/<FID>/summary.json` 이 "전부 돌려 전부 통과, 잠금 일치" 여야
한다(`validate_feature_list.py --prev`). 이전에 pass 가 된 기능과 `TC.md` 가 없는 1.x 레이아웃은
대상이 아니다. 회귀·자가 점검·에픽 회귀의 로그는 `logs/_regression/` · `logs/_self/` · `logs/_epic/`
에만 쓰여 증거 자리(`logs/<FID>/`)와 섞이지 않는다.

**회귀 범위.** 기능 평가의 회귀는 직접 의존 기능의 TC 와 PLAN `test` 1회다(`run_tc.py --regression`).
기능마다 이전 pass 기능의 TC 를 전부 다시 돌리던 것이 에픽 안에서 기능 수의 제곱으로 늘었다. 확정 TC
전체는 에픽 종료 회귀(`--all --out _epic`)에서 돈다 — 기능 사이의 파손이 그때 처음 드러날 수 있다.

**tc-critic 은 2라운드부터 바뀐 블록만 본다.** `MAX_ROUNDS = 2` 인데도 실측은 에픽당 3~11라운드였다.
새 critic 이 매번 전체를 처음부터 읽어 이미 통과한 블록에서 새 지적이 나왔고, 잠금 뒤 TC 한 건만
고쳐도 전체를 재검토했다. `validate_harness_doc.py tc-review-prep` 이 critic 호출 직전에 그 라운드가
볼 내용의 스냅샷을 남기고, 블록 해시로 직전 라운드 이후 바뀐 블록을 가려
`reviews/tc-critic-r{N}.scope.md` 를 쓴다. 모양·추적성이 깨진 TC 는 `harness_state.py` 가 `tc-critic`
대신 `tc-revise` 로 판정해, 코드가 잡을 수 있는 결함에 critic 라운드를 쓰지 않는다. critic 은 추적성
표를 손으로 만들지 않는다.

**잠금 뒤 수정의 재검토를 코드가 강제한다.** 이전에는 2라운드를 넘긴 뒤 TC 를 고치면 상태 머신이
재검토 없이 `tc-lock` 을 냈다. 이제 `harness_state.py` 는 리뷰 스냅샷이 있으면 mtime 대신 내용 해시로
"리뷰 뒤에 바뀌었는가" 를 판정해 라운드 수와 무관하게 `tc-critic` 을 내고, `tc-lock` 은 모양·추적성이
맞고 최신 리뷰가 PASS 이며 그 리뷰가 본 내용이 지금과 같을 때만 잠근다. 사용자가 에스컬레이션에서
남은 지적을 안고 잠그기로 한 경우는 `--user-approved` 다 (면제되는 것은 critic 의 VERDICT 뿐이다).
스냅샷이 없는 기존 작업은 이전 판정을 그대로 쓴다.

**`PROGRESS.md` 는 메인만 한 줄씩 쓴다.** generator 가 문단을 덧붙여 540 KB 까지 커진 파일을 매 시작에
읽고 있었다. generator 는 끝 40줄과 의존 기능의 `notes/<FID>.md` 만 읽고, 작업 기록은 자기
`notes/<FID>.md` 에 쓴다. 메인은 `harness_state.py log` 로 시각이 찍힌 한 줄을 남긴다.

그 밖의 수정:
- `parse_tcs` 가 TC 가 아닌 제목에서 블록을 닫는다. 이전에는 `## 제외한 관점` 아래의 `- command:` 줄이
  마지막 TC 의 명령을 덮어썼다.
- `tc-writer` · `feature-planner` 의 `tools` 에 `Bash` 추가. 본문이 검증 스크립트 실행을 요구하는데
  실행할 수 없었다.
- 에픽 종료의 `/simplify` 는 항상 회귀 평가 **앞**에서 한 번 돈다. commit-agent 규칙이 있는 프로젝트에서
  회귀 뒤로 밀려 검증되지 않은 수정이 커밋될 수 있었다.
- 4,000바이트를 넘는 TC 블록은 `warnings` 로 알린다 (위반 아님).

generator 의 구현 시간과 테스트 실행 시간 자체는 이 변경으로 줄지 않는다. 기능 병렬 구현은 넣지 않았다.
`harness-devkit` 2.1.0, 마켓플레이스 1.25.0.

## 1.24.0

`harness-devkit` 2.0.0 — `harness-dev` 를 PRD 에서 QA 까지 전 과정을 관리하는 하네스로 다시 쓴다.
1.x 는 PRD·세부 계획 단계가 없었고, Generator 와 Evaluator 가 같은 컨텍스트에서 역할만 바꿔 자기평가
편향이 그대로였으며, 스프린트 계약이 대화 안에만 있어 세션이 끊기면 사라졌다. pass 기록 주체와
status 전이도 문서에만 있고 코드가 강제하지 않았다.

2.0 은 제품(PRD 1개) → 에픽(N개) → 기능 단위로 돌고, 단계마다 새 서브에이전트가 일한다. 진입 스킬
`harness-dev` 는 사용자 대화와 호출 순서 지휘와 상태 파일 갱신만 하는 얇은 오케스트레이터다. 에이전트
9개를 플러그인 루트 `agents/` 에 추가했다: `prd-writer`·`prd-critic`, `planner`·`plan-critic`,
`feature-planner`, `tc-writer`·`tc-critic`, `generator`, `evaluator`. critic 은 PRD·PLAN 을
회의적으로, TC 를 보수적으로 검토하고 writer→critic→revise 는 최대 2라운드다. 인터뷰는
`/mattpocock-skills:grill-with-docs`(없으면 같은 방식을 직접 수행)로 하고 결과를 `BRIEF.md` 에 남긴다.

QA 는 TC 기반이다. 에픽마다 개발 전에 구현 코드를 보지 않고 `TC.md` 를 쓰고, `tc-critic` 이 누락과
타당성을 검토해 확정하면 `.tc_lock.json` 으로 잠근다. evaluator 는 확정 TC 를 PLAN 의 Run & Verify
(기동·test·E2E 명령, 승인 전 필수)로 실앱에서 실행하고, 그 로그만 증거로 인정한다.

"지금 어느 단계인가" 는 모델이 아니라 `harness_state.py status` 가 파일 상태에서 판정한다 — 새 세션은
앞선 대화를 모르므로 재진입할 때마다 같은 답이 나와야 한다. `validate_harness_doc.py` 는 PRD·PLAN 의
필수 섹션, PLAN 의 Run & Verify, TC 의 추적성(모든 acceptance criterion 을 덮는지)과 잠금을 검사한다.

기계적 제약을 8개에서 11개로 늘렸다 (`_feature_list_rules.py`, 훅과 `validate_feature_list.py` 가 공유):
9 pass 는 evaluator 만 기록(v2 파일), 10 status 전이는 `fail→pass`·`fail→blocked`·`blocked→fail` 뿐
(디스크의 이전 파일과 비교, `--prev`), 11 pass 는 `logs/<FID>/*.log` 와 `eval/<FID>.md` 의
`VERDICT: PASS` 가 있어야 성립. 9·11 은 `schema_version: 2` 파일에만 적용해 1.x 파일을 깨지 않는다.
훅은 페이로드의 `agent_type` 으로 호출 주체를 구분하며 기존의 1회 탈출구와 fail-open 을 유지한다.

자동 커밋은 없다. 에픽 종료 때 `/simplify` 로 변경분을 정리한 뒤 evaluator 가 회귀 모드로 확정 TC 를
다시 돌리고, 요약으로 사용자 승인을 받은 다음에 커밋한다 (`commit-agent` 규칙이 있는 프로젝트는 그쪽이
`/simplify` 와 커밋을 맡는다). push 는 하지 않는다. 1.x 레이아웃(`<slug>/feature_list.json`)은
`legacy` stage 로 계속 재개된다. `dev-monitor` 는 변경 없다.

`plugins/harness-devkit/CONTEXT.md`(용어집)와 `docs/adr/0001-per-stage-subagents-thin-orchestrator.md`
를 추가했다. `harness-devkit` 2.0.0, 마켓플레이스 1.24.0.

## 1.23.0

`commit-agent` 규칙에 커밋 승인 전 `/simplify` 호출 단계를 추가한다. `--commit-rule on` 프로젝트에서
메인 에이전트는 사용자에게 커밋 승인을 묻기 전에 Claude Code 내장 `/simplify` 스킬로 변경분의
재사용·단순화·효율 정리를 한 번 거친 뒤, 그 결과를 포함한 요약으로 승인을 받는다. 순서가 승인
**앞**인 이유는 `/simplify` 가 파일을 고치기 때문이다 — 승인 뒤에 돌리면 사용자가 승인한 diff 와
실제 커밋되는 diff 가 달라져 승인 게이트가 무의미해진다.

`/code-review` 대신 `/simplify` 를 골랐다: `/simplify` 는 수정 적용이 기본이고 플래그가 없어
호출마다 동작이 같다. `/code-review` 는 보고가 기본(`--fix` 필요)이고 레벨 생략 시 직전 세션
값을 재사용해 호출마다 비용·깊이가 달라지며, 현재 세션 모델(Opus 5)에서는 `medium`/`high` 가
서브에이전트 없는 correctness 전용 단일 패스로 라우팅돼 cleanup 을 하지 않는다. `/code-review`
전용인 `Conventions`(CLAUDE.md 규칙 위반) 앵글은 이번 절차에 넣지 않는다 — 필요하면 사용자가
직접 호출한다.

`commit-agent` 서브에이전트 자신은 이 단계를 수행하지 않는다 — 도구가 `Bash`/`Read`/`Grep`/`Glob`
뿐이라 코드를 고칠 수 없고, 커밋을 실행하는 에이전트가 커밋 직전에 코드를 고치는 것도 적절하지
않다. 지시 대상은 메인 에이전트이며, `commit-agent` 정의(`agents/commit-agent.md`)와
`commit_agent_gate.py` 훅은 그대로 둔다 — 훅은 커밋 시도(승인 이후) 시점에 발화하므로 승인 전
단계를 강제할 수 없다.

규칙 사본 3곳(`templates/commit-agent.md`, `.claude/rules/commit-agent.md`,
`.cursor/rules/commit-agent.mdc`)에 동일 문단을 추가했다. `project-conventions` 를 3.5.0 으로
올린다.

## 1.22.0

커밋을 전담 서브에이전트에게 위임하는 구조를 도입한다. `project-conventions` 에 플러그인 루트
`agents/commit-agent.md`(모델 haiku)를 신설했다 — 변경을 논리 그룹(생성물–원본 짝, 변경 종류,
디렉토리 경계)으로 나눠 그룹마다 커밋한다. 프로젝트가 `init-agent-rules --commit-rule on` 으로
옵트인하면 `.claude/hooks/commit_agent_gate.py`(PreToolUse) 가 메인 에이전트의 직접
`git commit` 실행을 막고 위임을 지시한다 — `notion_mcp_gate.py` 와 같은 계약(프로젝트가 명시적
옵트인한 정책이므로 탈출구 없음, 전 구간 fail-open)을 따른다. `agent_type` 접미사(`commit-agent`)
로 서브에이전트 자신의 호출은 통과시키고, `release: {버전명}` 형태의 릴리스 커밋(heredoc·한 줄
형태 모두)은 원자적 단일 커밋이라 예외로 통과시킨다.

`init-agent-rules`/`check-agent-rules` 의 설치기·검사기를 규칙별 스크립트·훅 자산 목록으로
일반화했다 — 기존에는 `notion-api-only` 하나만 전제한 모듈 상수(`SCRIPT_INSTALLS`,
`HOOK_MARKER`, `HOOK_ENTRY`)였던 것을 각 규칙 정의 안의 `scripts`/`hook` 필드로 옮겨, 새 규칙을
추가할 때 설치·검사 로직을 다시 쓰지 않게 했다. `check-agent-rules` 의 검사 항목은 9개에서
11개로 늘었다(10·11 이 `commit-agent` 전용).

**release-workflow 에서 커밋 지시를 전부 제거한다.** `release-impl`(Step 7 초기 커밋, Step C
verdict 표, 작업 완료 후 처리, `generator_guide.md` 세션 종료 절차, `generator.md` 절대 규칙
7번)에 있던 `git commit feat(release/v{version}): ...` 지시 4곳을 `project-conventions:commit-agent`
위임으로 교체했다. task 단위 pre-commit 검증 훅(`release-impl/scripts/install_hooks.sh`)은
누가 커밋하든 동일하게 작동하므로 그대로 둔다.

**`main-branch-merge` 스킬을 `release-workflow` 에서 `project-conventions` 로 옮긴다.** 이
스킬은 dev→main 릴리스 전반(버전 업데이트, Notion 문서 동기화, README·릴리스 노트 생성, 머지,
태그, 릴리스 커밋)을 다루는데, 커밋 위임 구조가 `project-conventions` 에 생기면서 릴리스
커밋(Step 8)의 예외 처리도 그 플러그인이 함께 관장하는 편이 응집도가 높다. 아웃바운드 의존이
없어(내부 `${CLAUDE_PLUGIN_ROOT}` 참조 3곳은 `skills/main-branch-merge/` 경로가 그대로라 이동 후에도
해석된다) 이동 자체는 저위험이었다. 인바운드 참조(`fix-plan-impl`, `release-impl` 의 다음 단계
안내, `git-branch-workflow` 규칙 본문·`.mdc` 사본, 양쪽 README, 두 `plugin.json`/`marketplace.json`
의 `description`)를 `project-conventions:main-branch-merge` 로 갱신했다.

`.claude/skills/new-plugin/SKILL.md` 와 `AGENTS.md` 를 이번 구조에 맞게 개정했다. 플러그인 루트
`agents/` 는 원래 "스킬 내부 서브에이전트 전용, 최상위에 두지 않는다" 로 못박혀 있었는데,
`commit-agent` 처럼 `subagent_type` 으로 실제 등록되는 서브에이전트(프론트매터 있음)는 Claude
Code 가 플러그인 루트 `agents/` 만 자동 탐색하므로 정확히 거기 둬야 한다 — 문서를 그 구분(진짜
서브에이전트 vs 스킬이 시스템 프롬프트로 주입하는 프론트매터 없는 문서)이 드러나게 고쳤다.
"조건 없는 `hooks/`" 항목의 예외 절에도 `commit_agent_gate.py` 를 `notion_mcp_gate.py` 와
나란히 추가했다 — 둘 다 플러그인 번들이 아니라 프로젝트 옵트인이라 전역 발화 훅의 "재시도하면
반드시 통과" 요구사항이 적용되지 않는다.

영향받은 플러그인 2개 모두 minor 버전을 올린다: `project-conventions` 3.4.0(신규
`commit-agent` 서브에이전트·`commit-agent` 규칙·`main-branch-merge` 스킬 편입),
`release-workflow` 2.2.0(커밋 지시 제거·`main-branch-merge` 스킬 방출).

## 1.20.0

스킬 18개 전체의 `description` 을 재작성해 세션당 상시 컨텍스트 고정비를 줄인다.
`description`+`when_to_use` 는 스킬이 호출되지 않아도 모든 세션에 항상 로드되는데,
개편 전 합계가 14,197자(한글 3,015자) ≈ 7,318토큰이었다. 대부분은 의미상 중복인
한글 굴절 변형이었다 — `admob-impl` 하나에 `'구현해줘'`/`'적용해줘'`/`'넣어줘'`/`'만들어줘'`
가 따로 들어 있는 식. 서술부를 영어로 통일하고 트리거를 고신호 앵커(아티팩트 파일명·
API 심볼·에러 문자열)로 좁혀 **합계 6,845자(한글 375자) ≈ 2,180토큰으로 줄였다 (-70%)**.

부수적으로 `expo-app-kit:admob-impl` ↔ `admob-impl-harness` 의 트리거 집합이 13개
글자 그대로 겹쳐 있던 라우팅 충돌을 해소했다 — `admob-impl` 을 기본으로 하고
`admob-impl-harness` 는 하네스를 명시했을 때만 뜨도록 양쪽에 안티트리거를 넣었다.
같은 이유로 `release-plan`/`release-impl` ↔ `fix-plan-impl`,
`init-agent-rules` ↔ `refresh-agent-rules` 에도 안티트리거를 명시했다.

`scripts/validate-marketplace.sh` 에 검사 3개를 추가해 이 예산을 기계적으로 강제한다:
description 길이·한글 길이·평균(검사 6), SKILL.md 500줄 상한(검사 7),
README `트리거 예` 표 문구가 description 에 실재하는지(검사 8 — 언더트리거 회귀 감시).
검사 2 도 `marketplace.json` ↔ `plugin.json` 의 `version` 동등까지 비교하도록 넓혔다 —
기존에는 `name` 만 비교해 두 곳이 어긋나도 통과했다. 작성 규격은 `AGENTS.md`
"`description` 작성 규격" 절에 근거와 함께 정리했다.

영향받은 플러그인 6개 전부 minor 버전을 올린다: `expo-app-kit` 1.1.0,
`firebase-observability` 1.1.0, `release-workflow` 2.1.0, `harness-devkit` 1.3.0,
`product-planning` 2.1.0, `project-conventions` 3.3.0.

## 1.19.0

`project-conventions:init-agent-rules` Step 1.5(Notion 연동 여부 질문)의 감지 범위를
넓힌다. 기존 세 신호("Notion 을 **쓰는가**"의 근거 — `.env` `NOTION_TOKEN`, `AGENTS.md`
언급, `@notionhq/client`)에 두 신호를 추가한다: `.claude/rules/notion-api-only.md` 가 이미
설치돼 있는지, 그리고 그와 무관한 커스텀 Notion 규칙 파일이 이미 있는지("이미 **어떤
방식으로** 관리 중인가"). 후자를 발견하면 다른 근거처럼 조용히 나열하지 않고 — 일반
템플릿을 그대로 설치하면 두 워크플로가 충돌할 수 있으므로 — 별도로 명시해 되묻는다.

실사용 프로젝트가 이 스킬의 `notion-api-only` 템플릿과는 다른, 되돌리기 난이도별 쓰기
정책으로 진화한 자체 Notion 거버넌스를 이미 갖추고 있었는데, Step 1.5 가 그 존재를 감지하지
못해 재실행 시 일반 템플릿과 충돌할 뻔한 사례에서 나온 개선이다. 이번에도 자동으로
막거나 "아니오"로 단정하지 않는다 — 두 체계를 의도적으로 병행하려는 경우가 있을 수 있으므로
최종 판단은 그대로 사용자에게 남긴다.

## 1.18.0

`project-conventions:init-agent-rules` 에 컨텍스트 자동 압축 임계값 설정을 추가한다.
설치 시점에 물어보고("예"면 %를 받는다), 답하면 `--auto-compact-window {0~1 값}` 을
설치 스크립트에 넘겨 대상 프로젝트의 `.claude/settings.local.json` 에
`autoCompactEnabled`/`autoCompactWindow` 를 기록한다. 기본은 미설정 — 아무 것도 물어보지
않으면 지금까지와 동일하게 이 파일을 건드리지 않는다.

**왜 `.claude/settings.json`(공유) 이 아니라 `.claude/settings.local.json`(개인) 인가.**
자동 압축 임계값은 모델·컨텍스트 크기·작업 습관에 딸린 개인 환경 값이지 프로젝트 규약이
아니다. 커밋되는 파일에 쓰면 이 저장소를 클론한 모든 팀원의 개인 `~/.claude/settings.json`
설정을 덮어쓴다 — AGENTS.md 가 `.mcp.json` 재정의를 기각한 것과 같은 논리다.
`settings.local.json` 은 gitignore 대상이므로 이 충돌이 구조적으로 발생하지 않는다.
설치 스크립트는 그 파일이 실제로 `.gitignore` 대상인지 확인해, 아니면 경고만 출력한다
(`.gitignore` 자체는 고치지 않는다).

**"커밋 후 자동 압축"은 별도로 검토해 기각했다.** Claude Code 훅에는 압축을 발동시키는
출력 필드가 없고, `PreCompact` 훅은 이미 시작된 압축을 **차단**만 할 수 있으며, 모델은
`/compact` 같은 내장 슬래시 명령을 호출할 도구를 갖고 있지 않다. 자동 압축이 반응하는
유일한 신호는 이번에 추가한 **토큰 임계값**뿐이다 — "작업 완료 후"라는 트리거는
하네스가 지원하지 않는다.

`check-agent-rules` 는 이 파일을 검사하지 않는다 — 팀원마다 값이 다르거나 아예 없는 것이
정상이라, 커밋되는 정책 산출물(검사 7·8·9)과는 성격이 다르다.

## 1.17.0

Notion 을 **플러그인이 전제하는 의존성에서 프로젝트가 선택하는 연동으로** 내린다.
`release-workflow`·`product-planning` 은 이제 Notion MCP 도구 이름을 하나도 모른다 — Notion 이
필요한 지점마다 "이 프로젝트에 연동 규칙이 있으면 위임하고, 없으면 대체 경로로 빠진다"만 안다.
강제는 `project-conventions:init-agent-rules` 하나로 모은다: 프로젝트 세팅 시 Notion 사용 여부를
묻고, 쓴다고 답하면 그 자리에서 Notion MCP 호출을 막는 훅과 토큰 기반 REST 클라이언트를 설치한다.

MCP 서버 접두사가 환경마다 달라(`mcp__claude_ai_Notion__`, `mcp__plugin_Notion_notion__`, …)
같은 스킬이 사람마다 다른 도구를 부르고 다른 응답 스키마를 받던 문제, 그리고 `release-impl` 이
하드코딩했던 접두사가 이미 이 환경과 맞지 않아 도구 가용성 게이트가 항상 실패하던 버그를
같은 전환으로 없앤다.

### 되돌리는 이전 판단 2건

| 이전 판단 | 뒤집는 근거 |
|---|---|
| **v1.4.0** — 프로젝트 `.claude/settings.json` 에 훅 설치를 "설계상 거부한 것"으로 명시. 이유: *"settings.json 병합 로직과 그 병합을 검사할 항목이 새로 필요하다"* | 그 비용을 이번에 지불한다 — `install_agent_rules.py` 에 멱등 병합 로직을, `check-agent-rules` 에 검사 3개를 추가했다. 당시 대안(플러그인 번들 훅)은 켜진 모든 프로젝트에서 발화해 정책형 영구 차단과 양립하지 못한다. 프로젝트 로컬 설치는 사용자가 그 프로젝트에서 명시적으로 옵트인한 것이라 성격이 다르다 |
| **v1.16.0 / `project-conventions` 2.0.0** — 이 플러그인을 "AGENTS.md 단일 소스화 + git 브랜치 규칙"으로 좁히고 `hooks/` 를 통째로 삭제해 **훅 없는 플러그인**으로 만듦. 조건부 설치 기계(`required` 플래그·`select_rules()`)도 함께 삭제 | 이번 훅은 그때 지운 것과 성격이 다르다 — 제거된 codegraph 훅은 권고형이고 모든 `Bash` 호출마다 상시 비용을 냈다. 이번 훅은 정책형이고 `mcp__*notion*` 에만 발화하며, **프로젝트에** 설치되므로 다른 프로젝트에 비용이 0 이다. "훅을 들고 다니지 않는다"는 그대로 지키면서 "훅을 설치할 수 있는 플러그인"이 됐다. 조건부 설치 기계 복원은 그 릴리스가 *"선택적 규칙이 다시 필요해지면 그때 넣는다"* 고 열어 둔 그 자리다 |

### ⚠️ 업데이트하면 달라지는 것

**`release-plan`·`release-impl`·`fix-plan-impl`·`main-branch-merge`·`create-prd` 가 더 이상
Notion MCP 도구 이름을 지시하지 않는다.** 각 스킬은 Notion 이 필요한 지점마다 "이 프로젝트에
`.claude/rules/notion-api-only.md` 가 있으면 그 규칙(`.claude/scripts/notion_api.py`)을 따르고,
없으면 대체 경로로 빠진다"로 위임한다. Notion MCP 가 이미 연결된 환경에서 지금까지 이 플러그인들이
동작해 왔다면, 업데이트 후에는 프로젝트에 `notion-api-only` 규칙을 설치해야(또는 대체 경로가
받아들여져야) 같은 동작을 계속 얻는다.

**`create-prd` 의 `compatibility: 'mcp: notion'` frontmatter 가 사라진다.** MCP 의존을
선언하는 정확히 그 문구였다. Notion 연동 없이도 로컬 파일 입력만으로 PRD 작성을 완료할 수 있다.

**`main-branch-merge` Step 5(코드 vs Notion 비교)의 "Notion 문서 수정" 능력이 사실상 축소된다.**
REST API 는 페이지 속성 갱신은 지원하지만 본문 문장 교체에 대응하는 호출이 없다 — 수정 실패는
이 스킬의 기존 정책("실패 시 리포트만, 블로킹하지 않음")으로 흡수된다.

**`project-conventions:init-agent-rules` 가 프로젝트에 새 파일 카테고리를 설치한다.**
`--notion-rule on` 을 선택하면 `.claude/scripts/notion_api.py`(REST 클라이언트) ·
`.claude/hooks/notion_mcp_gate.py`(차단 훅) · `.claude/settings.json` 의 `PreToolUse` 등록
(기존 키는 보존하며 병합)이 추가된다. 기본값은 `off` — 아무 것도 물어보지 않으면 지금까지와
동일하게 `git-branch-workflow` 규칙만 설치된다.

**`notion_mcp_gate.py` 는 탈출구가 없다.** 토큰을 구할 수 있는 프로젝트에서 Notion MCP 도구를
부르면 재시도해도 계속 막힌다 — 프로젝트 로컬 설치라 "전역 훅은 재시도하면 통과해야 한다"는
저장소 규칙(AGENTS.md)의 적용 대상이 아니기 때문이다. `NOTION_MCP_GATE=off` 로 그 프로젝트에서만
끌 수 있다.

### 함께 고친 기존 버그 2건

REST API 로 옮기며 드러났다 — MCP 가 관대하게 넘겨줬을 뿐, REST 였다면 이미 `400 validation_error`
로 터졌을 불일치였다.

- **상태 속성 이름·옵션 불일치**: `release-plan` 이 만드는 DB 는 컬럼 `완료`(옵션
  계획/진행/완료/**보류**)인데 `release-impl` 은 `상태`(옵션 …/**차단**)를 썼다. `완료`/`보류` 로
  통일했다.
- **버전 필터 타입·값 불일치**: 스키마는 `버전` 을 `select` 로 정의하는데 `release-impl` 은
  `rich_text` 필터에 `v{version}`(`v` 접두) 값을 썼다. `select` 필터에 `{version}`(접두 없는
  `X.Y.Z`) 값으로 통일했다.

### 추가 — `project-conventions` 2.0.0 → 3.0.0

- `notion-api-only` 규칙 + `notion_api.py`(REST 클라이언트, 서브커맨드 15개) +
  `notion_mcp_gate.py`(차단 훅) 템플릿
- `install_agent_rules.py` — `RULES` 에 `required`/`cli_flag` 필드, `select_rules()`,
  `--notion-rule {on,off}`, `install_scripts()`, `merge_hook_settings()`
- `check_agent_rules.py` — 검사 7·8·9 (설치본이 플러그인 자신의 템플릿과 sha256 일치하는지,
  `.claude/settings.json` 에 훅이 정확히 1개 등록됐는지). `notion-api-only` 가 설치돼 있을
  때만 수행 — 없는 것 자체는 실패가 아니다
- `init-agent-rules/SKILL.md` Step 1.5 — Notion 사용 여부를 묻는 게이트
- `init-agent-rules/references/notion_onboarding.md` — integration 생성부터 `.env` 배치까지

### 변경 — `release-workflow` 1.1.0 → 2.0.0

release-plan/release-impl/fix-plan-impl/main-branch-merge 4개 스킬에서 Notion MCP 도구 참조를
전부 제거하고 위임 패턴으로 교체. `release-impl` 의 도구 가용성 게이트가 하드코딩했던
`mcp__plugin_Notion_notion__` 접두사(이미 이 환경과 불일치했다)도 이 지점에서 자연히 사라진다.
`references/notion_integration.md` 를 MCP 호출 규약에서 "이 스킬이 Notion 에 기대하는 것"(요구
스키마·조회 조건)으로 재작성. `references/notion_schema.md` 에 REST `properties` 스키마
(`notion_db_schema.json`) 추가.

### 변경 — `product-planning` 1.0.0 → 2.0.0

`create-prd` 의 원본 문서 조회(Step 0)·PRD 발행(Step 11)을 위임 패턴으로 교체. Notion 부모 페이지
입력이 이제 "Notion 연동이 있는 프로젝트에서만 필수"로 낮아졌다 — 없으면 로컬
`docs/plan/PRD-{slug}.md` 완성만으로 끝난다. 이 플러그인에 없던 `README.md` 를 추가했다
(기존 결함 — 루트 README 가 "플러그인별 README" 를 가리키는데 실체가 없었다).

## 1.16.0

`project-conventions` 에서 **codegraph 강제를 전부 걷어낸다.** 훅 2개와 규칙 하나가 사라지고,
이 플러그인은 AGENTS.md 단일 소스화 + git 브랜치 워크플로 규칙만 다룬다.

### ⚠️ 업데이트하면 달라지는 것

**PreToolUse 훅 2개가 사라진다.** `Grep`·`Glob`·`Bash` 호출이 더 이상 차단되지 않고,
`Agent`·`Task` 디스패치 프롬프트에 규칙 문단이 덧붙지 않는다. `hooks/` 디렉터리 자체가 없어져
이 플러그인은 **훅 없는 플러그인**이 된다 — 켜져 있어도 도구 호출당 파이썬 기동 비용이 붙지 않는다.

**`codegraph-search` 규칙이 더 이상 설치되지 않는다.** `--codegraph-rule` 옵션도 사라졌다
(주면 `unrecognized arguments` 로 죽는다).

**이미 설치된 사본은 자동으로 지워지지 않는다.** 되돌리려면 손으로 지운다 — 규칙 제거는
설치 스크립트가 하지 않는 일이고, 이 릴리스도 예외를 두지 않는다.

```
.claude/rules/codegraph-search.md
.cursor/rules/codegraph-search.mdc
```

그리고 `AGENTS.md` 의 `<!-- >>> agent-rules: codegraph-search >>> -->` ~
`<!-- <<< agent-rules: codegraph-search <<< -->` 마커 블록. 남겨 두어도 검사는 통과한다 —
규칙 목록에서 빠졌으므로 `check-agent-rules` 가 그 파일을 아예 보지 않는다.

### 변경 — `project-conventions` 1.9.0 → 2.0.0

- **삭제** — `hooks/codegraph_search_gate.py` · `hooks/codegraph_subagent_guard.py` ·
  `hooks/_codegraph_index.py` · `hooks/hooks.json` ·
  `init-agent-rules/templates/codegraph-search.md`
- **조건부 설치 기계도 함께 제거** — `codegraph-search` 가 유일한 선택적 규칙이었다.
  `RULES` 의 `required` 플래그, `select_rules()`, `--codegraph-rule` CLI 옵션,
  checker 의 "선택 규칙은 없어도 통과" 분기가 전부 발화할 수 없는 코드가 되므로 같이 지웠다.
  선택적 규칙이 다시 필요해지면 그때 넣는다.
- `refresh-agent-rules` 의 `scan_project_facts.py` 가 내던 `codegraph_index` 사실도 뺐다 —
  그 값을 소비할 규칙이 없어졌다.
- 문서에서 훅 설명 제거: 플러그인 README 의 "codegraph 를 강제하는 훅 2개" 절,
  `docs/guide/project-conventions.md` 7절(이후 절 번호 재조정), 루트 README·AGENTS.md 의 언급.

### 남긴 것

과거 릴리스 노트(`docs/release/v1.3.0`~`v1.12.0`)와 이 CHANGELOG 의 지난 항목은 그대로 둔다.
그때 실제로 있었던 일의 기록이고, 지금 없다는 사실은 이 항목이 말한다.

## 1.15.0

`harness-dev` 의 **"8가지 기계적 제약"이 실제로는 전부 산문이었다.** 그중 다섯을 실행 시점에
검사하는 코드로 옮기고, 코드가 볼 수 없는 셋은 컨텍스트 압축을 견디는 자리로 옮긴다.

### ⚠️ 업데이트하면 달라지는 것

**이 플러그인에 훅이 생긴다.** `PreToolUse` 로 `Write|Edit` 를 받아 `docs/harness/*/feature_list.json`
쓰기만 판정한다. 켜진 모든 프로젝트에서 발화하지만 **첫 분기가 `file_path` 문자열 검사뿐**이라
무관한 호출은 파일을 열기도 전에 빠진다. 대신 호출당 파이썬 기동 비용(수십 ms)이 상시로 붙는다 —
`project-conventions` 가 Bash 매처에 대해 감수한 것과 같은 종류의 비용이다.

**`feature_list.json` 에 `attempts` 필드가 생긴다.** 제약 7(재시도 상한 2회)의 카운터가 지금까지
세션 컨텍스트에만 있어서 세션이 끊기면 사라졌다. 필드가 없으면 0으로 보므로 기존 실행은 그대로
동작한다.

**Phase 1 승인 직후 대상 프로젝트의 `AGENTS.md` 에 규율 블록이 설치된다** (없으면 `CLAUDE.md`,
둘 다 없으면 `AGENTS.md` 신규 생성). 되돌리려면 `harness_agents_block.py --remove`.

### 추가 — `harness-devkit` 1.1.0 → 1.2.0

- **`validate_feature_list.py`** — 제약 2(criteria 불변) · 6(JSON 유지) · 7(재시도 상한) ·
  8(status enum)을 결정적으로 검사한다. `--stubs` 를 주면 제약 4(TODO·placeholder·미구현)도
  파일:줄 단위로 짚는다. 종료코드 0/1/3.

  제약 2 는 `docs/harness/{slug}/.criteria_lock.json` 에 acceptance_criteria 지문을 남겨 비교한다.
  잠금은 **Phase 1 사용자 승인 직후에만** 쓴다 — 승인 전에 잠그면 사용자의 계획 수정이 그대로
  위반으로 잡힌다. 순서만 바꾼 것은 위반이 아니고(내용이 같다), 문구를 고치거나 항목을 지우면
  잡힌다.

- **`feature_list.json` 규율 훅** — 쓰기를 가로채 결과 내용을 미리 판정하고 위반이면 `deny` 한다.
  훅과 스크립트가 `hooks/_feature_list_rules.py` 하나를 공유한다. 규칙을 복제하면 훅의 판정과
  사람이 돌리는 검사가 갈라지는데, 그게 이 플러그인이 막으려는 실패와 같은 종류다.

  **이 훅은 제약을 불가능하게 만들지 못한다.** 플러그인 훅이 전역 발화해도 안전하려면 차단이
  복구 가능해야 하므로, 같은 `(에이전트, 위반)` 은 한 번만 차단하고 재호출은 통과시킨다. 훅이
  만드는 것은 **조용한 지름길을 의도적인 선택으로 바꾸는 것**이다. 불가능하게 만드는 쪽은
  스프린트마다 도는 검증 스크립트이고, 사람이 그 결과를 본다.

  키를 파일 내용이 아니라 **위반의 종류**로 잡는다. 내용 해시로 잡으면 무관한 한 글자만 바꿔도
  새 키가 되어 매번 차단되고, 그게 곧 루프다.

- **`harness_agents_block.py`** — 작업 규율을 대상 프로젝트 `AGENTS.md` 에 마커 블록으로 설치한다.
  `project-conventions` 와 이름공간이 달라(`harness-dev` vs `agent-rules: {name}`) 한 파일에
  공존해도 서로를 건드리지 않는다.

  **여기에는 진행 상태를 쓰지 않는다.** slug 도 "진행 중" 도 없다 — 그건 `docs/harness/*/` 를
  보면 아는 사실이고, 두 번째 사본을 만들면 중단된 작업에서 AGENTS.md 가 **틀린 지시**를 하게
  된다. 진행 상태는 `progress.md` 와 `feature_list.json` 의 몫이고 이 블록은 실행과 무관한 항구적
  규약만 담는다. 그래서 slug 인자가 없고, 재설치가 멱등이며, 작업이 끝나도 제거하지 않는다.
  담당하는 것은 코드가 검사할 수 없는 제약 1·3·5 뿐이다.

- **Phase 0.5 — 상태 복원 게이트.** `docs/harness/` 에 폴더가 있으면 새로 시작하는 게 아니다.
  `progress.md` → `feature_list.json` 을 읽기 전에는 구현하지 않는다. `dev-monitor` 가 이미
  쓰던 형태인데 `harness-dev` 에는 빠져 있었다 — 상태를 외부화해 놓고 읽기를 강제하지 않으면
  외부화가 무의미하다.

### 변경

- SKILL.md 의 8가지 제약에 **검사 주체**를 `[훅+스크립트]` `[스크립트 --stubs]` `[판단]` 으로
  표기했다. 무엇이 실제로 지켜지고 무엇이 선의에 기대는지가 목록만 봐서는 구분되지 않았다.
- Generator 는 스프린트 종료 시, Evaluator 는 채점 **전에** 검증을 돌린다. Evaluator 쪽이 앞인
  이유는 제약 2·4·6·7·8 이 점수 매길 대상이 아니라 통과/실패이기 때문이다.
- `docs/guide/harness-devkit.md` 의 "훅·스크립트는 없다" 와 "강제 수단은 문서뿐이다" 가 거짓이
  됐다. 검사 주체 표로 바꾸고, **절반은 여전히 판단**이라는 점을 남겼다.

## 1.14.0

`main-branch-merge` 를 버전명 없이 불러도 **더 이상 중단하지 않는다.** 저장소 문맥에서 다음
버전 후보 3개를 계산해 추천과 함께 제시하고, 사용자가 고른 뒤에 릴리스를 진행한다.

### ⚠️ 업데이트하면 달라지는 것

**버전 인자 없는 호출의 결말이 바뀐다.** 지금까지는 `"릴리스 버전명을 알려주세요"` 를 출력하고
끝났다. 이제는 최신 태그와 프로젝트 매니페스트를 읽어 patch·minor·major 후보를 계산하고,
`main..dev` 커밋으로 어느 단계인지 판단해 번호 선택지를 띄운다. **승인 없이는 한 발도 나가지
않는다** — 버전은 태그·커밋 메시지·`docs/release/` 파일명에 모두 박히고 push 뒤에는 되돌리기
어렵기 때문이다.

버전을 인자로 준 호출의 동작은 그대로다. 제안 단계 전체를 건너뛴다.

### 추가 — `release-workflow` 1.0.0 → 1.1.0

- **`compute_next_versions.py`** (신규). 버전 목록을 받아 기준선과 후보 3개를 내는 결정적
  스크립트다. `main-branch-merge` 에 `scripts/` 가 생긴 것은 처음이다.

  `fix-plan-impl` 의 `compute_next_patch.py` 를 재사용하지 않은 이유는 그쪽이 **patch 만**
  계산하기 때문이다 (major/minor 를 절대 건드리지 않는 것이 그 스킬의 존재 이유다). 파싱 규칙
  — 선행 `v` 제거, pre-release 무시, build metadata strip — 은 두 스크립트가 같도록 맞췄다.

  **기준선은 태그와 매니페스트를 통틀어 최대값**이다. 이미 공개된 버전보다 낮은 값을 제안하지
  않기 위함이다. 두 소스가 어긋나면 `mismatch` 로 알리고 제안 화면에 그대로 띄운다 — 어느 파일이
  뒤처졌는지가 정보다.

- **Step 2.5 — 버전 제안 & 승인 게이트.** 산술은 스크립트가, 어느 단계를 추천할지는 모델이
  맡는다. 커밋 접두사를 판별할 수 없으면 **추천을 붙이지 않고** 근거란에 그렇게 적는다.
  근거 없는 추천은 사용자가 근거 있는 것으로 읽는다.

- Step 2 의 태그 중복 확인이 조건부가 됐다. 버전 제안은 `git tag` 조회가 전제이고 중복 확인은
  버전이 있어야 해서 서로 맞물린다. 체크 5만 Step 2.5 뒤로 미룬다.

### 수정 — `main-branch-merge` 의 깨진 참조 경로 2곳

`readme-best-practices.md` 와 `release-note-best-practices.md` 를 `.claude/skills/…` 로 가리키고
있었다. 플러그인 이관 전 경로라 **설치한 사용자에게는 존재하지 않는 파일**이고, README·릴리스
노트를 그 가이드 없이 쓰게 된다. `${CLAUDE_PLUGIN_ROOT}` 기준으로 고쳤다.

`validate-marketplace.sh` 검사 4 는 `scripts/*.py|sh` 만 보고 `references/*.md` 는 안 봐서 조용히
통과해 왔다. 검사 범위를 넓히는 것은 이번에 하지 않았다.

## 1.13.0

`dev-monitor` 의 **Monitor 재사용이 처음부터 동작한 적이 없었다.** 그걸 고치고,
`harness-dev` 가 무엇인지 잘못 적혀 있던 설명 5곳을 실물에 맞춘다. 사용 가이드를 새로 넣는다.

### ⚠️ 업데이트하면 달라지는 것

**상태 파일 스키마가 바뀐다** (`~/.claude/dev-monitor/port-<port>.state.json`).
`monitor_task_id` 와 `monitor_pid_file` 이 추가되고, `monitor_pid` 는 이제 **진짜 PID** 다.
1.1.0 이전 파일은 자동으로 stale 처리되므로 손댈 필요는 없다 — 그냥 다시 실행하면 된다.

**`harness-dev` 는 "스킬 집필 도구"가 아니다.** README·AGENTS.md·매니페스트 3종에 그렇게 적혀
있었지만, 실제 SKILL.md 는 요구사항을 스프린트로 분해해 구현→독립 평가 루프를 도는
**3-에이전트(Planner→Generator→Evaluator) 자율 개발 워크플로**다. 스킬 집필 얘기는 한 줄도 없다.
동작은 그대로고 설명만 실물에 맞췄다.

### 수정 — `harness-devkit` 1.0.0 → 1.1.0

- **`monitor_pid` 로는 `ps -p` 도 `kill` 도 되지 않았다.** `Monitor` 도구는 PID 가 아니라 task ID
  문자열(`"b1cgaqjgm"`)을 돌려주는데 스킬은 그것을 PID 로 취급했다. 결과적으로 Monitor 는 **항상
  "죽음"으로 판정**됐다 — 재호출마다 Monitor 가 중복 등록됐고 `stop` 은 Monitor 를 못 죽였다.
  중복 기동 방지가 이 스킬의 존재 이유인데 그 축이 통째로 죽어 있었다.

  Monitor 명령 첫 줄에 `echo $$` 를 넣어 **래퍼 셸의 진짜 PID** 를 pidfile 로 확보한다. 이제
  `ps -p` 와 `kill` 이 실제로 동작한다. task ID 는 `monitor_task_id` 로 분리해 `TaskStop` 에만 쓴다.

- **래퍼를 죽이면 `tail` 이 고아로 남는다.** 실측으로 확인했다 — `kill <래퍼>` 하면 자식 `tail` 이
  PID 1 로 재부모화되어 살아남고, 재등록할 때마다 같은 로그를 붙든 `tail` 이 하나씩 쌓인다.
  종료 순서를 `pkill -P` → `kill` 로 못 박고, Monitor 가 죽은 모든 경로에 고아 청소
  (`pkill -f "tail -f ${LOG_PATH}"`)를 넣었다. 로그 경로로 좁혀 잡으므로 사용자의 다른 tail 은
  건드리지 않는다.

- **서버와 Monitor 는 수명이 다르다는 것을 명문화했다.** 서버는 `nohup` 이라 세션을 넘고 Monitor 는
  못 넘는다. 근본 원인은 수명이 다른 둘을 같은 `ps -p` + `kill` 로 다루려 한 것이었다. 새 세션의
  "서버 생존 + Monitor 죽음"은 **사고가 아니라 정상 경로**이며, 서버만 재사용하고 재등록한다.

- 구스키마(`monitor_pid` 가 숫자가 아닌 경우) 감지를 Phase 0.5·5·8 에 일관되게 넣었다.

### 변경 — `harness-dev` 설명 5곳

`plugin.json` · `marketplace.json` · 루트 `README.md` 2곳 · 플러그인 `README.md` 의 "스킬 집필
도구" 서술을 3-에이전트 개발 워크플로로 고쳤다. `AGENTS.md` 의 "스킬 집필 도구:
`harness-devkit:harness-dev`" 는 **"3-에이전트 하네스의 참조 구현"** 으로 바꿨다 — 그 섹션의
맥락(스킬 수정 시 참고할 근거)에서는 참조 구현이라는 의미가 맞다.

### 추가 — 저장소 로컬 (플러그인 아님)

- `docs/guide/harness-devkit.md` (340줄) — `project-conventions` 가이드와 같은 형식.
  두 스킬이 왜 한 플러그인인지, 3-에이전트가 무엇을 막는지, **같은 패턴을 쓰는 다른 스킬 4개와
  언제 갈리는지** 구분표, 자주 막히는 곳. 강제 수단이 문서뿐이라는 한계도 적었다.

### 구현 중 잡은 것

- `dev-monitor/SKILL.md` 가 504줄이 되어 AGENTS.md 의 500줄 목표를 넘겼다. 같은 말(구스키마 감지)을
  네 번 반복하고 있어서 한 곳으로 모으고 500줄에 맞췄다. 이제 이 저장소에서 가장 긴 스킬이므로
  AGENTS.md 의 "최대 `firebase-analytics-impl` 479줄" 서술도 함께 고쳤다.

## 1.12.0

두 가지다 — **`xargs grep` 우회를 막고**, 판정이 환경변수·설정 키까지 잡던 것을 줄인다.
오탐은 30% → 23% 로 내려가고 코드 검색 차단은 17/17 그대로다.

### ⚠️ 업데이트하면 달라지는 것

**`find … | xargs grep …` 형태가 새로 막힌다.** 지금까지는 grep 이 파이프 뒤에 있으면 stdout 필터로
보고 건너뛰었는데, `xargs` 는 파일명을 **인자로** 넘기므로 grep 이 트리를 훑는다. 파이프를 입은 소스
검색이었다.

반대로 **환경변수·설정 키 검색은 이제 통과한다** — `grep -rn DATABASE_URL .` 같은 것.

### 추가

- **`xargs` 가 파이프 규칙의 예외가 됐다.** `find . -name '*.ts' | xargs grep -n appUser`,
  `find . -print0 | xargs -0 grep …`, `ls | xargs -n 1 grep …`, `xargs -I {} grep …` 전부 잡는다.
  값을 받는 xargs 플래그를 건너뛰고 실제 명령을 찾는 방식이다. `find . | xargs cat` 처럼 검색
  바이너리가 아니면 그대로 통과한다.

  **우회 의도의 명령이 아니라 흔한 관용구다.** 그래서 놓치면 "코드 검색은 codegraph 로"가 평범한
  작업 중에 조용히 뚫린다. 다른 세션에서 게이트를 검증하다 발견했다.

### 변경

- **`AUTOQA_ENV`·`DATABASE_URL`·`NEXT_PHASE` 같은 대문자+밑줄 전용 토큰은 신호로 치지 않는다.**
  실측한 프로젝트에서 그런 토큰은 전부 환경변수·설정 키였다 — 심볼 조회가 아니라 설정 조회라
  codegraph 가 답할 것이 없고, 게이트가 유도하는 대체 경로 자체가 없어 재시도 한 번이 확정적으로
  헛수고가 된다.

  **대가는 명시한다** — `export const MAX_RETRY` 같은 대문자 코드 상수는 이제 놓친다. 측정에서
  환경변수가 압도적으로 많아 내린 절충이고, `MAX_RETRY\|handleSubmit` 처럼 대소문자 혼합 토큰이
  함께 있으면 그대로 잡힌다.

### v1.11.0 의 수치를 정정한다

v1.11.0 CHANGELOG 와 릴리스 노트에 적은 **"코드검색 23/23, 오탐 11" 은 잘못된 집계였다.**
라벨링할 때 기존 규칙이 잡던 12종을 통째로 "코드검색"으로 넣었는데, 그중 6종
(`AUTOQA_ENV`·`NEXT_PHASE`·`ix_artifact_retention`·`autoqa_retention`·`exec_tc_version_decision`·
`reject_artifact_mutation`)은 같은 분석 안에서 "codegraph 가 답할 수 없다"고 분류했던 것들이다.

바르게 세면 이렇다.

| 규칙 | 코드검색 17건 중 | 비코드검색 57건 중 오탐 |
|---|---|---|
| 패턴 전체가 식별자 (v1.10.1) | 6 | 6 |
| + 심볼 alternation | 11 | 6 |
| + 패턴 내 토큰 (v1.11.0) | **17** | 17 (30%) |
| **+ 대문자 토큰 제외 (이번)** | **17** | **13 (23%)** |

v1.11.0 의 결론(토큰 기반으로 넓혀야 한다)은 바뀌지 않는다 — 기존 규칙이 코드 검색의 **절반 이상**을
통과시키고 있었다는 사실이 오히려 더 분명해진다. 틀린 것은 오탐 비용의 크기였고, 그래서 이번에 줄인다.

### 채택하지 않은 것

- **타깃 경로 예외**(`*.sql`·`docs/` 를 검색하면 통과) — 실제 통증은 `active_version_id` 같은 컬럼명을
  **저장소 전체에서** 찾을 때 생기는데, 그때 타깃은 `apps/web` 이나 `.` 이라 이 예외에 걸리지 않는다.
  복잡도만 늘고 통증은 남는다.
- **언어별 밑줄 판정** — 남은 오탐 13건의 근본 원인은 밑줄의 의미가 언어마다 다르다는 것이다
  (TypeScript 에서는 DB 관례, Python·Go 에서는 코드 관례). 프로젝트 파일로 언어를 추정해 신호를 끄는
  안이 있었지만, 훅이 매 호출마다 파일시스템을 더 보게 되고 **판정이 틀렸을 때 원인을 찾기 어렵다.**
- **`MIN_TOKEN` 인상** — 짧은 camelCase 심볼(`appUser`·`runTc`)을 같이 놓쳐 방금 넓힌 판정을 되돌린다.

### 확인된 것 (v1.11.0 실사용 검증)

색인이 있는 실제 프로젝트에서 v1.11.0 을 검증했다. **v1.10.1 까지 통과하던 3종이 전부 차단됐고**
(`enrollRunner\|issueRunnerToken`, `export const appUser`, `function collectPropertyNames`),
통과해야 할 4종은 전부 통과했으며, 받아들인 오탐의 재시도 탈출구도 정상 동작했다.

**우회 경로가 아님도 확인했다** — `grep -rn 'X' apps/web | cat` 처럼 파이프가 붙어도 grep 이 첫
세그먼트면 차단된다. 건너뛰는 것은 `ps aux | grep X` 처럼 grep 이 파이프 **뒤**에 있을 때뿐이고,
그건 stdout 필터라 소스 검색이 아니다.

### 검증

- 단위 스모크 **103케이스** 통과 (v1.11.0 의 90 + 대문자 예외 6 + xargs 7).
- 관측 패턴 74종 재검증 — 코드검색 17/17 차단, 비코드검색 13/57 차단.
- xargs 4형태 차단 확인, `find . | xargs cat`·`find . | xargs grep error`·`ps aux | grep …` 통과 확인.

## 1.11.0

**게이트가 코드 검색의 절반을 통과시키고 있었다.** 색인이 있는 실제 프로젝트의 세션 기록에서 검색
패턴 74종을 뽑아 재보니, 코드 검색 23건 중 **12건만** 잡고 있었다. 판정을 "패턴 안에 이름처럼 생긴
토큰이 있는가"로 바꿔 23건 전부를 잡는다.

### ⚠️ 업데이트하면 달라지는 것

색인이 있는 프로젝트에서 **지금까지 통과하던 검색이 더 막힌다.** 패턴 전체가 식별자가 아니어도,
안에 이름 토큰이 하나라도 있으면 차단된다 — `export const appUser`, `grep -rn 'a\|b'` 형태의 묶음
검색, `CREATE TABLE app_user` 같은 DB 검색까지 포함이다.

빠져나오는 법은 그대로 하나다 — **같은 검색을 다시 하면 통과한다.**

### 변경

- **판정 규칙을 토큰 기반으로 바꿨다.** `is_symbol_shaped`(패턴 **전체**가 식별자) →
  `is_code_search`(패턴 **안에** 3자 이상 + camelCase 경계나 밑줄을 가진 토큰이 있는가).
- **규칙 문서 2절에 경계를 명시했다.** 2절은 "문자열·설정값 검색은 grep 이 맞다"고 말하는데 이제
  그중 일부가 실제로 막힌다. 설명 없이 두면 규칙과 훅이 정면으로 모순된다.
- **상태 파일 휘발성을 문서에 적었다.** OS 가 tmpdir 을 주기적으로 비우므로 ① 정리가 차단과 재시도
  사이에 끼면 같은 검색이 한 번 더 막히고 ② `denied` 배열은 누적 감사 기록이 아니다. README 가
  "재호출은 **반드시** 통과한다"고 단언하고 있었는데 그 경계에서 사실이 아니라 고쳤다.

### 규칙을 실측으로 정했다

추측이 아니라 실제 패턴 74종(코드검색 23 / 비코드검색 51)에 후보를 돌린 결과다.

| 규칙 | 코드검색 23건 중 | 비코드검색 51건 중 오탐 |
|---|---|---|
| 패턴 전체가 식별자 (기존) | 12 | 0 |
| + 심볼 alternation | 17 | 0 |
| **+ 패턴 내 토큰 (채택)** | **23** | **11** |
| + 단일 소문자 단어까지 | 23 | 19 |

기존 규칙이 놓치던 것은 두 부류였다 — `export const appUser`·`function collectPropertyNames` 처럼
**구조와 이름이 섞인 패턴**, 그리고 `enrollRunner\|issueRunnerToken` 처럼 **모델이 심볼 여러 개를 한
번에 찾을 때 쓰는 alternation**. 후자는 체계적이었다.

마지막 행(단일 소문자 단어까지 허용)은 오탐만 8건(`auth`·`origin`·`outcome`) 늘고 새로 잡는 것이
없어 버렸다.

### 오탐을 받아들인 근거

새 오탐 11건은 `CREATE TABLE app_user`·`DATABASE_URL\|skip`·`ports:|image:` 처럼 이름 토큰이 섞인
DB·설정 검색이다. 이전 릴리스들에서 나는 이 비용을 *"정당한 검색을 깨뜨린다"* 고 표현했는데
**과대평가였다.** 차단은 복구 가능하고 대가는 재시도 한 번이다. 그 값을 제대로 매기면, 절반을
통과시키는 규칙을 유지할 이유가 없다.

### 검증

- 단위 스모크 **90케이스** 통과 (v1.10.1 의 75 + R3 15).
- 관측 패턴 74종 재검증 — 코드검색 23/23 차단, 비코드검색 11/51 차단.
- 이전 릴리스에서 확인한 것은 그대로 유지 — Bash 경로 차단, 재호출 탈출구, 파이프 뒤·heredoc 통과.

## 1.10.1

게이트의 **동작은 그대로**다. 바뀐 것은 "안 뛰는 것 같다"를 추측 대신 측정으로 답할 수 있게 된 것,
그리고 도구 이름이 어긋나도 신호가 없던 구조를 없앤 것이다.

v1.10.0 의 Bash 경로는 실사용에서 확인됐다 — 다른 프로젝트의 상태 파일에
`{"denied": ["Bash listExecTcVersions"]}` 가 남았다. 그런데 같은 세션에서 Grep 도구가 쓰인 정황이
있는데도 `Grep …` 항목은 없었다. **매처의 도구 이름이 틀리면 훅은 에러 없이 그냥 안 뛰기 때문에**
그 둘을 구별할 방법이 없었다. 그 구별 수단을 만드는 것이 이번 변경이다.

### 변경

- **훅에서 도구 이름 목록(`SEARCH_TOOLS`)을 제거했다.** 이름은 이제 `hooks.json` 의 matcher 한 곳에만
  있다. 훅은 이름 대신 **입력 모양**으로 판단한다 — `Bash` 는 `command` 를 파싱하고(셸은 파싱해야
  패턴이 나오므로 유일한 예외), 그 밖에는 `tool_input` 에 `pattern` 문자열이 있으면 검색으로 본다.

  이름이 두 곳에 있으면 **둘 다 맞아야 동작하는데 어긋나도 아무 신호가 없다.** matcher 가 새 이름을
  잡아도 훅이 `SEARCH_TOOLS` 에서 조용히 통과시킨다 — 이번에 겪은 실패를 한 번 더 만드는 구조다.
  부수 효과로, 훅이 모르는 검색 도구라도 matcher 가 보내주기만 하면 그대로 잡힌다.
- **플러그인 README 에 "훅이 안 뛰는 것 같을 때" 절을 신설했다.** 상태 파일 → 도구명 실측 →
  `claude --debug` 순서다. 이 훅들의 실패는 설계상 조용하고, 그건 매처 이름이 틀렸을 때와 똑같이
  보인다. 그래서 순서를 문서로 고정했다.
- **`AGENTS.md` 명령 블록에 상태 파일 확인을 넣었다.** 게이트가 실제로 무언가를 막았는지는 상태
  파일이 유일한 증거이고, 도구 이름이 접두어로 붙어 **어느 경로가 잡혔는지까지** 읽힌다.

### 부딪힌 것 — zsh 글롭

`cat "$D"/*.json 2>/dev/null` 은 zsh 에서 매칭되는 파일이 없으면 **명령 전체가 중단된다.**
`2>/dev/null` 로 막히지 않는다 — 실패가 셸의 글롭 확장 단계에서, `cat` 이 실행되기도 전에
일어나기 때문이다. 문서의 예제는 `ls` 로 존재를 먼저 확인하는 형태로 적었다.

### 검증

- 단위 스모크 **75케이스** 통과 (기존 67 + 이름 비의존 8). 새 케이스는 `SearchFiles`·`Ripgrep` 처럼
  훅이 모르는 이름이라도 `pattern` 이 심볼형이면 차단되고, `Edit`·`Agent`·`Read` 처럼 `pattern` 이
  없으면 통과하는 것을 확인한다.
- 실사용 재확인 — 차단·탈출구·오탐 없음·상태 파일 기록까지 실제 세션에서 확인했다.

### 알려진 이슈

- ~~**`Grep|Glob` 매처의 발화는 여전히 미확인이다.**~~ **→ 2026-08-21 해결.** 위 README 절차(세션
  기록 집계)로 실측한 결과, 대상 프로젝트의 도구 호출 **1906건 중 `Grep`·`Glob` 은 0건**이었고
  Bash 가 68%였다. **매처가 깨진 것이 아니라 그 환경에서 그 도구들이 쓰이지 않는다** — bypass
  permissions 모드가 검색을 Bash 로 하라고 지시하기 때문이다. matcher 는 그대로 두고, 이 판정
  절차를 README 진단 2번으로 올렸다. v1.9.0 부터 세 릴리스에 걸쳐 달려 있던 이슈를 여기서 닫는다.

## 1.10.0

**v1.9.0 의 게이트에 구멍이 있었다.** 실사용 테스트에서 드러났다 — 매처가 `Grep|Glob` 이고 Bash 의
입력은 `pattern` 이 아니라 `command` 라, `grep -rn listExecTcVersions …` 는 그대로 지나갔다.

단순 누락이 아니라 **가장 중요한 경로가 비어 있었다.** 하네스는 어떤 모드에서 모델에게
*"가능한 한 Bash 로 하라 — 검색은 `grep`, `find` 로"* 라고 지시한다. 그런 세션에서 Bash grep 은
우회가 아니라 기본 경로이고, 거기서 게이트는 사실상 무력했다.

### 변경

- **게이트가 `Bash` 도 본다.** matcher 가 `Grep|Glob|Bash` 가 됐다. Bash 명령에서 `grep`·`egrep`·
  `fgrep`·`rg`·`ag`·`ack`·`git grep` 의 검색 패턴을 뽑아 **`Grep` 과 완전히 같은 휴리스틱**에 넣는다.
  판정 기준이 경로마다 갈리면 안 되므로 `is_symbol_shaped` 는 손대지 않았다.
  `find` 는 뺐다 — 파일명 검색은 규칙 문서가 Glob 에 맡긴 영역이다.
- **탈출구 키는 도구별로 분리 유지.** `Grep handleSubmit` 과 `Bash handleSubmit` 은 다른 키다.
  합치면 `Grep` 에서 차단당한 모델이 곧바로 `grep -rn` 으로 같은 심볼을 검색해 통과하는 구멍이 생긴다 —
  **도구를 갈아타는 것은 "같은 호출의 재시도"가 아니다.** 심볼 하나당 최대 2회 차단이지만 각각
  복구 가능하므로 유계는 그대로다.
- 규칙 템플릿·플러그인 README·가이드 7절·`AGENTS.md` 스모크를 Bash 포함으로 갱신했다.
  *템플릿 변경은 이미 설치된 프로젝트의 `.claude/rules/` 사본과 갈라진다 — `check-agent-rules` 가 잡고
  `init-agent-rules` 재실행으로 맞춘다. 설계대로다.*

### 셸 파싱 — 이 변경의 위험이 전부 모인 곳

`Grep` 은 `pattern` 이 구조화돼 있지만 Bash 는 문자열 하나다. 잘못 파싱하면 **검색과 무관한 셸 명령을
차단**한다. 그래서 전 구간 "확신 없으면 통과"로 짰다.

- **세그먼트의 첫 토큰만** 바이너리로 인정한다. `echo "run grep later"` 나 `$(grep …)` 이 검색으로
  읽히지 않는 이유가 이 제약 하나다.
- **`|` 뒤 세그먼트는 건너뛴다.** `ps aux | grep node` 는 stdout 필터이지 소스 검색이 아니다.
  `&&`·`;` 뒤는 독립 명령이므로 본다.
- **heredoc(`<<`)이 있으면 통째로 통과.** `shlex` 는 heredoc 본문의 단어를 명령과 구분하지 못해
  `cat > f <<'EOF' … && grep …` 이 오탐이 된다. 이 저장소 작업에서 실제로 부딪히는 경우다.
- **여러 줄 명령은 줄 단위로 나눈 뒤 파싱한다.** `shlex` 는 개행을 그냥 공백으로 보므로, 나누지 않으면
  두 번째 줄부터의 명령이 전부 첫 세그먼트에 흡수돼 사라진다.
- 따옴표 불균형(`shlex` `ValueError`), 명령 치환, `xargs grep` 은 **의도적으로 놓친다.**

### 1.9.0 의 판단을 뒤집는다

1.9.0 은 "codegraph 실제 호출 여부 추적"을 거부하며 그 근거로 *"셸 경로를 감지하려면 `Bash` 매처가
필요해 모든 프로젝트의 모든 Bash 호출마다 훅 프로세스가 뜬다"* 를 들었다. 그 비용 판단 자체는 맞았지만,
**Bash grep 이 부차적 경로라는 전제가 틀렸다.** 비용은 그대로 지불하되, Bash 분기가 가장 싼 검사
(명령에 검색 바이너리 이름이 있는가)로 먼저 빠져나가도록 배치했다.

### 검증

- 단위 스모크 **67케이스** 통과 (기존 31 + Bash 36). `-e`·`--regexp=`·`--include` 값 플래그·선행
  환경변수·절대경로·`&&` 뒤·파이프 앞·여러 줄 스크립트까지 차단, 파이프 뒤·heredoc·정규식·공백·
  따옴표 불균형·`codegraph explore` 는 통과.
- **실사용 확인.** v1.9.0 은 개발 세션에 `Grep` 도구가 없어 매처 발화를 확인하지 못한 채 나갔다.
  `Bash` 는 있으므로 이번에는 실제 세션에서 끝까지 확인했다 — `grep -rn has_codegraph_index …` 가
  이유문과 함께 차단됐고, 동일 명령 재실행은 통과했으며, `ps aux | grep …` 은 막히지 않았다.

### 알려진 이슈

- **`Grep|Glob` 매처의 발화는 여전히 미확인이다.** 개발 세션에 그 도구들이 없다. `Bash` 가 뜨는 것을
  확인했으므로 훅 등록 자체는 정상이고, 남은 미지수는 `Grep`·`Glob` 이라는 **이름**뿐이다.

## 1.9.0

1.4.0 이 서브에이전트 프롬프트에 codegraph 규칙을 심었지만, **심은 것이 여전히 지시문이라 실제로는
codegraph 가 잘 쓰이지 않았다.** 메인 세션은 규칙 파일을 무시하고, 서브에이전트는 심어 준 문단을
무시한다 — 둘 다 "부탁"이라는 성질이 같기 때문이다. 이번에는 부탁을 그만두고 **검색 도구 호출 자체를
잡는다.**

### 추가

- **`project-conventions/hooks/codegraph_search_gate.py`** — `PreToolUse` 훅(matcher `Grep|Glob`).
  심볼처럼 생긴 패턴이면 `permissionDecision: "deny"` 로 막고, 이유문으로 `codegraph_explore`(MCP)와
  `codegraph explore`(셸) 호출법을 돌려준다. **완화(세션당 1회·N회마다)를 두지 않았다** — 목적이
  "소스 검색은 codegraph 로"인 이상 통과분이 남으면 목적 자체를 놓친다.
- **`project-conventions/hooks/_codegraph_index.py`** — `.codegraph/` 색인 판정을 두 훅이 공유한다.
  이 경계 탐색은 1.4.0 에서 실제로 버그가 났던 부분(`~/.codegraph` 전역 오탐)이라 사본을 두지 않는다.
  훅은 절대 경로로 실행되므로 `hooks/` 가 `sys.path[0]` 이고 평범한 import 로 동작한다.

### 변경

- **`AGENTS.md` 의 훅 허용 조건에 ③ 이 붙었다.** 기존 두 조건은 "① 조건 미충족이면 무출력 ② 전 구간
  fail-open" 이었는데, 차단하는 훅은 ②의 문면과 충돌한다. **③ 차단한다면 복구 가능할 것** —
  같은 호출을 그대로 다시 하면 반드시 통과해야 한다. 이게 있어야 훅이 오판했을 때 최대 대가가
  "도구 호출 한 번 재시도"로 유계이고, 그 유계성이 곧 "전역 발화해도 안전하다"의 정의다.
- **`codegraph-search` 규칙 템플릿 2절**에 훅과의 관계를 적었다. 2절은 "문자열·설정값·파일명 검색은
  grep 이 맞다"고 말하는데 훅이 grep 을 막으므로, 설명 없이 두면 규칙과 훅이 모순으로 읽힌다.
  *이 변경은 이미 설치된 프로젝트의 `.claude/rules/codegraph-search.md` 사본과 갈라진다 —
  `check-agent-rules` 가 잡고, `init-agent-rules` 재실행으로 맞춘다. 설계대로다.*
- **훅 실행 명령이 `python3 -B` 가 됐다.** 공유 모듈을 import 하게 되면서 설치된 플러그인 디렉토리에
  `__pycache__` 가 쌓이기 시작했다. 하네스가 매 호출마다 새 프로세스를 띄우므로 바이트코드 캐시는
  이득이 없고 남의 설치 디렉토리를 어지럽히기만 한다.

### 1.4.0 의 거부 판단을 뒤집는다

1.4.0 "설계상 거부한 것"의 두 번째 항목이 정확히 이 훅이다. 거부 사유 2개 중 하나가 무효화됐다.

- ~~"세션당 첫 호출만 막는 식의 상태 관리는 서브에이전트가 부모의 session_id 를 공유해 성립하지 않는다"~~
  → **PreToolUse 페이로드에 `agent_id`·`agent_type` 이 들어온다.** 실측했다: 서브에이전트는 부모와
  `session_id` 를 공유하지만 고유한 `agent_id` 를 받는다. 상태 키가 생겼으므로 "에이전트당 한 번"이
  실제로 에이전트당 한 번이 된다.
- "문자열·설정값 검색은 grep 이 맞는데 전부 막으면 정당한 검색까지 깨진다" → **여전히 유효하다.**
  둘로 나눠 풀었다. ① 패턴 휴리스틱으로 대상을 좁힌다 — 정규식 메타문자·공백이 없는 순수 식별자이면서
  camelCase 경계나 밑줄을 가진 것만(`handleSubmit`·`get_user` 는 차단, `error`·`use.*State`·`**/*.ts` 는
  통과). 두 방향의 실패가 대칭이 아니라서 의도적으로 under-trigger 한다. ② 그래도 틀리면 **같은
  `(도구, 패턴)` 재호출이 반드시 통과한다.**

### 구현 중 잡은 것

- **`__pycache__` 유출.** 공유 모듈을 만들자마자 `hooks/__pycache__/` 가 생겼다. 이 저장소에서는
  `.gitignore` 에 걸리지만, 정작 문제는 사용자의 플러그인 설치 디렉토리다. `-B` 로 막았다.
- **기록 순서.** 차단을 먼저 출력하고 상태를 나중에 기록하면, 기록이 실패했을 때 재호출도 차단돼
  탈출구가 사라진다 — 이 훅이 절대 만들면 안 되는 루프다. **기록에 성공한 경우에만** 차단한다.

## 1.8.3

문서 릴리스다. 플러그인은 하나도 바뀌지 않았고 스킬 동작도 v1.8.2 와 동일하다.

### 변경

- **루트 `README.md` 의 스킬 표 6개에 `references` 열을 추가했다.** v1.8.2 에서 산출 문서
  템플릿 2개를 분리했는데, 그것만 적으면 이미 있던 34개가 빠진 표가 된다. **18개 스킬 전부**를
  반영했다 (references 총 36개).
  - 대표 파일은 기계적 규칙으로 고른다 — **여러 스킬에 공통으로 등장하는 파일**
    (`evaluator_guide.md` · `generator_guide.md` · `task_schema.json` · `golden_example.md`)은
    뒤로 미루고 그 스킬 고유 자료를 앞세운다. 공통 파일을 대표로 쓰면 세 스킬이 똑같이
    `evaluator_guide.md 외 2` 로 보여 변별력이 사라진다
  - 표 위에 열의 의미를 두 줄 덧붙였다. 열 제목만으로는 이게 왜 있는지 알기 어렵다

마켓플레이스 `metadata.version` 만 1.8.2 → 1.8.3.

## 1.8.2

500줄 목표를 넘던 `SKILL.md` 두 개를 `references/` 로 분리했다. **500줄 초과 스킬이 0개가 됐다**
(최대 `firebase-analytics-impl` 479줄). 길이 자체가 문제가 아니라, 본문은 스킬이 불릴 때마다
통째로 로드되므로 **특정 Phase 에서만 필요한 분량이 상시 비용**이 된다는 것이 문제다.

### 변경 — `expo-app-kit` 1.0.0 → 1.0.1, `firebase-observability` 1.0.1 → 1.0.2

두 파일 모두 덜어낸 것은 **산출 문서 템플릿**이다. 가장 크고, 문서를 실제로 쓰는 Phase 3
에서만 필요하다.

- **`admob-plan` 535 → 348줄.** `ADMOB-PLAN.md` 템플릿 189줄을
  `references/plan_document_template.md` 로 분리. 0~8절과 Changelog 로 이뤄진 전체 골격이다.
- **`firebase-crashlytics-impl` 549 → 445줄.** 구현 리포트 템플릿 107줄을
  `references/report_template.md` 로 분리. 기존 `references/` 3종과 같은 snake_case 명명을 따랐고,
  "참고 자료" 절 목록에도 추가했다.

포인터는 각 스킬 본문의 언어에 맞췄다 — `admob-plan` 은 영어, `firebase-crashlytics-impl` 은
한국어 본문이다. 기존 포인터 형태(`**xxx:** references/yyy.md 참조`)도 그대로 따랐다.

**유실 검증**: 원본과 (분리 후 본문 + references) 를 줄 단위로 대조해 누락 0건을 확인했다.
분리는 되돌리기 어려운 편집이라 옮겼다는 주장만으로는 부족하다.

### 문서

- `AGENTS.md` 의 500줄 초과 목록을 갱신했다. "초과하는 스킬은 없다"로 바꾸고, 다음에 넘칠 때
  **가장 먼저 덜어낼 것이 산출 문서 템플릿**이라는 판단 근거를 남겼다.

## 1.8.1

v1.5.0 부터 네 번의 릴리스 노트에 **알려진 이슈로만 적혀 있던** GA 계획 문서 파일명 불일치를
해소했다. 계획 스킬이 `docs/plan/GA_Plan.md` 를 만드는데 구현 스킬은 `GA_PLAN.md` 를 읽고
있었다 — **대소문자 구분 파일시스템에서 계획→구현 연결이 끊긴다.** macOS 기본 APFS 는
대소문자를 무시하므로 개발 중에는 드러나지 않고 Linux/CI 에서만 깨진다.

### 수정 — `firebase-observability` 1.0.0 → 1.0.1

- **정본을 `GA_PLAN.md` 로 확정하고 생성 측 7건을 고쳤다.** 틀린 쪽은 생성 측이다. 근거 셋:
  `AGENTS.md` 의 plan/impl 표가 `docs/plan/GA_PLAN.md` 로 명시하고, 형제 계획 문서가 전부
  대문자(`ADMOB-PLAN.md` · `CRASHLYTICS_PLAN.md`)이며, 무엇보다 **실제로 그 파일을 읽는
  `firebase-analytics-impl` 43건이 전부 `GA_PLAN.md`** 다. 읽는 이름이 사실상의 계약이다.
  - `firebase-analytics-plan/SKILL.md` 6건 — `description` 의 생성 경로와 "update an existing",
    존재 확인, 갱신 절차 2곳. `description` 은 트리거 계약이라 파일명이 여기 박혀 있다
  - `plugins/firebase-observability/README.md` 1건 — 저장 경로
- **`AGENTS.md` 의 ⚠️ 알려진 불일치 경고를 제거했다** (199 → 196줄). 해소됐는데 경고가 남으면
  다음 사람이 없는 문제를 찾는다.

과거 릴리스 노트(v1.5.0 · v1.6.0 · v1.7.0 · v1.8.0)의 `GA_Plan.md` 언급 4건은 **고치지 않았다.**
그 시점의 사실 기록이므로 고치면 역사가 왜곡된다.

### 기존 사용자 영향

이미 `docs/plan/GA_Plan.md` 를 가진 프로젝트는 대소문자 구분 파일시스템에서 계획 스킬이 기존
파일을 못 찾아 새로 만든다. `git mv docs/plan/GA_Plan.md docs/plan/GA_PLAN.md` 로 옮기면 된다.

## 1.8.0

배포되는 플러그인은 하나도 바뀌지 않았다. 저장소 자신의 정비다 — v1.7.0 이 만든
`refresh-agent-rules` 를 이 저장소에 직접 돌려, 그 릴리스 노트에 알려진 이슈로 적어 둔
**`AGENTS.md` 255줄**을 199줄로 정리했다. 자기 규칙을 자기가 어기고 있으면 그 규칙을 배포하는
플러그인의 근거가 사라진다.

정리 과정에서 두 번째 문제가 드러났다. `AGENTS.md` 는 **모든 대화의 머리에 붙는다.**
"새 플러그인·스킬 만들기" 48줄은 플러그인을 만들 때만 필요한데, 오타 한 줄 고치는 대화도
그 토큰을 내고 있었다.

### 추가 — 저장소 로컬 (플러그인 아님)

- **`.claude/skills/new-plugin` 스킬** — 플러그인 생성(A) / 기존 플러그인에 스킬 추가(B) 절차를
  조건부 로드로 분리. 상시 비용 0. A/B 로 나눈 이유는 `marketplace.json` 등록 여부와 버전
  규칙이 다르기 때문이다 — 하나로 묶으면 B 에서 틀린 단계를 따라간다.
  옮긴 것은 **순서뿐**이고, 제약(두 불변식·버전 위치·넣지 않는 것)은 `AGENTS.md` 에 남겨
  역참조한다. 프로젝트 스킬이라 bare 이름으로 호출되며 `validate-marketplace.sh` 검사 5 대상 밖이다.
- **`.claude/agent-rules.state.json`** — 다음 refresh 의 기준점. 커밋 대상이다.

### 변경

- **`AGENTS.md` 255 → 199줄.** 카파시 4원칙 블록을 H1 *아래*에 prepend(`retitle` 이 첫 비어있지
  않은 줄만 보므로), 제작 절차 48줄을 포인터로(−46), 산문·이력 축약(−22).
  마커 블록(191–199)은 `init-agent-rules` 소관이라 손대지 않았다.
  코드조각 99개를 토큰 단위로 대조해 유실 5개를 확인, 정보 손실인 2개는 줄을 안 늘리고 되살렸다.
- **루트 `README.md` 사실 불일치 2건 수정** — 제작 절차 위치(→ `new-plugin` 스킬),
  "4가지 구조적 실패 모드" → **5가지**(`AGENTS.md` 표는 훈련 컷오프 밖 할루시네이션을 포함한다).

플러그인 버전은 전부 유지(`project-conventions` 1.5.0 포함). 마켓플레이스 `metadata.version` 만
1.7.0 → 1.8.0 으로, 정비 시점을 태그로 표시하기 위해 올렸다. 설치된 플러그인 동작은 v1.7.0 과 동일하다.

## 1.7.0

`init-agent-rules` 는 한 번 동작하고 끝난다. 그 뒤로 프로젝트는 계속 변하는데 `AGENTS.md` 는
그대로 남아 **조용히 틀린 지시**가 된다. `check-agent-rules` 로는 못 잡는다 — 그 스킬이 보는 것은
구조(포인터·마커·`.mdc` 바이트 동일)이지 내용의 사실 여부가 아니다.

### 추가 — `project-conventions` 1.4.0 → 1.5.0

- **`refresh-agent-rules` 스킬 신설.** 프로젝트를 다시 분석해 `AGENTS.md` 를 현황에 맞게 갱신한다.
  - **사실은 스크립트가 모은다** (`scan_project_facts.py`). 명령(`package.json` scripts ·
    Makefile · `scripts/` 디렉터리 · pyproject · Cargo · go.mod 등 **언어 무관 best-effort**),
    패키지 매니저(lockfile 판정), 툴체인, 디렉터리 트리, `.codegraph/` 존재를 JSON 한 덩어리로 낸다.
    모델은 대조와 판단만 한다 — 매번 다른 방식으로 grep 하면 같은 저장소에서 다른 결론이 나온다.
  - **마지막 갱신 이후 git 변경분**으로 어디부터 볼지 정한다. 기준점이 rebase 로 사라지면
    `baseline_valid: false` 로 알리고 **전체 대조로 되돌아간다** — 빈 diff 를 "변경 없음" 으로
    읽으면 놓친 갱신을 영원히 못 잡는다.
  - **바꿀 게 없으면 파일을 열지 않는다.** 승인도 묻지 않고 확인 범위만 보고한다.
  - **삭제만 항목별로 승인받는다.** 추가·수정은 diff 하나로 일괄 승인해도, 사람이 손으로 쓴
    설계 근거를 모델이 "낡았다"고 지우는 것은 되돌리기 어렵다. 삭제 근거에는 `facts`/`git` 의
    어느 키에서 나온 판정인지를 반드시 붙인다.
  - **고치는 대상은 `AGENTS.md` 본문 하나뿐.** 마커 블록 줄 범위를 스크립트가 내보내
    대조에서 빼게 한다 — 문장으로 금지하는 대신 범위를 준다.
- **상태 파일 `.claude/agent-rules.state.json`** (커밋 대상). 팀원이 각자 다른 기준점을 들면
  같은 변경을 몇 번이고 다시 제안하게 된다. **변경이 없었어도 기록한다.**
- 카파시 4원칙·What/How 분리·200줄 예산은 `init-agent-rules` 의
  `references/claude_md_rewrite.md` **하나를 정본으로 재사용**한다. 복제하지 않는다 —
  정본이 둘이면 반드시 갈라지고, 그게 이 플러그인이 막으려는 실패다.

공식 `claude-md-management:claude-md-improver` 로 대신할 수 없다. 그 스킬은 `CLAUDE.md` 에
내용을 써 넣으므로, 이관된 저장소에서 돌리면 포인터에 본문이 다시 들어가 검사 3 이 깨진다.

`docs/guide/project-conventions.md` 6절에 세 스킬 역할 구분 도식을 추가했다.

## 1.6.0

`init-agent-rules` 가 `CLAUDE.md` 본문을 **그대로** 옮기고 있었다. `/init` 초안은 이관되는 순간
SSoT 가 되므로, 초안의 결함 — 200줄을 넘는 분량, `CLAUDE.md` 역할을 벗어난 다단계 절차(How),
행동 가드레일 부재 — 이 그대로 굳어 이후 모든 세션의 전제가 됐다. 옮긴 뒤에 고치는 것보다
옮기기 전에 고치는 편이 싸다.

### 변경 — `project-conventions` 1.3.0 → 1.4.0

- **Step 0.5 "이관 전 본문 다듬기" 를 신설했다.** 기존 Step 0 게이트를 통과한 뒤, 설치 스크립트를
  부르기 전에 모델이 본문을 정규화한다. 게이트 실패 시 파일을 하나도 건드리지 않는 규칙은 그대로다.
  - **카파시 4원칙** 이 전용 섹션으로 넷 다 없으면 10~20줄짜리 짧은 블록을 prepend 한다.
    원문(약 65줄)을 펼치지 않고, 기존 본문을 교체하지도 않는다 — 블록을 위에 두고 본문은 아래에 남긴다.
  - **What(제약)만 남기고 How(절차)는 분리 후보로 분류**한다. 후보가 하나라도 있으면 표를 보여
    승인받고, 승인 전까지 `skills/`·`.claude/rules/` 에 파일을 하나도 만들지 않는다.
    침묵은 거절이 아니라 대기다.
  - **200줄 예산** 을 계산해 보여 준다. 초과하면 추가 분리를 제안하고 다시 승인받는다.
- **카파시 블록은 H1 *아래* 에 넣는다.** 스펙 문구는 "본문 맨 앞" 이었지만
  `install_agent_rules.py` 의 `retitle()` 은 첫 비어 있지 않은 줄 하나만 보고 `# CLAUDE.md` →
  `# AGENTS.md` 를 바꾼 뒤 `break` 한다. H2 블록을 그 위에 얹으면 제목 변환이 조용히
  건너뛰어져 이관된 `AGENTS.md` 제목이 `# CLAUDE.md` 로 남는다. 에러가 안 나므로 더 나쁘다.
  설치 스크립트를 카파시 블록에 결합시키는 대신 삽입 위치로 푼다.
- **`install_agent_rules.py` 가 `AGENTS.md` 줄 수를 보고한다** (`--dry-run` 은 예상치, 실제
  실행은 결과치). 모델이 손으로 세면 마커 블록이 빠져 어긋나기 때문이다. **200줄 초과는 실패가
  아니다** — 종료 코드는 그대로고 설치는 계속된다.
- **200줄은 목표이지 상한이 아님을 문서에 못 박았다.** `CLAUDE.md`/`AGENTS.md` 는 길어도
  전부 로드된다. 잘리는 200줄/25KB 상한은 auto-memory `MEMORY.md` 전용이다
  (<https://code.claude.com/docs/en/memory>). 그래서 truncate 는 구현하지 않는다.
- **사용자가 "다듬지 말고 그대로 옮겨줘" 라고 명시하면 Step 0.5 를 통째로 건너뛴다.**
  사용자 지시가 스킬 절차보다 우선한다. 이때도 설치 보고에는 줄 수가 남아 나중에 다듬을 근거가 된다.
- 재작성 규칙의 정본은 새 `references/claude_md_rewrite.md` 에 두고 `SKILL.md` 는 가리키기만 한다
  (205 → 294줄). eval 4건(7~10)을 추가했다 — 카파시 prepend / skip, 승인 전 파일 0건,
  포인터 구조 재실행 시 대상이 `AGENTS.md` 인지.

게이트·`--dry-run` 승인·`conflict_policy.md`·`.mdc` 생성·커밋 금지는 바뀌지 않았다.

개발자용 사용 가이드 [`docs/guide/project-conventions.md`](./docs/guide/project-conventions.md) 를 신설했다 — 플러그인 전체(스킬 2 + 훅 1)를
mermaid 도식 6개로 설명하고, 예시는 이 저장소에 실제로 설치된 파일을 인용한다.
문서 추가이므로 버전은 올리지 않는다.

## 1.5.0

`git-branch-workflow` 규칙이 **`main` 에서 바로 분기해 `main` 으로 되돌려 머지**하고 있었다.
에이전트가 릴리스 브랜치를 직접 움직인다는 뜻이고, 사람이 릴리스 시점을 고를 여지가 없었다.
`dev` 를 에이전트가 다루는 최상단으로 두고 `main` 은 사람에게 남긴다.

### 변경 — `project-conventions` 1.2.0 → 1.3.0

- **작업 기점이 `dev` 로 바뀌었다** (규칙 1절). `main` 에 있으면 `dev` 로 이동한 뒤 분기하고,
  `dev` 가 없으면 `git switch -c dev <main>` 으로 **묻지 않고 만든다.** dev 의 존재는 규칙의
  전제이지 사용자에게 확인받을 선택지가 아니다.
- **`main` 머지를 금지했다** (5절). 작업 브랜치는 `dev` 로만 `--no-ff` 머지하고, `main` 체크아웃
  후의 머지·리베이스·푸시·태그를 에이전트가 수행하지 않는다. `dev` → `main` 은 사람이 직접 한다.
- **3절 "이미 다른 브랜치에 있을 때" 를 신설했다.** `main` 도 `dev` 도 아닌 브랜치에서는
  `git log --oneline dev..HEAD` 로 하던 일을 확인한 뒤 **이어서 계속**할지 **`dev` 로 머지하고 새
  브랜치**를 팔지 에이전트가 스스로 정한다. 되묻지 않는 대신 판단 근거를 한 줄로 밝힌다 —
  기준을 문서에 적어 두고도 매번 묻는 것은 결정을 떠넘기는 것이다.
  미커밋 변경의 커밋 승인을 못 받았으면 **"이어서 계속"으로 고정**한다. 브랜치 정리가 커밋 게이트를
  우회하는 뒷문이 되면 안 되기 때문이다.
- **6절 스킬 예외에 `main` 금지의 유일한 구멍을 명시했다** — 사용자가 릴리스 스킬
  (`/release-workflow:main-branch-merge` 등)을 **직접 호출한** 경우. 사람이 그 시점을 고른 것이므로
  5절의 "사람이 직접"에 해당한다. 에이전트가 스스로 그 스킬을 불러 `main` 에 머지하는 것은 금지다.
  이 문장이 없으면 "어떤 경우에도 금지"와 릴리스 자동화가 정면으로 충돌한다.
- 커밋 게이트가 3절 → **4절**로 밀렸다. `--pre-commit-check` 를 설명하는 `SKILL.md` 두 곳과
  eval 4 의 절 번호를 함께 고쳤다.
- `.mdc` 프론트매터 `description` 을 새 동작으로 교체했다 (`install_agent_rules.py` 의
  `RULES[…]["mdc_description"]`). `--sync-mdc` 는 **기존 프론트매터를 보존**하므로 설치된
  프로젝트에서는 이 한 줄이 자동으로 갱신되지 않는다 — 이 저장소 사본은 손으로 맞췄다.

dev 브랜치명은 `dev` 리터럴로 고정했다. `{{DEV_BRANCH}}` 플레이스홀더와 `--dev-branch` 인자를
추가하는 안도 있었지만, `{{MAIN_BRANCH}}` 와 달리 dev 는 **이 규칙이 도입하는 브랜치**여서
탐지 대상이 아니다 — 없으면 만들 뿐이다. `develop` 을 쓰는 프로젝트는 설치 후 `.md` 를 고치고
`--sync-mdc` 로 사본을 맞춘다.

이 저장소 자신의 `.claude/rules/git-branch-workflow.md` 와 `.cursor/rules/*.mdc` 도 같이 갱신했고,
`dev` 브랜치를 만들었다.

## 1.4.0

1.3.0 의 codegraph 검색 규칙이 **서브에이전트에는 닿지 않고 있었다.** 규칙이 메인 세션에 도달하는
경로는 프로젝트 지시로 로드되는 `.claude/rules/codegraph-search.md` 와 codegraph 가 제공하는
`UserPromptSubmit` 훅 둘인데, 서브에이전트는 **사용자 프롬프트로 시작하지 않으므로** 후자가
구조적으로 발화할 수 없고 전자의 상속도 보장되지 않는다. 그래서 메인 세션은 codegraph 를 쓰는데
서브에이전트만 grep 부터 잡았다.

문서로 타이르는 대신 **강제**했다 — "정규식·스크립트로 시행 가능한 제약은 자동화한다"는 이 저장소
원칙 그대로다.

### 추가

- **`project-conventions/hooks/codegraph_subagent_guard.py`** — `PreToolUse` 훅(matcher
  `Agent|Task`). 서브에이전트 디스패치를 가로채 `updatedInput` 으로 프롬프트 끝에 codegraph 검색
  지시를 물리적으로 심는다. 유일하게 반드시 실행되는 지점이 부모 프로세스의 도구 호출이므로
  여기를 잡았고, 결과적으로 **모델의 협조가 필요 없다.** 프롬프트에 이미 `codegraph` 가 있으면
  덧붙이지 않는다 — 멱등성이자 호출자의 명시적 탈출구다.
- **`codegraph-search` 규칙 5절 "서브에이전트에도 적용된다"** — 훅이 없는 환경(Cursor, 플러그인
  미설치)을 위해 손으로 붙일 짧은 인용문을 담았다. 훅이 넣는 블록과 이 인용문은 길이가 다르다.
  훅 쪽은 아무 맥락 없는 서브에이전트가 혼자 이해해야 해서 더 길다 — 사본이 아니므로 바이트
  동일성을 요구하지 않는다.

### 변경

- **`hooks/` 금지가 조건부 허용으로 바뀌었다.** `AGENTS.md` 의 "넣지 않는 것"에서 `hooks/` 와
  `.mcp.json` 이 한 항목으로 묶여 있었는데, 근거는 MCP 재정의 충돌뿐이라 훅까지 같이 막고 있었다.
  분리하고, 플러그인 훅은 **(1) 대상 프로젝트 조건을 스스로 판정해 미충족이면 무출력 (2) 전 구간
  fail-open** 둘을 모두 만족할 때만 허용하도록 다시 썼다. 플러그인 훅은 켜진 모든 프로젝트에서
  발화하므로 이 둘이 곧 "전역 발화해도 안전하다"의 정의다.
- **`validate-marketplace.sh` 가 훅 자산도 검사한다.** 검사 1이 `-path '*.claude-plugin*'` 로만
  JSON 을 훑어 `hooks/hooks.json` 은 파싱 검사조차 받지 않았고, 검사 4의 dangling 스캔도
  `${CLAUDE_PLUGIN_ROOT}/skills/…/scripts/…` 형태만 봤다. 둘 다 넓혔다 — 훅 설정은 깨져도 에러 없이
  등록만 안 되므로, 검사 밖에 두면 훅이 죽은 채 배포된다.

### 구현 중 잡은 것

- **`~/.codegraph` 전역 오탐.** 색인 탐색을 무한정 위로 올리면 홈 디렉토리에서 `codegraph init` 을
  한 번 잘못 실행해 생긴 `~/.codegraph` 하나가 홈 아래 **모든** 프로젝트를 "색인됨"으로 만든다.
  이 개발 환경에 실제로 그런 디렉토리가 있어 첫 구현이 무관한 저장소에서도 주입했다.
  탐색을 **git 저장소 루트와 `$HOME` 에서 멈추도록** 경계를 넣었다. 대가로 바깥 저장소에 색인을 둔
  git 서브저장소는 놓치지만, 그건 조용한 no-op 이고 반대쪽은 전 프로젝트 소음이다.

### 설계상 거부한 것

- **프로젝트 `.claude/settings.json` 에 훅 설치.** `init-agent-rules` 가 훅을 프로젝트마다 심는
  방식도 가능했지만, settings.json 병합 로직과 그 병합을 검사할 항목이 새로 필요하다. 플러그인이
  훅을 들고 다니면 프로젝트에 설치되는 산출물이 하나도 늘지 않는다 — 대신 no-op 판정과 fail-open
  책임이 훅 스스로에게 넘어오고, 그게 위 "구현 중 잡은 것"이 중요해진 이유다.
- **Grep/Glob 호출 자체를 막는 훅.** 규칙 2절이 인정하듯 문자열·설정값 검색은 grep 이 맞다.
  전부 막으면 정당한 검색까지 깨지고, 세션당 첫 호출만 막는 식의 상태 관리는 서브에이전트가
  부모의 session_id 를 공유해 성립하지 않는다.
- **훅 블록과 규칙 본문의 바이트 동일 검사.** 둘은 독자가 다르다(서브에이전트 vs 사람). 사본이
  아닌 것에 사본 검사를 걸면 의도적 차이를 고칠 때마다 검사가 실패한다.

## 1.3.0

`project-conventions` 에 두 번째 규칙 — **코드 검색은 codegraph 로** — 를 넣었다. 규칙이 하나에서
둘이 되면서 스킬의 하드코딩 구조가 드러났다. `RULE_NAME = "git-branch-workflow"` 상수가 설치·검사
스크립트 양쪽에 박혀 있었고 규칙 목록도 루프도 없었다. 규칙 테이블 + 순회 구조로 바꿨다.

### 추가

- **`codegraph-search` 규칙** — 심볼·호출 관계를 찾을 때 grep 대신 codegraph 를 먼저 쓰고,
  **호출할 수 없으면 경고 한 줄을 띄운 뒤 grep·Glob 으로 폴백**한다. 멈추지 않는 이유는 검색이
  대개 더 큰 작업의 중간 단계라서이고, 그렇다고 조용히 넘어가면 검색 품질이 떨어진 걸 사용자가
  모르기 때문이다. 색인 생성(`codegraph init`)은 제안만 하고 승인 없이 실행하지 않는다.
- **`--codegraph-rule {auto,on,off}`** — `auto` 는 프로젝트 루트의 `.codegraph/` 존재로 판정한다.
  색인 없는 프로젝트에 이 규칙을 넣으면 매 검색마다 쓸 수 없는 도구를 시도하고 경고를 띄우므로
  규칙이 소음이 된다.

### 변경

- **규칙 1개 → N개 구조.** `install_agent_rules.py` 와 `check_agent_rules.py` 가 규칙 테이블을
  순회한다. `AGENTS.md` 마커 블록은 규칙마다 한 쌍이고, `--sync-mdc` 는 설치된 모든 규칙을
  미러링한다. 마커 문자열 형식(`<!-- >>> agent-rules: {name} >>> -->`)은 그대로 두었다 —
  기존 설치본의 블록이 그대로 매칭돼야 재실행이 멱등하다.
- **검사 4·5·6 이 규칙별로 반복된다.** 어떤 규칙이 "설치돼 있다"는 판정은 `.md`·`.mdc`·마커 블록
  셋 중 하나라도 있으면 참이고, 그때부터 셋 다 정합해야 한다 — 반쪽 설치를 조용한 통과로 만들지
  않으려는 것이다. 셋 다 없는 선택 규칙은 건너뛴다. 색인이 없어 codegraph 규칙을 안 쓰는 프로젝트는
  정상 상태이지 갈라짐이 아니다.
- 선택되지 않은 규칙은 **건너뛸 뿐 지우지 않는다.** 색인을 잠시 지운 상태에서 재설치했다는 이유로
  쓰던 규칙이 사라지면 안 된다. 규칙 제거는 수동이다.

### 설계상 거부한 것

- **규칙 카탈로그 (재확인).** 1.2.0 에서 거부한 그대로다. 규칙이 둘이 됐어도 사용자가 고르는 메뉴는
  만들지 않았다 — codegraph 규칙이 필요한지는 `.codegraph/` 존재 여부가 이미 답하고 있으므로,
  물어보는 건 사용자에게 같은 정보를 다시 입력시키는 것이다. `--codegraph-rule on|off` 는 그 판정을
  뒤집는 탈출구이지 선택 메뉴가 아니다.

## 1.2.1

`project-conventions` 를 이 저장소 자신에게 적용했다. 첫 사용에서 구멍이 하나 드러났다.

규칙 파일은 플러그인 템플릿에서 렌더되는데, 검사 스크립트가 비교하는 대상은 템플릿이 아니라
`.claude/rules/` 의 `.md` 원본이다. 그래서 프로젝트 고유 규칙을 `.md` 에 추가하면 검사는
통과하지만, 다음 전체 재설치가 그 수정을 템플릿 내용으로 덮어썼다. 규칙을 커스터마이즈한
프로젝트는 재설치를 할 수 없는 셈이었다.

### 추가

- **`--sync-mdc`** — `.cursor/rules/*.mdc` 를 템플릿이 아니라 **현재 `.md` 본문**으로 다시
  미러링한다. `CLAUDE.md`·`AGENTS.md`·`.md` 원본은 건드리지 않는다. 이제 규칙을 고치는 절차가
  "`.md` 를 고치고 `--sync-mdc`" 로 정리되고, 이것이 검사 스크립트의 비교 기준과도 일치한다.
  기존 `.mdc` 의 프론트매터는 보존한다.

### 변경

- **이 저장소가 `AGENTS.md` 를 단일 소스로 쓴다.** `CLAUDE.md` 본문을 `AGENTS.md` 로 옮기고
  (`git mv` 로 rename 히스토리 보존) `CLAUDE.md` 는 `@AGENTS.md` 포인터만 남겼다.
  손으로 미러링하던 `.cursor/rules/git-branch-workflow.mdc` 는 이제 생성물이다.
- `.claude/rules/git-branch-workflow.md` 의 저장소 고유 항목 3곳(브랜치명 예시,
  "기존 관례" 단서, `/release-workflow:main-branch-merge` 예외 조항)은 템플릿에서 일반화되며
  빠졌던 것을 복원하고, 재설치 시 사라진다는 주의를 규칙 안에 적어 두었다.

## 1.2.0

Claude 와 Cursor 를 번갈아 쓸 때 같은 규칙을 두 벌 관리하게 되는 문제를 플러그인으로 옮겼다.
이 저장소 자신이 그 문제의 표본이었다 — `.claude/rules/git-branch-workflow.md` 와
`.cursor/rules/git-branch-workflow.mdc` 를 손으로 미러링하고 있었고, 갈라져도 에러가 나지 않아
검출할 방법이 없었다. 프로젝트를 새로 열 때마다 이 세트를 다시 만드는 것도 반복 작업이었다.

해법은 **`AGENTS.md` 를 단일 소스로 삼는 것**이다. `CLAUDE.md` 가 `AGENTS.md` 를 가리키기만
하면 두 파일이 갈라질 여지 자체가 없어진다. 갈라질 수 있는 건 생성물인 `.mdc` 사본 하나로
좁혀지고, 그 하나는 바이트 비교로 확실히 잡을 수 있다 — 검출 불가능한 문제를 검출 가능한
문제로 바꾸는 교환이다.

### 추가

- **`project-conventions`** (2 스킬) — `init-agent-rules`, `check-agent-rules`.
  `init-agent-rules` 는 `CLAUDE.md` 본문을 `AGENTS.md` 로 이관하고(`git mv` 로 rename 히스토리
  보존), `CLAUDE.md` 를 `@AGENTS.md` 포인터로 재작성한 뒤, git 브랜치 워크플로 규칙을
  `.claude/rules/` 와 `.cursor/rules/` 양쪽에 동일 본문으로 설치한다.
  `check-agent-rules` 는 그 구조가 유지되는지 6개 항목으로 검사한다.
- `scripts/install_agent_rules.py` — 이관·렌더·마커 블록 삽입을 결정적으로 수행한다.
  모델이 파일을 직접 쓰지 않는 이유는 `.mdc` 사본이 `.md` 원본과 **바이트 단위로** 같아야
  하기 때문이다. 손으로 옮겨 쓰면 공백 하나로 어긋나는데, 그게 이 플러그인이 막으려는 실패다.
  재실행 시 마커 블록 구간만 교체하므로 멱등하다.
- `scripts/check_agent_rules.py` — 6개 검사. 핵심은 5번(`.mdc` 본문 == `.md` 본문)이고,
  나머지는 5번이 의미를 갖는 구조를 지킨다. exit 1 이므로 pre-commit 훅에 걸 수 있다.

### 설계상 거부한 것

- **자동 병합.** `AGENTS.md` 가 이미 있으면 중단하고 사용자에게 선택을 넘긴다. 어느 쪽이
  최신인지는 파일 내용만으로 판정할 수 없고, 잘못 합친 규칙은 없는 규칙보다 나쁘다.
- **`CLAUDE.md` 뼈대 생성.** `CLAUDE.md` 가 없으면 실행을 거부하고 `/init` 을 안내한다.
  프로젝트 지시를 추측으로 채우면 그 추측이 이후 모든 세션의 전제가 된다.
- **규칙 카탈로그.** 지금 필요한 건 git 워크플로 하나다. 선택지가 1개인 메뉴를 만들지 않는다.

### 변경

- `README.md` 플러그인 표에 `product-planning` 을 추가했다. 1.1.0 에서 누락됐던 것으로,
  `validate-marketplace.sh` 가 README 를 보지 않아 검출되지 않았다.

## 1.1.0

제품 기획 계열 플러그인을 추가했다. 노션 페이지
[Mastering PRDs in Product Management](https://app.notion.com/p/3ac09f96fe5281979f9dca1cba4a589a)
(원문: Medium / khutumadesewa) 이 정의하는 10개 섹션·6단계 작성법·4가지 흔한 실수를 계약으로 삼는다.

### 추가

- **`product-planning`** (1 스킬) — `create-prd`.
  노션 문서·회의록을 PRD 10개 섹션으로 정규화하고, 모든 기능 요구사항에 Given-When-Then
  수용기준을 도출한다. 원문 Step 6("PRD는 혼자 작성하는 것이 아니다")을
  **디자인·엔지니어링·QA 리뷰어 서브에이전트 3개 병렬 기동**으로 구현했다 — 생성자와 검증자를
  분리해야 자기평가 편향이 걸리지 않으므로, 원문의 요구와 저장소 규약이 같은 장치로 수렴한다.
- `scripts/prd_slug.py` — 기능명 → 결정적 경로 slug.
  `release-plan` 의 `slugify.py` 는 비-ASCII 를 전부 버려 순수 한글 입력이 `untitled` 이 된다.
  PRD 기능명은 한글이 기본이라 그대로 쓰면 모든 PRD가 `docs/plan/PRD-untitled.md` 하나로
  충돌한다(`결제 API 연동` 과 `인증 API 개편` 처럼 부분 ASCII 도 둘 다 `api` 로 붕괴).
  알파뉴메릭이 유실된 경우에만 원본 이름의 결정적 해시를 덧붙여 구분한다. 두 스크립트는
  용도가 달라 통합하지 않는다.
- `scripts/validate_prd.py` — 10개 섹션 실재, 유저스토리 형식, 모든 `FR-n` 의 수용기준 참조,
  Given-When-Then 키워드, `[제안]` 수치의 근거 실재, 스텁 표현 부재를 검사하는 차단 게이트.

### 변경

- **`scripts/validate-marketplace.sh` 가 플러그인 목록을 `marketplace.json` 에서 읽는다.**
  검사 4·5 가 플러그인 이름 4개를 하드코딩하고 있어, 신규 플러그인은 네임스페이스 검사와
  스크립트 경로 검사를 *실패하지 않고 아예 건너뛰었다* — 미수행이 통과처럼 보였다.
- **검사 4 의 dangling 참조 검출을 수정했다.** 이전 구현은 "찾은 참조"만 출력한 뒤 그것의 존재를
  다시 확인해 항상 통과했다. 어느 플러그인에도 없는 스크립트 참조가 검출되지 않았다.
  스킬 디렉토리 패턴도 `[a-z-]+` → `[a-z0-9-]+` 로 넓혔다.

## 1.0.0

첫 릴리즈. [`kbk109-dev/ClaudeCodeSkills`](https://github.com/kbk109-dev/ClaudeCodeSkills)
v1.9.1 의 스킬 14개를 플러그인 마켓플레이스로 재구성했다. 이후 유지보수는 이 저장소에서 한다.

### 추가

- **`expo-app-kit`** (4 스킬) — `admob-plan`, `admob-impl`, `admob-impl-harness`, `ota-hotfix`
- **`firebase-observability`** (4 스킬) — `firebase-analytics-plan|impl`,
  `firebase-crashlytics-plan|impl`
- **`release-workflow`** (4 스킬) — `release-plan`, `release-impl`, `fix-plan-impl`,
  `main-branch-merge`
- **`harness-devkit`** (2 스킬) — `harness-dev`, `dev-monitor`
- `scripts/validate-marketplace.sh` — 매니페스트·스크립트 경로·네임스페이스 정합성 검사
- `docs/harness-engineering/` — 배경 문서 2편

### 변경 (이관에 따른 것)

- **스크립트 경로를 `${CLAUDE_PLUGIN_ROOT}` 기준으로 하드닝** (91건).
  이전에는 `scripts/x.py`, `skills/release-impl/scripts/x.py`, `{skill_root}/scripts/x.py`
  세 형태가 섞여 있었고 셋 다 cwd 에 의존해 사용자 프로젝트에서 경로가 깨졌다.
  이제 전부 `${CLAUDE_PLUGIN_ROOT}/skills/<스킬>/scripts/x.py` 다.
- **스킬 간 호출을 네임스페이스화** (89건). 플러그인 스킬은 bare 이름으로 호출되지 않으므로
  `/release-plan` → `/release-workflow:release-plan`,
  `/dev-monitor` → `/harness-devkit:dev-monitor` 형태로 바꿨다.
  파일 경로 안의 같은 문자열(`docs/skills/release-impl/` 등 134건)은 보존했다.
- `admob-impl-harness.skill` 번들 제거. 같은 스킬의 오래된 zip 사본이었고(내부 SKILL.md 10578B
  vs 실제 10862B), 플러그인은 loose 파일을 로드하므로 중복이면서 원본과 어긋나 있었다.

### 제외한 것

- **`test-*` 16개** — `oh-my-connect-cowork-url` 프로젝트 루트의 `agents/N_*.md` 와
  `data/{date}_vN/` 에 직접 의존해 다른 환경에서 동작하지 않는다. 해당 프로젝트에 남긴다.
- **`brand-application`, `decision-council`** — ClaudeCodeSkills 에 없는 외부 유래 스킬.
  출처가 불명확한 상태로 MIT 재배포하지 않는다.
