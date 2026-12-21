---
name: qa-init
description: "Creates a per-service BDD QA repo (qa.config.json, features/, src/pages/, .qa/scripts/, .mcp.json) for Android/iOS/Web/SDK, installs pinned appium-mcp and the qa_write_guard.py hook; re-run to add a platform or check drift. Trigger: 'qa-init', 'qa.config.json', 'BDD QA 저장소 만들어줘'. Run first — every other entry skill needs qa.config.json."
---

# qa-init — 서비스별 BDD QA 저장소를 만든다

서비스 하나당 QA 저장소 하나를 만든다. 이 스킬이 만든 `qa.config.json` 이 있어야 나머지 진입 스킬
(`qa-bootstrap`·`qa-scenario`·`qa-build`)이 돈다. 파일 설치·appium-mcp 등록·점검은 전부 스크립트가
하고, 이 문서는 사용자에게 무엇을 묻고 결과를 어떻게 보여 줄지만 정한다.

```
S="${CLAUDE_PLUGIN_ROOT}/skills/qa-init/scripts"
python3 -B "$S/init_repo.py" ...          # 파일 설치 (JSON 결과)
python3 -B "$S/install_appium_mcp.py" ... # appium-mcp project scope 등록 (JSON 결과)
python3 -B "$S/check_repo.py" --repo .    # 점검
```

## 1. 모드 고르기

| 상황 | 모드 |
|---|---|
| cwd 에 `qa.config.json` 이 없다 | **신규** |
| 있고, 사용자가 플랫폼을 더하겠다고 한다 | **플랫폼 추가** |
| 있고, "점검"·"어긋났나" 류 요청이다 | **점검** |

신규 모드는 빈 디렉터리나 아직 `qa.config.json` 이 없는 곳에서만 돈다. 이미 파일이 있는 저장소
(`package.json` 등)를 덮어쓰지 않는다 — 스크립트는 기존 파일을 건드리지 않고, 건너뛴 목록을 돌려준다.

## 2. 신규 — 묻는 것 (AskUserQuestion 한 번에)

1. **서비스 이름** — 디렉터리 이름을 기본값으로 제안한다. 설정 파일과 문서의 `{{service}}` 가 된다.
2. **플랫폼 (복수 선택)** — Android · iOS · Web · SDK.
   SDK 는 실행 대상이 아니라 **플래그**다: SDK 샘플 앱을 Android 나 iOS 에서 돌릴 때 켠다.
   SDK 만 고르면 거부한다 (`@sdk` 시나리오는 `@android` 나 `@ios` 도 달아야 한다).
3. **쓰기 범위 훅 설치** — 설치(권장) / 설치 안 함. 에이전트가 자기 범위 밖을 쓰려 하면 도구 호출 전에
   막는다. 설치하면 `.claude/settings.json` 에 한 항목이 병합된다. 안 해도 Gate G5 가 같은 규칙으로
   PR 에서 잡는다 — 훅은 더 일찍 막을 뿐이다.
4. **기존 TC 시트가 있는가** — 있으면 다음 단계로 `/bdd-qa-automation:qa-bootstrap`, 없고 기획서만
   있으면 `/bdd-qa-automation:qa-scenario` 를 안내한다.

## 3. 신규 — 실행

1. `init_repo.py --repo <cwd> --service <이름> --platforms <쉼표> --hook on|off --dry-run` 으로 만들 파일을
   먼저 보여 주고, 사용자가 확인하면 `--dry-run` 없이 다시 실행한다.
2. 모바일 플랫폼이 있으면 `install_appium_mcp.py --repo <cwd>` 를 실행하고 `status` 별로 처리한다.

   | status | 처리 |
   |---|---|
   | `installed` | 등록됨. **project scope 서버는 처음 쓸 때 승인이 필요**하다고 알린다 |
   | `already-project` · `already-connected` | 건너뜀. 어느 scope 인지 알린다 |
   | `conflict` | 같은 이름이 다른 버전으로 있다. AskUserQuestion: 기존 유지 / project scope 에 고정 버전 설치 → `--on-conflict keep\|replace` 로 재실행 |
   | `not-needed` | 웹만 골랐다 |
   | `node-too-old` · `node-missing` · `claude-not-found` · `failed` | **초기화를 멈추지 않는다.** 결과 표에 "미설치"와 `manual_command` 를 남긴다 |

3. `npm install` 을 실행해 의존성을 깐다 (Gate G1·G2·G4 의 전제). 실패하면 그대로 보고하고 계속한다.

## 4. 결과 표 (항상 마지막에 보여 준다)

| 항목 | 값 |
|---|---|
| 저장소 / 서비스 | 경로, 서비스 이름 |
| 플랫폼 | 선택한 것 (SDK 플래그 포함) |
| 만든 파일 | 개수 (건너뛴 기존 파일이 있으면 목록) |
| 쓰기 범위 훅 | 설치 / 미설치 |
| appium-mcp | `status` 와 버전. 미설치면 수동 설치 명령 |
| 다음 단계 | 2절 4번의 안내 + `export QA_BASE_URL` 등 환경 변수 + 아래 "에이전트 권한" |

모바일이면 이 저장소에서 `claude` 를 연 셸에 `ANDROID_HOME` 이 export 돼 있어야 한다 — appium-mcp 는
부모 셸의 환경을 물려받는다.

## 에이전트 권한

서브에이전트는 끝내기 전에 검증 명령(`python3 -B .qa/scripts/…`)을 실행한다. 비대화형 실행이나 승인 프롬프트를
줄이려면 이 저장소의 `.claude/settings.json` `permissions.allow` 에 `Bash(python3 -B .qa/scripts/*)` 를 넣는다.
스크립트는 자동으로 넣지 않는다 — 권한 규칙은 사용자가 정한다. 결과 표의 다음 단계에서 이 한 줄을 안내만 한다.

## 플랫폼 추가 모드

`init_repo.py --repo . --add-platforms ios [--hook on]`. 파일과 `package.json` 스크립트·의존성이 더해지고
`qa.config.json` 의 `platforms` 가 갱신된다. 처음 모바일을 더하는 경우에만 `install_appium_mcp.py` 를
이어서 실행한다.

## 점검 모드

`check_repo.py --repo .` — `.qa/scripts/**`·훅이 정본과 같은 바이트인지(sha256), 플랫폼 파일이 있는지,
훅이 등록됐는지, `.mcp.json` 의 appium-mcp 버전이 `qa.config.json` 과 같은지 본다. 문제마다 고치는
명령이 한 줄로 나온다. 복사본이 어긋난 것은 `init_repo.py --repo . --sync` 로 정본에 맞춘다
(직접 고친 것이 의도였다면 플러그인 정본에 반영하는 것이 먼저다 — 안 그러면 `--sync` 가 되돌린다).

## 하지 않는 것

- `.mcp.json` 을 직접 쓰지 않는다 — `claude mcp add` 가 만든다.
- 사용자 전역 설정(`~/.claude`)을 건드리지 않는다. 훅은 이 저장소의 `.claude/settings.json` 에만 들어간다.
- 서비스 이름·화면·URL 같은 실제 값을 플러그인 쪽 파일에 남기지 않는다.
