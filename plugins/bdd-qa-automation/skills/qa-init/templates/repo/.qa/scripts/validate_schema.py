#!/usr/bin/env python3
"""JSON 산출물을 스키마로 검증한다 — 단계 전이 전에 Orchestrator 가 부른다.

사용: python3 -B .qa/scripts/validate_schema.py <스키마 이름|경로> <json 파일>
  이름은 schemas/<이름>.schema.json 으로 해석한다. 위반이 있으면 exit 1.

표준 라이브러리만 쓰는 JSON Schema 부분집합이다: type · enum · const · required · properties ·
additionalProperties(false 만) · items · minItems · pattern · minimum. 모든 스키마가
`schema_version` 을 required 로 둬서 형식이 바뀐 산출물을 조용히 읽지 않게 한다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

_TYPES = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
    "null": lambda v: v is None,
}


def validate(value, schema: dict, path: str = "$") -> list[str]:
    errs: list[str] = []
    t = schema.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(_TYPES[x](value) for x in types):
            return [f"{path}: 타입이 {'|'.join(types)} 이어야 한다 (실제 {type(value).__name__})"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: {schema['const']!r} 이어야 한다 (실제 {value!r})")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {schema['enum']} 중 하나여야 한다 (실제 {value!r})")
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        errs.append(f"{path}: 패턴 {schema['pattern']} 과 맞지 않는다 ({value!r})")
    if "minimum" in schema and isinstance(value, (int, float)) and value < schema["minimum"]:
        errs.append(f"{path}: {schema['minimum']} 이상이어야 한다 (실제 {value})")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errs.append(f"{path}: 필수 키 '{key}' 가 없다")
        props = schema.get("properties", {})
        for key, sub in props.items():
            if key in value:
                errs += validate(value[key], sub, f"{path}.{key}")
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    errs.append(f"{path}: 알 수 없는 키 '{key}'")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path}: 항목이 {schema['minItems']}개 이상이어야 한다")
        if "items" in schema:
            for i, item in enumerate(value):
                errs += validate(item, schema["items"], f"{path}[{i}]")
    return errs


def resolve_schema(name: str) -> Path:
    p = Path(name)
    if p.suffix == ".json" and p.is_file():
        return p
    return Path(__file__).resolve().parent / "schemas" / f"{name}.schema.json"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.split("\n\n")[0], file=sys.stderr)
        return 2
    schema_path = resolve_schema(argv[0])
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"읽기 실패: {exc}", file=sys.stderr)
        return 2
    errs = validate(data, schema)
    for e in errs:
        print(e)
    if errs:
        print(f"검증 실패 {len(errs)}건 — {argv[1]}")
        return 1
    print(f"OK — {argv[1]} ({schema_path.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
