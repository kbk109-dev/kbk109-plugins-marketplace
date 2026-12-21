# Gate 를 필수 체크로 만들기

Gate 가 반려해도 머지가 막히지 않으면 판정은 장식이다. 아래를 한 번 설정한다.

## GitHub

1. 저장소 **Settings → Branches → Branch protection rules → Add rule**, 대상 브랜치는 기본 브랜치.
2. **Require status checks to pass before merging** 을 켜고 `gate` 를 선택한다
   (`.github/workflows/gate.yml` 의 잡 이름). 한 번이라도 실행돼야 목록에 뜬다.
3. **Require branches to be up to date before merging** 을 켠다.
4. **Do not allow bypassing the above settings** 를 켠다. 관리자 우회가 열려 있으면 Gate 를
   건너뛴 머지가 생긴다.

## 에이전트 브랜치 이름

에이전트가 만드는 브랜치는 `qa/<agent>/<주제>` 이다 (예: `qa/healer/login`). 한 PR 에 두 에이전트의
산출물이 함께 실리는 경우는 이름이 정해져 있다 — 시나리오 PR(spec-analyst + scenario-author)은
`qa/features/<주제>`, 코드 PR(screen-explorer + automation-engineer)은 `qa/build/<주제>`.
CI 는 이름에서 에이전트를 읽어 쓰기 범위(G5)를 대조한다. 이 이름이 아니면 G5 는 돌지 않는다.

## 사람이 PR 을 직접 올릴 때

`src/support/`·`config/`·`prd/`·`qa.config.json`·`.qa/`·`.claude/` 는 사람만 고치는 경로다.
이 경로를 바꾸는 PR 은 `gate` 의 G1·G2·G3·G6·G7 만 돌고, 리뷰어가 기준선 변경임을 확인한다.
