#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""100% Read-Only Folder Schema Scanner (.csv / .xlsx / .docx / .hwpx) for hire-role.

100% stdlib, zero outbound data exfiltration (hire-role, executive-desk-template v1.1.0).
Captures (rel_path, size, mtime_ns) before and after scanning and asserts 0 mutations.
Extracts headers and structural metadata only (redacting PII patterns and enforcing
zip-bomb limits).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
MAX_ZIP_ENTRY_BYTES = 50 * 1024 * 1024
MAX_ZIP_COMPRESS_RATIO = 100.0
MAX_CELL_LEN = 80

RRN_RE = re.compile(r"(?<![0-9A-Za-z-])\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\s*[-–]?\s*[1-8]\d{6}(?![0-9A-Za-z])")
MOBILE_RE = re.compile(r"(?<![0-9A-Za-z-])01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}(?![0-9A-Za-z])")
SYNTHETIC_MOBILE_RE = re.compile(r"^010[-.\s]?0000[-.\s]?\d{4}$")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def redact_pii(text: str) -> str:
    s = text.strip()[:MAX_CELL_LEN]
    s = RRN_RE.sub("[REDACTED-PII]", s)
    s = MOBILE_RE.sub(lambda m: m.group(0) if SYNTHETIC_MOBILE_RE.match(m.group(0)) else "[REDACTED-PII]", s)
    s = EMAIL_RE.sub("[REDACTED-PII]", s)
    return s


def _check_zip_info(info: zipfile.ZipInfo) -> None:
    if info.file_size > MAX_ZIP_ENTRY_BYTES:
        raise ValueError(f"ZIP 항목 크기 초과 ({info.filename}: {info.file_size:,}B > 50MB)")
    if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_ZIP_COMPRESS_RATIO:
        raise ValueError(f"ZIP 압축 비율 한도 초과 ({info.filename})")


def snapshot_tree(root: Path) -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        current = Path(dirpath)
        for f in sorted(filenames):
            fp = current / f
            if fp.is_symlink():
                continue
            try:
                st = fp.lstat()
                snap[fp.relative_to(root).as_posix()] = (st.st_size, st.st_mtime_ns)
            except OSError:
                continue
    return snap


def extract_csv_schema(fp: Path) -> dict[str, Any]:
    raw = fp.read_bytes()
    text: str | None = None
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    else:
        for enc in ("utf-8-sig", "utf-8", "cp949"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            text = raw.decode("utf-8", errors="replace")
    reader = csv.reader(io.StringIO(text, newline=""))
    rows = list(reader)
    headers = [redact_pii(h.lstrip("\ufeff")) for h in rows[0]] if rows else []
    if any("[REDACTED-PII]" in h for h in headers):
        headers = [f"col_{i + 1}" for i in range(len(headers))]
    return {"headers": headers, "row_count": max(0, len(rows) - 1)}


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def extract_xlsx_schema(fp: Path) -> dict[str, Any]:
    headers: list[str] = []
    sheet_name = ""
    with zipfile.ZipFile(fp, "r") as zf:
        names = set(zf.namelist())
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_info = zf.getinfo("xl/sharedStrings.xml")
            _check_zip_info(ss_info)
            with zf.open(ss_info, "r") as stream:
                for _ev, elem in ET.iterparse(stream, events=("end",)):
                    if _local_tag(elem.tag) == "si":
                        parts = [t.text or "" for t in elem.iter() if _local_tag(t.tag) == "t"]
                        shared_strings.append("".join(parts).strip()[:MAX_CELL_LEN])
                        elem.clear()

        sheet_candidates = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        if sheet_candidates:
            sheet_name = sheet_candidates[0]
            ws_info = zf.getinfo(sheet_name)
            _check_zip_info(ws_info)
            with zf.open(ws_info, "r") as stream:
                for _ev, elem in ET.iterparse(stream, events=("end",)):
                    if _local_tag(elem.tag) == "row":
                        row_vals: list[str] = []
                        for c in elem:
                            if _local_tag(c.tag) != "c":
                                continue
                            cell_type = c.attrib.get("t", "")
                            val = ""
                            if cell_type == "inlineStr":
                                val = "".join(t.text or "" for t in c.iter() if _local_tag(t.tag) == "t").strip()
                            else:
                                v_el = next((ch for ch in c if _local_tag(ch.tag) == "v"), None)
                                if v_el is not None and v_el.text is not None:
                                    raw_v = v_el.text.strip()
                                    if cell_type == "s" and raw_v.isdigit():
                                        idx = int(raw_v)
                                        val = shared_strings[idx] if 0 <= idx < len(shared_strings) else raw_v
                                    else:
                                        val = raw_v
                            if val:
                                row_vals.append(redact_pii(val))
                        elem.clear()
                        if row_vals:
                            headers = row_vals[:50]
                            if any("[REDACTED-PII]" in h for h in headers):
                                headers = [f"col_{i + 1}" for i in range(len(headers))]
                            break
    return {"sheet": sheet_name, "headers": headers}


def extract_docx_schema(fp: Path) -> dict[str, Any]:
    """Structure & headings summary only — never dumps raw body data rows."""
    paragraph_count = 0
    headings: list[str] = []
    with zipfile.ZipFile(fp, "r") as zf:
        if "word/document.xml" in zf.namelist():
            info = zf.getinfo("word/document.xml")
            _check_zip_info(info)
            with zf.open(info, "r") as stream:
                for _ev, elem in ET.iterparse(stream, events=("end",)):
                    if _local_tag(elem.tag) == "p":
                        txt = "".join(t.text or "" for t in elem.iter() if _local_tag(t.tag) == "t").strip()
                        if txt:
                            paragraph_count += 1
                            is_heading = False
                            for child in elem.iter():
                                if _local_tag(child.tag) == "pStyle":
                                    style_val = ""
                                    for attr_k, attr_v in child.attrib.items():
                                        if _local_tag(attr_k) == "val":
                                            style_val = attr_v.lower()
                                            break
                                    if any(tok in style_val for tok in ("heading", "title", "제목", "개요")):
                                        is_heading = True
                                        break
                            if is_heading and len(headings) < 15:
                                headings.append(redact_pii(txt))
                        elem.clear()
    return {
        "paragraph_count": paragraph_count,
        "heading_count": len(headings),
        "headings": headings,
    }


def extract_hwpx_schema(fp: Path) -> dict[str, Any]:
    """Extract first table header row (`<tr>`) only per table — never dumps body rows."""
    table_headers: list[str] = []
    table_count = 0
    with zipfile.ZipFile(fp, "r") as zf:
        section_files = sorted(
            n for n in zf.namelist() if n.lower().startswith("contents/section") and n.lower().endswith(".xml")
        )
        for sec in section_files[:5]:
            info = zf.getinfo(sec)
            _check_zip_info(info)
            with zf.open(info, "r") as stream:
                for _ev, elem in ET.iterparse(stream, events=("end",)):
                    if _local_tag(elem.tag) == "tbl":
                        table_count += 1
                        first_tr = next((ch for ch in elem if _local_tag(ch.tag) == "tr"), None)
                        if first_tr is not None:
                            for cell in first_tr:
                                if _local_tag(cell.tag) != "tc":
                                    continue
                                cell_txt = "".join(
                                    t.text or "" for t in cell.iter() if _local_tag(t.tag) == "t"
                                ).strip()
                                cleaned = redact_pii(cell_txt)
                                if cleaned and cleaned not in table_headers and len(table_headers) < 20:
                                    table_headers.append(cleaned)
                        elem.clear()
    return {"table_count": table_count, "table_headers": table_headers}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description=(
            "100%% Read-Only Folder Schema Scanner (.csv / .xlsx / .docx / .hwpx) for hire-role "
            "(headers & structure only, PII redacted, 0 mutations)."
        )
    )
    parser.add_argument("target_pos", nargs="?", type=Path, help="Folder to scan read-only.")
    parser.add_argument("-p", "--path", dest="target_opt", type=Path, default=None, help="Folder to scan read-only.")
    parser.add_argument("--max-files", type=int, default=200, help="Max files to inspect (default: 200).")
    args = parser.parse_args()

    target = args.target_opt or args.target_pos
    if target is None:
        print("[FAIL] 스캔할 폴더 경로(--path)를 지정하세요.", file=sys.stderr)
        return 1
    target = target.expanduser().resolve()
    if not target.is_dir():
        print(f"[FAIL] 폴더를 찾을 수 없습니다: {target}", file=sys.stderr)
        return 1

    before_snap = snapshot_tree(target)
    ext_counter: Counter[str] = Counter()
    sample_filenames: list[str] = []
    schemas: list[dict[str, Any]] = []

    rel_paths = sorted(before_snap.keys())
    for rel_posix in rel_paths[: args.max_files]:
        fp = target / rel_posix
        ext = fp.suffix.lower() or "(no-ext)"
        ext_counter[ext] += 1
        if len(sample_filenames) < 30:
            sample_filenames.append(redact_pii(rel_posix))
        try:
            if ext == ".csv":
                schemas.append({"file": redact_pii(rel_posix), "type": "csv", **extract_csv_schema(fp)})
            elif ext == ".xlsx":
                schemas.append({"file": redact_pii(rel_posix), "type": "xlsx", **extract_xlsx_schema(fp)})
            elif ext == ".docx":
                schemas.append({"file": redact_pii(rel_posix), "type": "docx", **extract_docx_schema(fp)})
            elif ext == ".hwpx":
                schemas.append({"file": redact_pii(rel_posix), "type": "hwpx", **extract_hwpx_schema(fp)})
        except Exception as exc:
            schemas.append({"file": redact_pii(rel_posix), "type": ext.lstrip("."), "parse_error": str(exc)})

    after_snap = snapshot_tree(target)
    if before_snap != after_snap:
        print("[FAIL] Read-only integrity assertion failed: files changed during scan.", file=sys.stderr)
        return 1

    output = {
        "status": "ok",
        "scanned_path": str(target),
        "total_files": len(rel_paths),
        "read_only_verified": True,
        "mutations_detected": 0,
        "extension_histogram": dict(sorted(ext_counter.items())),
        "sample_filenames": sample_filenames,
        "schemas": schemas,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
