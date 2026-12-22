#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Lossless UTF-8 BOM CSV Primary-Key Upsert, Column Migration & Standalone Local HTML Dashboard.

100% stdlib, zero outbound data exfiltration (inbox-organizer, executive-desk-template v1.1.0).
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import html
import io
import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

TRUE_TOKENS = {"true", "1", "yes", "y", "예", "o", "서명", "체결", "확정", "서명완료", "완료"}
FALSE_TOKENS = {"false", "0", "no", "n", "아니오", "x", "미서명", "협의", ""}
PURE_INT_RE = re.compile(r"^-?\d+$")
CURRENCY_NUM_RE = re.compile(r"^[+-]?\d+(?:\.0+)?$")
FORMULA_PREFIX_CHARS = ("=", "+", "-", "@", "\t", "\r")


def parse_bool_strict(val: Any, field_name: str) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val if val is not None else "").strip().lower()
    if s in TRUE_TOKENS:
        return True
    if s in FALSE_TOKENS:
        return False
    raise ValueError(
        f"{field_name} 필드에 허용되지 않은 불리언 값이 입력되었습니다: {val!r} "
        f"(허용: true/false, 1/0, yes/no, 예/아니오, 서명/미서명, 확정/협의)"
    )


def parse_int_krw(val: Any, field_name: str) -> int:
    if isinstance(val, bool):
        raise ValueError(f"{field_name} 필드에 불리언 값을 사용할 수 없습니다.")
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        if val.is_integer():
            return int(val)
        raise ValueError(f"{field_name} 값에 정수가 아닌 소수가 포함되었습니다: {val!r}")
    s = str(val if val is not None else "").strip()
    s = re.sub(r"[₩￦,\s]", "", s)
    s = re.sub(r"(?i)krw", "", s)
    s = s.replace("원", "")
    if not s:
        raise ValueError(f"{field_name} 값이 비어 있습니다.")
    if not CURRENCY_NUM_RE.fullmatch(s):
        raise ValueError(f"{field_name} 값이 유효한 정수 금액이 아닙니다: {val!r}")
    if "." in s:
        s = s.split(".", 1)[0]
    return int(s)


def calc_expected_vat(supply_krw: int, vat_exempt: bool) -> int:
    if vat_exempt:
        return 0
    return (supply_krw * 10 + 50) // 100


def allowed_expected_vats(supply_krw: int, vat_exempt: bool) -> set[int]:
    if vat_exempt:
        return {0}
    floor_vat = (supply_krw * 10) // 100
    half_up_vat = (supply_krw * 10 + 50) // 100
    return {floor_vat, half_up_vat}


def sanitize_csv_cell(val: str) -> str:
    """Neutralize Excel/Sheets CSV formula injection while preserving pure numeric values."""
    if not val:
        return ""
    if PURE_INT_RE.fullmatch(val):
        return val
    if val.startswith("'"):
        return val
    stripped = val.lstrip(" \t\r\n")
    if val[0] in FORMULA_PREFIX_CHARS or (stripped and stripped[0] in ("=", "+", "-", "@")):
        return "'" + val
    return val


def decode_csv_bytes(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("CSV 인코딩을 해석할 수 없습니다 (UTF-8 / UTF-16 / CP949 필요).")


def read_csv_rows(csv_path: Path) -> tuple[list[str], list[dict[str, str]]]:
    raw = csv_path.read_bytes()
    text = decode_csv_bytes(raw)

    raw_rows = list(csv.reader(io.StringIO(text, newline="")))
    if not raw_rows:
        return [], []

    fieldnames = [fn.lstrip("\ufeff").strip() for fn in raw_rows[0]]
    if not fieldnames or all(not h for h in fieldnames):
        return [], []
    if any(not h for h in fieldnames):
        raise ValueError(f"CSV 헤더에 빈 컬럼명이 포함되어 있습니다: {fieldnames!r}")

    seen_headers: set[str] = set()
    for h in fieldnames:
        low = h.lower()
        if low in seen_headers:
            raise ValueError(f"중복 CSV 헤더 컬럼명이 감지되었습니다: {h!r}")
        seen_headers.add(low)

    rows: list[dict[str, str]] = []
    expected_len = len(fieldnames)
    for line_no, cells in enumerate(raw_rows[1:], 2):
        if not any(c.strip() for c in cells):
            continue
        if len(cells) > expected_len:
            raise ValueError(
                f"{line_no}행에 헤더({expected_len}열)보다 많은 열({len(cells)}열)이 감지되었습니다. "
                "쉼표(,)가 포함된 셀은 큰따옴표로 감싸야 합니다."
            )
        padded = list(cells) + [""] * (expected_len - len(cells))
        cleaned = {col: val.strip() for col, val in zip(fieldnames, padded)}
        if any(v != "" for v in cleaned.values()):
            rows.append(cleaned)
    return fieldnames, rows


def format_csv_text(fieldnames: list[str], rows: list[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({col: sanitize_csv_cell(str(row.get(col, ""))) for col in fieldnames})
    return buf.getvalue()


def pending_csv_path(csv_path: Path) -> Path:
    return csv_path.parent / f"{csv_path.stem}.pending.csv"


def pending_meta_path(csv_path: Path) -> Path:
    return csv_path.parent / f"{csv_path.stem}.pending.meta.json"


def sha256_file_or_none(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_pending_base_not_diverged(csv_path: Path) -> tuple[bool, str | None, str]:
    pending_path = pending_csv_path(csv_path)
    meta_path = pending_meta_path(csv_path)
    if not meta_path.is_file():
        return (
            False,
            None,
            f"[CONFLICT] 보류 중인 임시 원장({pending_path.name})의 기준 해시 메타데이터({meta_path.name})가 "
            "존재하지 않아 엑셀 편집본 덮어쓰기 위험이 있습니다. 원본 CSV와 임시 원장을 수동 병합한 뒤 "
            f"{pending_path.name} 파일을 정리하고 다시 실행하세요.",
        )
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return (
            False,
            None,
            f"[CONFLICT] 보류 메타데이터({meta_path.name})가 손상되어 안전하게 병합할 수 없습니다. "
            f"원본 CSV와 {pending_path.name}을 수동 확인·병합한 뒤 .pending.* 파일을 삭제하고 다시 실행하세요.",
        )
    if not isinstance(meta, dict) or "base_sha256" not in meta:
        return (
            False,
            None,
            f"[CONFLICT] 보류 메타데이터({meta_path.name})에 base_sha256 기준값이 누락되었습니다. "
            f"원본 CSV와 {pending_path.name}을 수동 병합한 뒤 .pending.* 파일을 삭제하고 다시 실행하세요.",
        )
    recorded_base = meta["base_sha256"]
    if recorded_base is not None and not isinstance(recorded_base, str):
        return (
            False,
            None,
            f"[CONFLICT] 보류 메타데이터({meta_path.name})의 base_sha256 형식이 올바르지 않습니다. "
            f"원본 CSV와 {pending_path.name}을 수동 병합한 뒤 .pending.* 파일을 삭제하고 다시 실행하세요.",
        )
    current_sha = sha256_file_or_none(csv_path)
    if current_sha != recorded_base:
        return (
            False,
            recorded_base,
            f"[CONFLICT] 보류 변경({pending_path.name}) 생성 이후 원본 원장({csv_path.name})이 엑셀 등에서 "
            "직접 수정·저장되었습니다. 엑셀 저장본 유실을 막기 위해 자동 덮어쓰기를 중단합니다. "
            f"두 파일을 수동 대조·병합한 뒤 {pending_path.name} 및 {meta_path.name}을 삭제하고 다시 실행하세요.",
        )
    return True, recorded_base, ""


def _write_pending_meta_atomic(csv_path: Path, base_sha256: str | None) -> Path:
    meta_path = pending_meta_path(csv_path)
    payload = json.dumps({"base_sha256": base_sha256, "main_csv": csv_path.name}, ensure_ascii=False, indent=2) + "\n"
    tmp_meta = csv_path.parent / f".{meta_path.name}.{uuid.uuid4().hex[:8]}.tmp"
    tmp_meta.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(tmp_meta, meta_path)
    return meta_path


def write_csv_atomic(
    csv_path: Path,
    fieldnames: list[str],
    rows: list[dict[str, str]],
    simulate_lock: bool = False,
    base_sha256: str | None = None,
) -> tuple[str, Path]:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_text = format_csv_text(fieldnames, rows)
    payload_bytes = b"\xef\xbb\xbf" + csv_text.encode("utf-8")

    pending_path = pending_csv_path(csv_path)
    meta_path = pending_meta_path(csv_path)
    if simulate_lock:
        tmp_pend = csv_path.parent / f".{pending_path.name}.{uuid.uuid4().hex[:8]}.tmp"
        tmp_pend.write_bytes(payload_bytes)
        os.replace(tmp_pend, pending_path)
        _write_pending_meta_atomic(csv_path, base_sha256)
        return "locked_staged", pending_path

    tmp_path = csv_path.parent / f".{csv_path.name}.{uuid.uuid4().hex[:8]}.tmp"
    tmp_path.write_bytes(payload_bytes)
    try:
        os.replace(tmp_path, csv_path)
        for sidecar in (pending_path, meta_path):
            if sidecar.is_file():
                try:
                    sidecar.unlink()
                except OSError:
                    pass
        return "ok", csv_path
    except PermissionError:
        try:
            os.replace(tmp_path, pending_path)
        except OSError:
            pending_path.write_bytes(payload_bytes)
            if tmp_path.exists():
                tmp_path.unlink()
        _write_pending_meta_atomic(csv_path, base_sha256)
        return "locked_staged", pending_path
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def validate_no_duplicate_pks(rows: list[dict[str, str]], key_col: str) -> None:
    seen: set[str] = set()
    for idx, row in enumerate(rows, 2):
        pk = row.get(key_col, "").strip()
        if not pk:
            raise ValueError(f"{idx}행의 Primary Key({key_col})가 비어 있습니다.")
        if pk in seen:
            raise ValueError(f"중복 Primary Key({key_col}={pk!r})가 감지되었습니다 ({idx}행).")
        seen.add(pk)


def resolve_col_ci(fieldnames: list[str], name: str) -> str | None:
    low = name.lower()
    for fn in fieldnames:
        if fn.lower() == low:
            return fn
    return None


def cmd_upsert(args: argparse.Namespace) -> int:
    csv_path = args.csv.expanduser().resolve()
    pending_path = pending_csv_path(csv_path)
    key_col_req = args.key.strip()
    try:
        incoming_raw = json.loads(args.row_json)
    except json.JSONDecodeError as exc:
        print(f"[FAIL] --row-json JSON 파싱 오류: {exc}", file=sys.stderr)
        return 1
    if not isinstance(incoming_raw, dict):
        print("[FAIL] --row-json은 JSON 객체여야 합니다.", file=sys.stderr)
        return 1

    # Read from pending staged file if present, ONLY after verifying main CSV has not diverged
    source_path: Path | None = None
    merged_from_pending = False
    if pending_path.is_file():
        ok, recorded_base, err_msg = verify_pending_base_not_diverged(csv_path)
        if not ok:
            print(err_msg, file=sys.stderr)
            return 1
        source_path = pending_path
        merged_from_pending = True
        effective_base_sha = recorded_base
    else:
        effective_base_sha = sha256_file_or_none(csv_path)
        if csv_path.is_file():
            source_path = csv_path

    if source_path is not None:
        try:
            fieldnames, rows = read_csv_rows(source_path)
        except ValueError as exc:
            print(f"[FAIL] {exc}", file=sys.stderr)
            return 1
        actual_key_col = resolve_col_ci(fieldnames, key_col_req)
        if actual_key_col is None:
            print(f"[FAIL] CSV에 Primary Key 컬럼({key_col_req})이 존재하지 않습니다: {fieldnames}", file=sys.stderr)
            return 1
        key_col = actual_key_col
        try:
            validate_no_duplicate_pks(rows, key_col)
        except ValueError as exc:
            print(f"[FAIL] {exc}", file=sys.stderr)
            return 1
    else:
        key_col = key_col_req
        fieldnames = list(incoming_raw.keys())
        if resolve_col_ci(fieldnames, "supply_krw") is not None:
            for extra in ("vat_krw", "total_krw"):
                if resolve_col_ci(fieldnames, extra) is None:
                    fieldnames.append(extra)
        rows = []

    # Map incoming keys case-insensitively to existing headers when present
    incoming_mapped: dict[str, Any] = {}
    for k, v in incoming_raw.items():
        existing_k = resolve_col_ci(fieldnames, k)
        target_k = existing_k if existing_k is not None else k
        incoming_mapped[target_k] = v

    pk_val = str(incoming_mapped.get(key_col, "")).strip()
    if not pk_val:
        print(f"[FAIL] --row-json에 Primary Key({key_col}) 값이 비어 있습니다.", file=sys.stderr)
        return 1

    target_idx: int | None = None
    for idx, r in enumerate(rows):
        if r.get(key_col, "").strip() == pk_val:
            target_idx = idx
            break

    if target_idx is not None:
        merged = dict(rows[target_idx])
        action = "updated"
    else:
        merged = {col: "" for col in fieldnames}
        action = "inserted"

    for k, v in incoming_mapped.items():
        if k not in fieldnames:
            fieldnames.append(k)
            for existing_r in rows:
                existing_r.setdefault(k, "")
        low = k.lower()
        if low in ("signed", "vat_exempt"):
            try:
                merged[k] = "true" if parse_bool_strict(v, k) else "false"
            except ValueError as exc:
                print(f"[FAIL] {exc}", file=sys.stderr)
                return 1
        elif v is None:
            merged[k] = ""
        else:
            merged[k] = str(v).strip()

    signed_col = resolve_col_ci(fieldnames, "signed")
    if signed_col and merged.get(signed_col, "") != "":
        try:
            merged[signed_col] = "true" if parse_bool_strict(merged[signed_col], signed_col) else "false"
        except ValueError as exc:
            print(f"[FAIL] {exc}", file=sys.stderr)
            return 1

    supply_col = resolve_col_ci(fieldnames, "supply_krw")
    vat_col = resolve_col_ci(fieldnames, "vat_krw")
    total_col = resolve_col_ci(fieldnames, "total_krw")
    vat_exempt_col = resolve_col_ci(fieldnames, "vat_exempt")

    if supply_col and merged.get(supply_col, "") != "":
        try:
            supply_int = parse_int_krw(merged[supply_col], supply_col)
            vat_exempt = (
                parse_bool_strict(merged.get(vat_exempt_col, "false"), vat_exempt_col)
                if vat_exempt_col
                else False
            )
        except ValueError as exc:
            print(f"[FAIL] {exc}", file=sys.stderr)
            return 1

        allowed_vats = allowed_expected_vats(supply_int, vat_exempt)
        default_vat = calc_expected_vat(supply_int, vat_exempt)

        incoming_vat_key = vat_col if (vat_col and vat_col in incoming_mapped) else None
        incoming_total_key = total_col if (total_col and total_col in incoming_mapped) else None
        incoming_has_vat = incoming_vat_key is not None and str(incoming_mapped[incoming_vat_key]).strip() != ""
        incoming_has_total = incoming_total_key is not None and str(incoming_mapped[incoming_total_key]).strip() != ""

        chosen_vat = default_vat
        if incoming_has_vat and not args.recalc_vat:
            try:
                given_vat = parse_int_krw(incoming_mapped[incoming_vat_key], incoming_vat_key)
            except ValueError as exc:
                print(f"[FAIL] {exc}", file=sys.stderr)
                return 1
            if given_vat not in allowed_vats:
                print(
                    f"[FAIL] 부가세(vat_krw) 검산 불일치: supply_krw={supply_int:,}원 기준 "
                    f"허용 VAT={sorted(allowed_vats)}, 입력값={given_vat:,}원 (--recalc-vat로 자동 재계산 가능).",
                    file=sys.stderr,
                )
                return 1
            chosen_vat = given_vat
        elif not args.recalc_vat and vat_col and merged.get(vat_col, "") != "" and supply_col not in incoming_mapped:
            # Preserving existing row's vat when supply wasn't changed
            try:
                existing_vat = parse_int_krw(merged[vat_col], vat_col)
                if existing_vat in allowed_vats:
                    chosen_vat = existing_vat
            except ValueError:
                pass

        expected_total = supply_int + chosen_vat
        if incoming_has_total and not args.recalc_vat:
            try:
                given_total = parse_int_krw(incoming_mapped[incoming_total_key], incoming_total_key)
            except ValueError as exc:
                print(f"[FAIL] {exc}", file=sys.stderr)
                return 1
            if given_total != expected_total:
                print(
                    f"[FAIL] 합계(total_krw) 검산 불일치: 예상={expected_total:,}원, 입력값={given_total:,}원.",
                    file=sys.stderr,
                )
                return 1

        merged[supply_col] = str(supply_int)
        if vat_col or incoming_has_vat or args.recalc_vat:
            if not vat_col:
                vat_col = "vat_krw"
                fieldnames.append(vat_col)
            merged[vat_col] = str(chosen_vat)
        if total_col or incoming_has_total or args.recalc_vat:
            if not total_col:
                total_col = "total_krw"
                fieldnames.append(total_col)
            merged[total_col] = str(expected_total)

    if target_idx is not None:
        rows[target_idx] = merged
    else:
        rows.append(merged)

    validate_no_duplicate_pks(rows, key_col)
    status, written_path = write_csv_atomic(
        csv_path,
        fieldnames,
        rows,
        simulate_lock=args.simulate_lock,
        base_sha256=effective_base_sha,
    )

    result: dict[str, Any] = {
        "status": status,
        "action": action,
        "key_column": key_col,
        "key_value": pk_val,
        "row_count": len(rows),
        "csv_path": str(csv_path),
        "merged_from_pending": merged_from_pending,
    }
    if status == "locked_staged":
        result["pending_path"] = str(written_path)
        result["message"] = (
            "엑셀 등 다른 프로그램이 원장 CSV를 열어 잠근 상태여서 원본을 보호하고 "
            f"'{written_path.name}'에 안전하게 임시 저장했습니다. 엑셀을 닫은 뒤 다시 실행하면 자동 병합·반영됩니다."
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_migrate_columns(args: argparse.Namespace) -> int:
    csv_path = args.csv.expanduser().resolve()
    pending_path = pending_csv_path(csv_path)
    if pending_path.is_file():
        ok, recorded_base, err_msg = verify_pending_base_not_diverged(csv_path)
        if not ok:
            print(err_msg, file=sys.stderr)
            return 1
        source_path = pending_path
        effective_base_sha = recorded_base
    else:
        source_path = csv_path
        effective_base_sha = sha256_file_or_none(csv_path)
    if not source_path.is_file():
        print(f"[FAIL] 대상 CSV 파일을 찾을 수 없습니다: {csv_path}", file=sys.stderr)
        return 1

    new_cols = [c.strip() for c in args.add_columns.split(",") if c.strip()]
    if not new_cols:
        print("[FAIL] --add-columns에 추가할 컬럼명을 1개 이상 입력하세요.", file=sys.stderr)
        return 1

    try:
        fieldnames, rows = read_csv_rows(source_path)
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    rows_before = len(rows)
    snapshot_before = [dict(r) for r in rows]

    added: list[str] = []
    for col in new_cols:
        if resolve_col_ci(fieldnames, col) is None:
            fieldnames.append(col)
            added.append(col)
            for r in rows:
                r[col] = ""

    assert len(rows) == rows_before, "Row count mismatch during column migration"
    for orig, curr in zip(snapshot_before, rows):
        for k, v in orig.items():
            assert curr.get(k, "") == v, f"Cell value changed for column {k}"

    status, written_path = write_csv_atomic(
        csv_path,
        fieldnames,
        rows,
        simulate_lock=args.simulate_lock,
        base_sha256=effective_base_sha,
    )
    result: dict[str, Any] = {
        "status": status,
        "csv_path": str(csv_path),
        "rows_preserved": len(rows),
        "added_columns": added,
        "columns": fieldnames,
        "merged_from_pending": source_path == pending_path,
    }
    if status == "locked_staged":
        result["pending_path"] = str(written_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    csv_path = args.csv.expanduser().resolve()
    out_path = args.out.expanduser().resolve()
    pending_path = pending_csv_path(csv_path)
    if pending_path.is_file():
        ok, _recorded_base, err_msg = verify_pending_base_not_diverged(csv_path)
        if not ok:
            print(err_msg, file=sys.stderr)
            return 1
        source_path = pending_path
    else:
        if not csv_path.is_file():
            print(f"[FAIL] 원장 CSV 파일을 찾을 수 없습니다: {csv_path}", file=sys.stderr)
            return 1
        source_path = csv_path

    try:
        as_of_date = datetime.date.fromisoformat(args.as_of) if args.as_of else datetime.date.today()
    except ValueError:
        print(f"[FAIL] --as-of 날짜 형식 오류 (YYYY-MM-DD 필요): {args.as_of!r}", file=sys.stderr)
        return 1

    try:
        fieldnames, rows = read_csv_rows(source_path)
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    if not fieldnames:
        print("[FAIL] CSV 헤더가 비어 있습니다.", file=sys.stderr)
        return 1

    col_map = {fn.lower(): fn for fn in fieldnames}
    key_col = col_map.get("deal_id", fieldnames[0])
    try:
        validate_no_duplicate_pks(rows, key_col)
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    def get_ci(row: dict[str, str], name: str, default: str = "") -> str:
        actual = col_map.get(name.lower())
        if actual is None:
            return default
        return row.get(actual, default)

    confirmed_rows: list[dict[str, Any]] = []
    pipeline_rows: list[dict[str, Any]] = []
    stale_deals: list[dict[str, Any]] = []
    expiring_contracts: list[dict[str, Any]] = []

    confirmed_supply = confirmed_vat = confirmed_total = 0
    pipeline_supply = pipeline_vat = pipeline_total = 0

    enriched_rows: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, 2):
        pk = row.get(key_col, "")
        try:
            signed = parse_bool_strict(get_ci(row, "signed", "false"), "signed")
            vat_exempt = parse_bool_strict(get_ci(row, "vat_exempt", "false"), "vat_exempt")
            supply = parse_int_krw(get_ci(row, "supply_krw", "0") or "0", "supply_krw")
            vat = parse_int_krw(get_ci(row, "vat_krw", "0") or "0", "vat_krw")
            total_raw = get_ci(row, "total_krw", "")
            total = parse_int_krw(total_raw if total_raw != "" else str(supply + vat), "total_krw")
        except ValueError as exc:
            print(f"[FAIL] {idx}행({pk}) 필드 파싱 오류: {exc}", file=sys.stderr)
            return 1

        allowed_vats = allowed_expected_vats(supply, vat_exempt)
        if vat not in allowed_vats:
            print(
                f"[FAIL] {idx}행({pk}) 부가세 검산 오류: supply={supply:,}, vat={vat:,}, allowed_vat={sorted(allowed_vats)}",
                file=sys.stderr,
            )
            return 1
        if total != supply + vat:
            print(
                f"[FAIL] {idx}행({pk}) 합계 검산 오류: supply+vat={supply + vat:,}, total={total:,}",
                file=sys.stderr,
            )
            return 1

        parsed_raw_stale = 0
        raw_stale = get_ci(row, "stale_days", "").strip()
        if raw_stale:
            try:
                parsed_raw_stale = max(0, int(raw_stale))
            except ValueError:
                parsed_raw_stale = 0

        date_stale = 0
        updated_date_str = get_ci(row, "updated_date", "").strip()
        if updated_date_str:
            try:
                upd = datetime.date.fromisoformat(updated_date_str)
                date_stale = max(0, (as_of_date - upd).days)
            except ValueError:
                date_stale = 0
        stale_days_val = max(parsed_raw_stale, date_stale)

        d_day: int | None = None
        end_str = get_ci(row, "contract_end_date", "").strip()
        if end_str:
            try:
                end_dt = datetime.date.fromisoformat(end_str)
                d_day = (end_dt - as_of_date).days
            except ValueError:
                d_day = None

        rec = {
            "pk": pk,
            "client_name": get_ci(row, "client_name", ""),
            "project_title": get_ci(row, "project_title", ""),
            "stage": get_ci(row, "stage", ""),
            "signed": signed,
            "supply_krw": supply,
            "vat_krw": vat,
            "total_krw": total,
            "updated_date": updated_date_str,
            "stale_days": stale_days_val,
            "contract_end_date": end_str,
            "d_day": d_day,
            "owner_note": get_ci(row, "owner_note", ""),
        }
        enriched_rows.append(rec)

        if signed:
            confirmed_rows.append(rec)
            confirmed_supply += supply
            confirmed_vat += vat
            confirmed_total += total
        else:
            pipeline_rows.append(rec)
            pipeline_supply += supply
            pipeline_vat += vat
            pipeline_total += total

        if stale_days_val >= 14 and not signed:
            stale_deals.append(rec)
        if d_day is not None and 0 <= d_day <= 30:
            expiring_contracts.append(rec)

    assert len(enriched_rows) == len(rows)
    assert len(confirmed_rows) + len(pipeline_rows) == len(rows)
    assert confirmed_supply + confirmed_vat == confirmed_total
    assert pipeline_supply + pipeline_vat == pipeline_total

    def fmt_krw(v: int) -> str:
        return f"{v:,}원"

    table_rows_html: list[str] = []
    for rec in enriched_rows:
        badge = '<span class="badge confirmed">서명 확정</span>' if rec["signed"] else '<span class="badge pipeline">미서명 협의</span>'
        alerts: list[str] = []
        if rec["stale_days"] >= 14 and not rec["signed"]:
            alerts.append(f'<span class="badge warn">{rec["stale_days"]}일 정체</span>')
        if rec["d_day"] is not None and 0 <= rec["d_day"] <= 30:
            alerts.append(f'<span class="badge danger">D-{rec["d_day"]} 만료임박</span>')
        alert_html = " ".join(alerts) if alerts else '<span class="muted">정상</span>'
        table_rows_html.append(
            "<tr>"
            f"<td><code>{html.escape(rec['pk'])}</code></td>"
            f"<td><strong>{html.escape(rec['client_name'])}</strong><br><span class=\"sub\">{html.escape(rec['project_title'])}</span></td>"
            f"<td>{html.escape(rec['stage'])}</td>"
            f"<td>{badge}</td>"
            f"<td class=\"num\">{fmt_krw(rec['supply_krw'])}</td>"
            f"<td class=\"num\">{fmt_krw(rec['vat_krw'])}</td>"
            f"<td class=\"num\"><strong>{fmt_krw(rec['total_krw'])}</strong></td>"
            f"<td>{alert_html}</td>"
            f"<td class=\"sub\">{html.escape(rec['owner_note'])}</td>"
            "</tr>"
        )

    stale_items_html = (
        "".join(
            f"<li><strong>{html.escape(r['client_name'])}</strong> ({html.escape(r['project_title'])}) — "
            f"{r['stale_days']}일 경과 · 공급가 {fmt_krw(r['supply_krw'])}</li>"
            for r in stale_deals
        )
        or "<li>14일 이상 정체된 미서명 딜이 없습니다.</li>"
    )
    expiring_items_html = (
        "".join(
            f"<li><strong>{html.escape(r['client_name'])}</strong> ({html.escape(r['project_title'])}) — "
            f"만료일 {html.escape(r['contract_end_date'])} (<strong>D-{r['d_day']}</strong>)</li>"
            for r in expiring_contracts
        )
        or "<li>D-30 이내 만료 임박 계약이 없습니다.</li>"
    )

    dashboard_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>경영진 영업·계약 파이프라인 대시보드 — {html.escape(csv_path.name)}</title>
  <style>
    :root {{
      --bg: #f6f8fb;
      --card: #ffffff;
      --ink: #0f172a;
      --muted: #64748b;
      --border: #dbe3ee;
      --ok: #047857;
      --ok-bg: #ecfdf5;
      --pipe: #1d4ed8;
      --pipe-bg: #eff6ff;
      --warn: #b45309;
      --warn-bg: #fffbeb;
      --danger: #b91c1c;
      --danger-bg: #fef2f2;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 28px 18px 56px;
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", sans-serif;
      line-height: 1.55;
    }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    .header {{
      background: linear-gradient(135deg, #0f172a, #1e3a8a);
      color: #ffffff;
      padding: 24px 26px;
      border-radius: 16px;
      margin-bottom: 20px;
    }}
    .header h1 {{ margin: 0 0 6px; font-size: 24px; }}
    .header p {{ margin: 0; color: #dbeafe; font-size: 13.5px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 14px;
      margin-bottom: 20px;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 18px 20px;
    }}
    .kpi-label {{ font-size: 12.5px; font-weight: 700; color: var(--muted); margin-bottom: 6px; }}
    .kpi-val {{ font-size: 24px; font-weight: 800; font-variant-numeric: tabular-nums; }}
    .kpi-sub {{ font-size: 12.5px; color: var(--muted); margin-top: 4px; font-variant-numeric: tabular-nums; }}
    .kpi.confirmed .kpi-val {{ color: var(--ok); }}
    .kpi.pipeline .kpi-val {{ color: var(--pipe); }}
    .kpi.warn .kpi-val {{ color: var(--warn); }}
    .kpi.danger .kpi-val {{ color: var(--danger); }}
    .alerts-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 14px;
      margin-bottom: 20px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 20px 22px;
      margin-bottom: 18px;
    }}
    .card h2 {{ margin: 0 0 12px; font-size: 17px; }}
    ul.alert-list {{ margin: 0; padding-left: 18px; font-size: 13.5px; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
    th, td {{ padding: 11px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
    th {{ background: #f8fafc; font-weight: 700; color: #334155; white-space: nowrap; }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
    .sub {{ font-size: 12px; color: var(--muted); }}
    .muted {{ color: var(--muted); font-size: 12px; }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 700;
      white-space: nowrap;
    }}
    .badge.confirmed {{ background: var(--ok-bg); color: var(--ok); }}
    .badge.pipeline {{ background: var(--pipe-bg); color: var(--pipe); }}
    .badge.warn {{ background: var(--warn-bg); color: var(--warn); }}
    .badge.danger {{ background: var(--danger-bg); color: var(--danger); }}
    .checksum {{
      background: #ecfdf5;
      border: 1px solid #a7f3d0;
      color: #065f46;
      border-radius: 11px;
      padding: 12px 16px;
      font-size: 12.5px;
      font-variant-numeric: tabular-nums;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="header">
      <h1>경영진 영업 · 계약 파이프라인 대시보드</h1>
      <p>원본 원장: {html.escape(csv_path.name)} · 기준일: {as_of_date.isoformat()} · 외부 서버·CDN 전송 0% 로컬 검산 완료 (확정 매출 ≠ 미서명 파이프라인 엄격 분리)</p>
    </header>

    <section class="kpi-grid">
      <div class="kpi confirmed">
        <div class="kpi-label">확정 계약액 (서명 완료 · {len(confirmed_rows)}건)</div>
        <div class="kpi-val">{fmt_krw(confirmed_supply)}</div>
        <div class="kpi-sub">부가세 {fmt_krw(confirmed_vat)} · 합계 {fmt_krw(confirmed_total)}</div>
      </div>
      <div class="kpi pipeline">
        <div class="kpi-label">협의 중 파이프라인 (미서명 · {len(pipeline_rows)}건)</div>
        <div class="kpi-val">{fmt_krw(pipeline_supply)}</div>
        <div class="kpi-sub">확정 매출 합산 제외 · VAT 포함 시 {fmt_krw(pipeline_total)}</div>
      </div>
      <div class="kpi warn">
        <div class="kpi-label">14일 이상 정체 딜 경고</div>
        <div class="kpi-val">{len(stale_deals)}건</div>
        <div class="kpi-sub">미서명 진행 건 중 14일 이상 미갱신</div>
      </div>
      <div class="kpi danger">
        <div class="kpi-label">D-30 이내 만료 임박 계약</div>
        <div class="kpi-val">{len(expiring_contracts)}건</div>
        <div class="kpi-sub">기준일({as_of_date.isoformat()})로부터 30일 이내</div>
      </div>
    </section>

    <section class="alerts-grid">
      <div class="card">
        <h2>⚠️ 14일 이상 정체 딜 목록</h2>
        <ul class="alert-list">{stale_items_html}</ul>
      </div>
      <div class="card">
        <h2>🔔 D-30 이내 만료 임박 계약</h2>
        <ul class="alert-list">{expiring_items_html}</ul>
      </div>
    </section>

    <section class="card">
      <h2>전체 원장 내역 ({len(enriched_rows)}건)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>관리번호</th>
              <th>거래처 · 프로젝트</th>
              <th>진행단계</th>
              <th>서명구분</th>
              <th class="num">공급가액</th>
              <th class="num">부가세(10%)</th>
              <th class="num">합계금액</th>
              <th>리스크 알림</th>
              <th>비고</th>
            </tr>
          </thead>
          <tbody>
            {"".join(table_rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <footer class="checksum">
      <strong>자동 검산 통과 (PASS):</strong>
      [원본 행 수({len(rows)}) == 렌더링 행 수({len(enriched_rows)})] ·
      [중복 PK 0건] ·
      [공급가 × 10% == 부가세 (홈택스 절사/반올림 검산 통과)] ·
      [확정 계약 공급가({fmt_krw(confirmed_supply)}) ≠ 미서명 파이프라인({fmt_krw(pipeline_supply)}) 엄격 분리]
    </footer>
  </div>
</body>
</html>
"""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(dashboard_html, encoding="utf-8", newline="\n")

    summary = {
        "status": "ok",
        "csv_path": str(csv_path),
        "out_html": str(out_path),
        "as_of": as_of_date.isoformat(),
        "row_count_source": len(rows),
        "row_count_rendered": len(enriched_rows),
        "confirmed_count": len(confirmed_rows),
        "confirmed_supply_krw": confirmed_supply,
        "confirmed_vat_krw": confirmed_vat,
        "confirmed_total_krw": confirmed_total,
        "pipeline_count": len(pipeline_rows),
        "pipeline_supply_krw": pipeline_supply,
        "pipeline_vat_krw": pipeline_vat,
        "pipeline_total_krw": pipeline_total,
        "stale_deal_count": len(stale_deals),
        "expiring_contract_count": len(expiring_contracts),
        "math_verified": True,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description=(
            "Lossless UTF-8 BOM CSV Primary-Key Upsert, Column Migration & Standalone Local HTML Dashboard "
            "(100%% stdlib, No Outbound Data Exfiltration)."
        )
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_up = sub.add_parser("upsert", help="Primary-Key Upsert a single row into UTF-8 BOM CSV.")
    p_up.add_argument("--csv", type=Path, required=True, help="Target ledger CSV path.")
    p_up.add_argument("--key", required=True, help="Primary key column name (e.g. deal_id).")
    p_up.add_argument("--row-json", required=True, help="JSON object representing row fields.")
    p_up.add_argument("--recalc-vat", action="store_true", help="Recompute vat_krw (10%%) and total_krw automatically.")
    p_up.add_argument("--simulate-lock", action="store_true", help="Simulate Windows Excel file lock -> .pending.csv.")

    p_mig = sub.add_parser("migrate-columns", help="Losslessly append new columns to CSV preserving 100%% of rows.")
    p_mig.add_argument("--csv", type=Path, required=True, help="Target ledger CSV path.")
    p_mig.add_argument("--add-columns", required=True, help="Comma-separated new column names.")
    p_mig.add_argument("--simulate-lock", action="store_true", help="Simulate Windows Excel file lock -> .pending.csv.")

    p_dash = sub.add_parser("dashboard", help="Verify CSV math and render standalone local HTML executive dashboard (0%% external requests).")
    p_dash.add_argument("--csv", type=Path, required=True, help="Source ledger CSV path.")
    p_dash.add_argument("--out", type=Path, required=True, help="Output single-file local HTML path.")
    p_dash.add_argument("--as-of", default=None, help="Reference ISO date YYYY-MM-DD for D-30 & stale checks.")

    args = parser.parse_args()
    if args.command == "upsert":
        return cmd_upsert(args)
    if args.command == "migrate-columns":
        return cmd_migrate_columns(args)
    if args.command == "dashboard":
        return cmd_dashboard(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
