# 복구 규칙 상세

## 대응 판단

실패한 요소와 현재 화면의 후보를 이 순서로 비교한다. 두 가지 이상이 맞고 **후보가 하나**여야 같은 요소로 본다.

1. 접근성 이름·`data-testid` 의 의미 (`login-submit` ↔ `login-btn`)
2. 표시 문구 (번역·문구 변경이 없을 때)
3. 같은 부모 아래 위치와 순서
4. 역할(버튼·입력·목록 항목)

후보 하나가 위 중 하나만 맞으면 근거가 부족하다 — 고치지 않는다.

## 고칠 수 있는 것

- 선택자 문자열 (`data-testid` 값, `accessibility id`, `resource-id`, 경로)
- 한 요소를 가리키는 getter 의 선택 전략

## 고칠 수 없는 것

- `expect` 가 든 줄 (G5 가 줄 단위로 대조한다)
- 대기 시간·재시도 횟수 (플레이키를 가리는 우회다)
- `.feature`, step 문장, fixture, `src/support/`, `config/`
- `src/pages/index.ts` registry 의 구조 (한 화면의 구현을 가리키는 항목 변경은 해당 화면 복구에 필요할 때만)

## 검증

고친 뒤 번들의 `then` 대로 Gate 를 돌린다. 이후 Orchestrator 가 해당 시나리오를 `run.py --repeat` 로 다시
실행해 복구를 확인한다 — healer 자신은 합격을 선언하지 않는다.
