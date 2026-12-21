---
name: failure-triage
description: "Rules for the triage-analyst subagent: classify fingerprinted regression failures into flaky, product-defect, locator-drift, env and write triage.json with hypothesis, evidence and confidence; RCA drafts only conditionally. Preloaded by that subagent only. Trigger: 'triage.json', 'locator drift', 'fingerprint'."
---

# failure-triage — 실패 묶음을 분류한다

triage-analyst 서브에이전트가 시작할 때 주입되는 규칙이다. 입력은 `fingerprint.py` 가 같은 원인으로 묶은
실패(`reports/<run-id>/fingerprints.json`)이고, 출력은 `triage/<run-id>/triage.json` 이다.
**분류하고 근거를 남기는 것까지가 일이다.** 코드를 고치거나 이슈를 만들지 않는다 — 고치기는 healer,
등록은 `dispatch.py` 가 한다.

## 도구

```
P="${CLAUDE_PLUGIN_ROOT}/skills/failure-triage/scripts/triage_prep.py"
python3 -B "$P" bundle --run-dir reports/<run-id> --fingerprint <fp>   # 묶음의 아티팩트 경로·로그 목록
python3 -B "$P" repeats --run-id <run-id> --fingerprint <fp>           # 이전 run 에서 이 지문이 나온 횟수
python3 -B "$P" rca-needed --triage triage/<run-id>/triage.json [--release]
```

## 분류 4종 (+ unknown)

| category | 판단 기준 | 다음 |
|---|---|---|
| `locator-drift` | 요소를 못 찾는다(`no such element`·`NoSuchElement`). **같은 화면의 다른 요소는 찾았고**, 화면에는 대체 요소가 있다 | healer |
| `product-defect` | 요소는 있는데 값·상태·동작이 기대와 다르다 (단언 실패, 잘못된 화면으로 이동, 오류 표시) | dispatch → 이슈 |
| `flaky` | 타임아웃·`stale element`·간헐적. 같은 시나리오가 반복 실행에서 통과한 적이 있다 | 재실행 |
| `env` | 세션 생성 실패·기기/드라이버 연결·네트워크·서버 5xx. 앱 화면까지 가지도 못했다 | 재실행 후 반복 시 dispatch |
| `unknown` | 위 중 어느 것인지 근거가 모자라다 | dispatch (Task) — 사람이 본다 |

구분이 어려운 쌍: **locator-drift 대 product-defect.** 요소가 *없는* 것이 UI 개편이면 drift, 기능이
*사라진* 것이면 결함이다. 화면 스크린샷·page source 에 같은 역할의 요소(이름만 바뀐 버튼)가 있으면 drift,
기능 자체가 없으면 결함이다. 확신이 없으면 `confidence: low` 로 쓰고, 근거가 정말 없으면 `unknown` 이다 —
**근거 없이 locator-drift 로 분류해 healer 에게 넘기면 healer 가 단언을 건드릴 위험이 커진다.**

## triage.json

```json
{
  "schema_version": 1, "run_id": "20261221T053026Z",
  "groups": [
    {"fingerprint": "a1b2c3d4e5f6", "category": "locator-drift", "confidence": "high",
     "hypothesis": "로그인 버튼의 data-testid 가 login-submit → login-btn 으로 바뀌었다",
     "evidence": ["screenshot: 버튼이 보인다", "page-source.xml 에 data-testid=\"login-btn\" 이 있다"],
     "rca": null,
     "suggested_action": "src/pages/web/login.ts 의 submit locator 를 교체한다"}
  ]
}
```

- 묶음(지문)마다 정확히 하나의 항목. 모든 항목에 `hypothesis`·`evidence[]`·`confidence` 가 있다.
- `evidence` 는 **읽은 아티팩트의 사실**이다 ("page source 에 X 가 있다"). 추론은 `hypothesis` 에 쓴다.
- 검증: `python3 -B .qa/scripts/validate_schema.py triage triage/<run-id>/triage.json`.

## 재현은 증거 수집이다

모바일 실패는 appium-mcp 로 같은 화면을 열어 요소가 정말 없는지, 이름만 바뀌었는지 직접 확인할 수 있다
(`appium_get_page_source`·`generate_locators`). 확인한 사실은 `evidence` 에 적는다. 재현이 되지 않으면
그 사실도 적고 `flaky` 나 `env` 후보로 둔다.

## RCA 는 조건부다

모든 실패에 쓰지 않는다. `rca-needed` 가 `needed` 로 돌려준 지문에만 `triage/<run-id>/rca/<fp>.md` 를
쓰고 `triage.json` 의 `rca` 에 경로를 적는다 — 이전 run 에서 `rca_repeat_min` 번 이상 반복됐거나,
릴리스 회귀(`--release`)의 `product-defect` 일 때다. 형식은 `references/rca_template.md`. 그 밖의 묶음은
`rca: null`.

## 하지 않는 것

- 같은 실패를 코드를 고쳐서 "통과시키는" 제안을 하지 않는다 — 제품이 틀렸으면 제품 결함이다.
- 이슈를 만들거나 알림을 보내지 않는다 (`dispatch.py` 몫).
