# {{service}} QA

`bdd-qa-automation` 플러그인이 만든 BDD QA 저장소다. Gherkin 은 사람이 승인하고, 테스트 코드는
에이전트가 쓰고, 합격 판정과 회귀는 `.qa/scripts/` 의 스크립트가 한다.

| 하고 싶은 것 | 명령 (Claude Code) |
|---|---|
| 기획서 → 시나리오 | `/bdd-qa-automation:qa-scenario` |
| 기존 TC 시트 → 시나리오 | `/bdd-qa-automation:qa-bootstrap` |
| 시나리오 승인 → 코드 생성 → Gate | `/bdd-qa-automation:qa-build` |
| 플랫폼 추가·저장소 점검 | `/bdd-qa-automation:qa-init` |

```bash
npm ci
python3 -B .qa/scripts/gate.py --only G3,G6,G7        # Gate 일부만
python3 -B .qa/scripts/run.py --platform web          # 회귀 한 번 (retry 0)
python3 -B .qa/scripts/fingerprint.py --run-dir reports/<run-id>
```

사람만 고치는 경로: `src/support/` `config/` `prd/` `docs/a11y-contract.md` `qa.config.json`
`.qa/` `.claude/` `.mcp.json`. 에이전트별 쓰기 범위는 `.qa/scripts/_scope_rules.py` 가 단일 소스다.
Gate 를 필수 체크로 만드는 법: `docs/branch-protection.md`.
