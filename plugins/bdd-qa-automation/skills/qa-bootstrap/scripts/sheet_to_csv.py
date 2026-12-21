#!/usr/bin/env python3
"""TC 시트(.csv/.xlsx)를 읽어 열 이름과 견본을 보여 주거나 UTF-8 CSV 로 바꾼다. 표준 라이브러리만 쓴다.

사용:
  python3 -B sheet_to_csv.py headers <파일> [--sheet 이름]   # {"headers": [...], "samples": [[...], ...], "rows": N}
  python3 -B sheet_to_csv.py convert <파일> <out.csv> [--sheet 이름]

시트의 열 이름은 서비스마다 다르다. headers 의 결과로 qa-bootstrap 이 열 매핑을 사용자에게 확인받는다.
.xlsx 는 값만 읽는다 (수식 결과 캐시·병합 셀 해제 없음). Google Sheets 는 CSV/XLSX 로 내려받아 경로만 준다.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)  # type: ignore[union-attr]
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(path: Path, sheet: str | None) -> list[list[str]]:
    with zipfile.ZipFile(path) as z:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")) for si in root.findall("m:si", NS)]
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        sheets = wb.find("m:sheets", NS)
        chosen = None
        for s in sheets:  # type: ignore[union-attr]
            if sheet is None or s.get("name") == sheet:
                chosen = s
                break
        if chosen is None:
            raise ValueError(f"시트를 찾지 못했다: {sheet}")
        target = rels[chosen.get(f"{{{NS['r']}}}id")]
        part = ("xl/" + target) if not target.startswith("/") else target.lstrip("/")
        rows: list[list[str]] = []
        for row in ET.fromstring(z.read(part)).iter(f"{{{NS['m']}}}row"):
            cells: dict[int, str] = {}
            for c in row.findall("m:c", NS):
                t, v = c.get("t"), c.find("m:v", NS)
                if t == "s" and v is not None:
                    val = shared[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
                else:
                    val = v.text if v is not None and v.text is not None else ""
                cells[col_index(c.get("r"))] = val
            if cells:
                rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
    return rows


def read_rows(path: Path, sheet: str | None) -> list[list[str]]:
    if path.suffix.lower() == ".xlsx":
        rows = read_xlsx(path, sheet)
    else:
        text = path.read_text(encoding="utf-8-sig")
        rows = list(csv.reader(io.StringIO(text)))
    width = max((len(r) for r in rows), default=0)
    return [r + [""] * (width - len(r)) for r in rows if any(c.strip() for c in r)]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("headers")
    h.add_argument("file")
    h.add_argument("--sheet")
    c = sub.add_parser("convert")
    c.add_argument("file")
    c.add_argument("out")
    c.add_argument("--sheet")
    args = ap.parse_args(argv)
    try:
        rows = read_rows(Path(args.file), args.sheet)
    except (OSError, ValueError, zipfile.BadZipFile, KeyError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2
    if not rows:
        print(json.dumps({"error": "빈 시트"}, ensure_ascii=False))
        return 2
    if args.cmd == "headers":
        print(json.dumps({"headers": rows[0], "samples": rows[1:4], "rows": len(rows) - 1}, ensure_ascii=False, indent=2))
    else:
        with open(args.out, "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh).writerows(rows)
        print(json.dumps({"out": args.out, "rows": len(rows) - 1}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
