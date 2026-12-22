#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Local Voice & Transcript Extractor (voice-to-decision, executive-desk-template v1.1.0).

100% stdlib, zero outbound data exfiltration:
- Parses Apple Voice Memos `.m4a` ISO BMFF container boxes (`ftyp`, `moov`, `udta`,
  `trak`, `mdia`, `minf`, `stbl`, `meta` [4-byte FullBox skip], 32-bit & 64-bit largesize,
  O(1)-RAM `f.seek()` skip over `mdat`) to extract the `tsrp` UTF-8 JSON transcript atom.
- Decodes `.txt`, `.md`, `.srt`, `.vtt` transcripts with automatic UTF-8 BOM / UTF-8 /
  UTF-16 / CP949 fallback and timestamp normalization.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
from pathlib import Path
from typing import Any

CONTAINER_BOXES = {
    b"moov",
    b"udta",
    b"trak",
    b"mdia",
    b"minf",
    b"stbl",
    b"edts",
    b"dinf",
    b"ilst",
    b"meta",
}

MAX_TSRP_BYTES = 32 * 1024 * 1024

SRT_TIME_RE = re.compile(
    r"^\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})"
)
VTT_SHORT_TIME_RE = re.compile(
    r"^\s*(\d{1,2}):(\d{2})[.,](\d{3})\s*-->\s*(\d{1,2}):(\d{2})[.,](\d{3})"
)
INLINE_TS_RE = re.compile(
    r"^\s*(?:[\[(](\d{1,2}):(\d{2})(?::(\d{2}))?[\])]\s*|(\d{1,2}):(\d{2})(?::(\d{2}))?\s+)(.+)$"
)
SPEAKER_RE = re.compile(r"^([가-힣A-Za-z0-9_.]{1,16}(?:\s[가-힣A-Za-z0-9_.]{1,10})?)\s*[:：]\s+(.+)$")
HTML_TAG_RE = re.compile(r"<[^>]+>")


def format_mmss(seconds: float) -> str:
    sec_int = max(0, int(round(seconds)))
    hours, rem = divmod(sec_int, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def clean_segments(raw_utterances: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize whitespace and deduplicate immediate stutter repeats."""
    cleaned: list[dict[str, Any]] = []
    prev_norm = ""
    for item in raw_utterances:
        text = re.sub(r"\s+", " ", str(item.get("text", ""))).strip()
        if not text:
            continue
        norm = text.lower()
        if norm == prev_norm:
            # Extend previous end_sec if stutter duplicate
            if cleaned and float(item.get("end_sec", 0.0)) > cleaned[-1]["end_sec"]:
                cleaned[-1]["end_sec"] = round(float(item.get("end_sec", 0.0)), 2)
            continue
        start_sec = round(max(0.0, float(item.get("start_sec", 0.0))), 2)
        end_sec = round(max(start_sec, float(item.get("end_sec", start_sec))), 2)
        speaker = str(item.get("speaker", "")).strip()
        cleaned.append(
            {
                "index": len(cleaned) + 1,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "timestamp": format_mmss(start_sec),
                "speaker": speaker,
                "text": text,
            }
        )
        prev_norm = norm
    return cleaned


def _extract_time_range(attr: Any) -> tuple[float, float]:
    if not isinstance(attr, dict):
        return 0.0, 0.0
    tr = attr.get("timeRange")
    if isinstance(tr, list) and len(tr) >= 2:
        try:
            start = float(tr[0])
            second = float(tr[1])
            end = second if second >= start else start + max(0.0, second)
            return start, end
        except (TypeError, ValueError):
            return 0.0, 0.0
    if isinstance(tr, dict):
        try:
            start = float(tr.get("start", tr.get("location", 0.0)))
            if "end" in tr:
                end = float(tr["end"])
            else:
                dur = float(tr.get("duration", tr.get("length", 0.0)))
                end = start + max(0.0, dur)
            return start, end
        except (TypeError, ValueError):
            return 0.0, 0.0
    return 0.0, 0.0


def _decode_tsrp_payload(raw_payload: bytes) -> list[dict[str, Any]]:
    text = raw_payload.decode("utf-8", errors="replace")
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
        raise ValueError("tsrp box does not contain a valid JSON object.")
    data = json.loads(text[start_idx : end_idx + 1])

    utterances: list[dict[str, Any]] = []

    # Format 1: Apple attributedString (runs + attributeTable)
    attr_str = data.get("attributedString") if isinstance(data, dict) else None
    if isinstance(attr_str, dict):
        runs = attr_str.get("runs")
        attr_table = attr_str.get("attributeTable", [])
        full_string = attr_str.get("string")

        if isinstance(runs, list):
            # Case 1A: alternating [text_str, attr_ref, ...]
            if runs and isinstance(runs[0], str):
                i = 0
                n = len(runs)
                while i < n:
                    tok = runs[i]
                    if not isinstance(tok, str):
                        i += 1
                        continue
                    attr_obj: dict[str, Any] = {}
                    if i + 1 < n and not isinstance(runs[i + 1], str):
                        ref = runs[i + 1]
                        idx_val: int | None = None
                        if isinstance(ref, int):
                            idx_val = ref
                        elif isinstance(ref, list) and ref and isinstance(ref[0], int):
                            idx_val = ref[0]
                        elif isinstance(ref, dict):
                            attr_obj = ref
                        if idx_val is not None and isinstance(attr_table, list) and 0 <= idx_val < len(attr_table):
                            if isinstance(attr_table[idx_val], dict):
                                attr_obj = attr_table[idx_val]
                        i += 2
                    else:
                        i += 1
                    s_sec, e_sec = _extract_time_range(attr_obj)
                    speaker = str(attr_obj.get("speaker", "")).strip()
                    if tok.strip():
                        utterances.append({"start_sec": s_sec, "end_sec": e_sec, "speaker": speaker, "text": tok})
            # Case 1B: list of dict runs
            elif runs and isinstance(runs[0], dict):
                for r in runs:
                    if not isinstance(r, dict):
                        continue
                    seg_text = str(r.get("text", "")).strip()
                    if not seg_text and isinstance(full_string, str) and isinstance(r.get("range"), list) and len(r["range"]) == 2:
                        loc, length = int(r["range"][0]), int(r["range"][1])
                        seg_text = full_string[loc : loc + length].strip()
                    s_sec, e_sec = _extract_time_range(r)
                    if seg_text:
                        utterances.append(
                            {
                                "start_sec": s_sec,
                                "end_sec": e_sec,
                                "speaker": str(r.get("speaker", "")).strip(),
                                "text": seg_text,
                            }
                        )

    # Format 2: segments / utterances list
    if not utterances and isinstance(data, dict):
        seq = data.get("utterances") or data.get("segments")
        if isinstance(seq, list):
            for entry in seq:
                if not isinstance(entry, dict):
                    continue
                seg_text = str(entry.get("text", entry.get("transcript", ""))).strip()
                if not seg_text:
                    continue
                s_sec = float(entry.get("start_sec", entry.get("start", 0.0)))
                e_sec = float(entry.get("end_sec", entry.get("end", s_sec)))
                speaker = str(entry.get("speaker", "")).strip()
                utterances.append({"start_sec": s_sec, "end_sec": e_sec, "speaker": speaker, "text": seg_text})

    return clean_segments(utterances)


def _walk_bmff_for_tsrp(f: Any, start_pos: int, end_pos: int, depth: int = 0) -> bytes | None:
    if depth > 12:
        return None
    pos = start_pos
    while pos + 8 <= end_pos:
        f.seek(pos)
        hdr = f.read(8)
        if len(hdr) < 8:
            break
        size32, box_type = struct.unpack(">I4s", hdr)
        header_len = 8
        if size32 == 1:
            ext = f.read(8)
            if len(ext) < 8:
                break
            box_size = struct.unpack(">Q", ext)[0]
            header_len = 16
        elif size32 == 0:
            box_size = end_pos - pos
        else:
            box_size = size32

        if box_size < header_len or pos + box_size > end_pos:
            break

        box_end = pos + box_size
        payload_start = pos + header_len

        if box_type == b"mdat":
            # O(1) RAM: never load audio samples into memory
            pos = box_end
            continue

        if box_type == b"tsrp":
            payload_len = box_end - payload_start
            if payload_len > MAX_TSRP_BYTES:
                raise ValueError(f"tsrp 박스 크기({payload_len:,}B)가 안전 한도(32MB)를 초과합니다.")
            f.seek(payload_start)
            return f.read(payload_len)

        if box_type in CONTAINER_BOXES:
            child_start = payload_start
            if box_type == b"meta" and box_end - payload_start >= 12:
                # ISO FullBox meta starts with 4-byte version/flags before child boxes
                f.seek(payload_start + 4)
                probe = f.read(8)
                if len(probe) == 8:
                    p_size, p_type = struct.unpack(">I4s", probe)
                    if p_size >= 8 and all(32 <= b <= 126 for b in p_type):
                        child_start = payload_start + 4
            found = _walk_bmff_for_tsrp(f, child_start, box_end, depth + 1)
            if found is not None:
                return found

        pos = box_end
    return None


def _bounded_fallback_scan_tsrp(f: Any, file_size: int, max_scan_bytes: int = 16 * 1024 * 1024) -> bytes | None:
    """Bounded non-mdat fallback scan for non-standard container layouts."""
    pos = 0
    scanned = 0
    while pos + 8 <= file_size and scanned < max_scan_bytes:
        f.seek(pos)
        hdr = f.read(8)
        if len(hdr) < 8:
            break
        size32, box_type = struct.unpack(">I4s", hdr)
        header_len = 8
        if size32 == 1:
            ext = f.read(8)
            if len(ext) < 8:
                break
            box_size = struct.unpack(">Q", ext)[0]
            header_len = 16
        elif size32 == 0:
            box_size = file_size - pos
        else:
            box_size = size32

        if box_size < header_len or pos + box_size > file_size:
            break

        box_end = pos + box_size
        if box_type == b"mdat":
            pos = box_end
            continue

        read_len = min(box_size, max_scan_bytes - scanned)
        f.seek(pos)
        chunk = f.read(read_len)
        scanned += len(chunk)
        idx = chunk.find(b"tsrp")
        if idx >= 4:
            cand_size = struct.unpack(">I", chunk[idx - 4 : idx])[0]
            if 8 <= cand_size <= min(MAX_TSRP_BYTES + 8, len(chunk) - (idx - 4)):
                return chunk[idx + 4 : idx - 4 + cand_size]
        pos = box_end
    return None


def extract_from_m4a(path: Path) -> dict[str, Any]:
    file_size = path.stat().st_size
    with path.open("rb") as f:
        tsrp_raw = _walk_bmff_for_tsrp(f, 0, file_size)
        if tsrp_raw is None:
            tsrp_raw = _bounded_fallback_scan_tsrp(f, file_size)

    if tsrp_raw is None:
        return {
            "status": "no_transcript",
            "input_path": str(path),
            "source_type": "apple_tsrp",
            "utterance_count": 0,
            "duration_sec": 0.0,
            "utterances": [],
            "transcript_markdown": "",
            "message": "이 .m4a 파일에는 Apple 음성메모 대본(tsrp) 아톰이 포함되어 있지 않습니다. 음성메모 앱에서 대본 생성 후 다시 내보내거나 .txt 녹취록을 사용해 주세요.",
        }

    utterances = _decode_tsrp_payload(tsrp_raw)
    duration = max((u["end_sec"] for u in utterances), default=0.0)
    md = render_transcript_markdown(utterances)
    return {
        "status": "ok",
        "input_path": str(path),
        "source_type": "apple_tsrp",
        "utterance_count": len(utterances),
        "duration_sec": round(duration, 2),
        "utterances": utterances,
        "transcript_markdown": md,
    }


def decode_text_bytes(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            pass
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_srt_vtt(text: str) -> list[dict[str, Any]]:
    lines = text.replace("\r\n", "\n").splitlines()
    utterances: list[dict[str, Any]] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].strip()
        if not line or line.upper().startswith("WEBVTT") or line.isdigit():
            i += 1
            continue
        m_full = SRT_TIME_RE.match(line)
        m_short = VTT_SHORT_TIME_RE.match(line) if not m_full else None
        if m_full or m_short:
            if m_full:
                h1, m1, s1, ms1, h2, m2, s2, ms2 = [int(x) for x in m_full.groups()]
                start_sec = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000.0
                end_sec = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000.0
            else:
                assert m_short is not None
                m1, s1, ms1, m2, s2, ms2 = [int(x) for x in m_short.groups()]
                start_sec = m1 * 60 + s1 + ms1 / 1000.0
                end_sec = m2 * 60 + s2 + ms2 / 1000.0
            i += 1
            cue_lines: list[str] = []
            while i < n and lines[i].strip():
                cue_lines.append(HTML_TAG_RE.sub("", lines[i]).strip())
                i += 1
            joined = " ".join(c for c in cue_lines if c).strip()
            speaker = ""
            sp = SPEAKER_RE.match(joined)
            if sp:
                speaker, joined = sp.group(1).strip(), sp.group(2).strip()
            if joined:
                utterances.append({"start_sec": start_sec, "end_sec": end_sec, "speaker": speaker, "text": joined})
            continue
        i += 1
    return clean_segments(utterances)


def parse_plain_transcript(text: str) -> list[dict[str, Any]]:
    lines = text.replace("\r\n", "\n").splitlines()
    utterances: list[dict[str, Any]] = []
    cursor_sec = 0.0
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^[=\-*_#]{3,}$", line):
            continue
        start_sec = cursor_sec
        body = line
        m_ts = INLINE_TS_RE.match(line)
        if m_ts and m_ts.group(7).strip():
            b1, b2, b3, p1, p2, p3, rest = m_ts.groups()
            g1, g2, g3 = (b1, b2, b3) if b1 is not None else (p1, p2, p3)
            if g3 is not None:
                start_sec = int(g1) * 3600 + int(g2) * 60 + int(g3)
            else:
                start_sec = int(g1) * 60 + int(g2)
            cursor_sec = start_sec
            body = rest.strip()
        speaker = ""
        sp = SPEAKER_RE.match(body)
        if sp:
            speaker, body = sp.group(1).strip(), sp.group(2).strip()
        if body:
            utterances.append({"start_sec": start_sec, "end_sec": start_sec, "speaker": speaker, "text": body})
    return clean_segments(utterances)


def extract_from_text_file(path: Path) -> dict[str, Any]:
    text = decode_text_bytes(path.read_bytes())
    suffix = path.suffix.lower()
    if suffix in {".srt", ".vtt"} or text.lstrip().startswith("WEBVTT") or "-->" in text[:500]:
        utterances = parse_srt_vtt(text)
    else:
        utterances = parse_plain_transcript(text)

    duration = max((u["end_sec"] for u in utterances), default=0.0)
    md = render_transcript_markdown(utterances)
    return {
        "status": "ok",
        "input_path": str(path),
        "source_type": "transcript_text",
        "utterance_count": len(utterances),
        "duration_sec": round(duration, 2),
        "utterances": utterances,
        "transcript_markdown": md,
    }


def render_transcript_markdown(utterances: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for u in utterances:
        prefix = f"- **[{u['timestamp']}]**"
        if u.get("speaker"):
            prefix += f" **{u['speaker']}**:"
        lines.append(f"{prefix} {u['text']}")
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description=(
            "Local Voice & Transcript Extractor (100%% stdlib, No Outbound Data Exfiltration): "
            "extracts Apple Voice Memos .m4a tsrp atom and .txt/.md/.srt/.vtt transcripts."
        )
    )
    parser.add_argument("input_path", nargs="?", type=Path, help="Input .m4a / .txt / .md / .srt / .vtt file path.")
    parser.add_argument("-i", "--input", dest="input_opt", type=Path, default=None, help="Alternative input path flag.")
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="json",
        help="Output format (default: json).",
    )
    parser.add_argument("--out", type=Path, default=None, help="Optional output file path.")
    args = parser.parse_args()

    target = args.input_opt or args.input_path
    if target is None:
        print("[FAIL] 입력 파일 경로를 지정해 주세요.", file=sys.stderr)
        return 1
    target = target.expanduser().resolve()
    if not target.is_file():
        print(f"[FAIL] 입력 파일을 찾을 수 없습니다: {target}", file=sys.stderr)
        return 1

    try:
        if target.suffix.lower() == ".m4a":
            result = extract_from_m4a(target)
        else:
            result = extract_from_text_file(target)
    except Exception as exc:
        print(f"[FAIL] 대본 추출 중 오류가 발생했습니다: {exc}", file=sys.stderr)
        return 1

    if args.format == "markdown":
        rendered = (
            f"# 대본 추출 결과 — {target.name}\n\n"
            f"- **원본 유형**: `{result['source_type']}`\n"
            f"- **발화 수**: `{result['utterance_count']}`건\n"
            f"- **총 길이**: `{format_mmss(result['duration_sec'])}`\n\n"
            f"## 정규화 대본\n\n"
            f"{result['transcript_markdown']}\n"
        )
    else:
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"

    if args.out is not None:
        out_path = args.out.expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8", newline="\n")

    sys.stdout.write(rendered)
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
