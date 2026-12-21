# requirements.json 스키마 요약

정본은 `.qa/scripts/schemas/requirements.schema.json` 이다 (Gate 와 같은 검증기가 쓴다).

| 키 | 필수 | 타입 |
|---|---|---|
| `schema_version` | 예 | 정수 1 |
| `source` | 아니오 | 문자열 — 입력 문서 경로 |
| `requirements[]` | 예 | 객체 목록 |
| `requirements[].id` | 예 | 문자열 `REQ-<숫자>` |
| `requirements[].title` | 예 | 문자열 |
| `requirements[].source` | 아니오 | 문자열 — 출처 위치 (`파일#절`) |
| `requirements[].platforms` | 아니오 | `android`·`ios`·`web`·`sdk` 중 |
| `open_questions[]` | 예 (비어도 됨) | `{requirement, question}` |
