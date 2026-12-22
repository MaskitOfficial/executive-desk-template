#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Deterministic 6-Check Cross-Audit Runner (cross-audit, executive-desk-template v1.1.0).

100% stdlib, zero outbound data exfiltration (R-E1). Explicitly NEVER checks or fails on MISSING_WORKLOG.
Reuses scripts/check_desk.py as the Single Source of Truth (SSoT) for Lean Accidental-Leak R-E1 auditing,
hardened against Hangul-particle PII bypass, non-UTF-8 (CP949/UTF-16) exports, CSV formula injection,
and legal/labor disclaimer omissions.
Note: R-E1 is an Accidental Leak Guard for executive desks, NOT an OS/container/runtime Hostile Sandbox.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

DISCLAIMER_MARKER = "⚠️ [AI 사전 점검 고지]"

SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
SCAN_TEXT_EXTENSIONS = {
    ".md", ".csv", ".tsv", ".json", ".html", ".htm", ".txt", ".log",
    ".py", ".pyw", ".toml", ".yml", ".yaml", ".js", ".mjs", ".sh", ".ps1", ".css", ".svg",
}
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp",
    ".pdf", ".xlsx", ".xls", ".docx", ".pptx", ".hwp", ".hwpx",
    ".zip", ".tar", ".gz", ".7z", ".rar", ".woff", ".woff2",
    ".m4a", ".mp4", ".mov", ".webm", ".mp3", ".wav", ".exe", ".dll", ".so", ".dylib",
}

TOKEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Anthropic API Key", re.compile(r"(?<![A-Za-z0-9_-])sk-ant-[A-Za-z0-9_-]{6,}")),
    ("OpenAI Project Key", re.compile(r"(?<![A-Za-z0-9_-])sk-proj-[A-Za-z0-9_-]{6,}")),
    ("GitHub Classic PAT", re.compile(r"(?<![A-Za-z0-9_-])ghp_[A-Za-z0-9]{10,}")),
    ("GitHub Fine-Grained PAT", re.compile(r"(?<![A-Za-z0-9_-])github_pat_[A-Za-z0-9_]{10,}")),
    ("Slack Bot Token", re.compile(r"(?<![A-Za-z0-9_-])xoxb-[A-Za-z0-9-]{6,}")),
    ("Slack User Token", re.compile(r"(?<![A-Za-z0-9_-])xoxp-[A-Za-z0-9-]{6,}")),
    ("Google API Key", re.compile(r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}(?![A-Za-z0-9_-])")),
    ("AWS Access Key ID", re.compile(r"(?<![A-Za-z0-9_-])AKIA[0-9A-Z]{16}(?![A-Za-z0-9_-])")),
    ("Private Key PEM Header", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
]

KOREAN_RRN_RE = re.compile(
    r"(?<![0-9A-Za-z-])\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\s*[-–]?\s*[1-8]\d{6}(?![0-9A-Za-z])"
)
REAL_KR_MOBILE_RE = re.compile(
    r"(?<![0-9A-Za-z-])01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}(?![0-9A-Za-z])"
)
SYNTHETIC_KR_MOBILE_RE = re.compile(r"^010[-.\s]?0000[-.\s]?\d{4}$")

SELF_PATTERN_FILES = {
    "scripts/check_desk.py",
    ".agents/skills/cross-audit/scripts/audit_desk.py",
    ".claude/skills/cross-audit/scripts/audit_desk.py",
}

LOCAL_GENERATED_MCP_PATHS = {
    ".mcp.json",
    ".agents/mcp_config.json",
    ".codex/config.toml",
}

AX_BRIEF_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-ax-transition-brief\.md$", re.IGNORECASE)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

MEMO_LEGAL_KEYWORDS = (
    "계약검토",
    "계약서",
    "용역 계약",
    "수정 협의",
    "독소조항",
    "손해배상",
    "지체상금",
    "주주간",
    "해고",
    "권고사직",
    "징계",
    "임금체불",
    "노무",
    "근로",
    "소송",
    "3.3%",
    "nda",
    "프리랜서",
    "세무",
    "원천징수",
    "세금계산서",
    "brief-to-lawyer",
    "brief-to-labor",
    "brief-to-tax",
    "contract-review",
    "contract-revision",
    "revision-email",
    "labor-review",
    "tax-review",
)

SIGNED_TRUE_SET = {"true", "1", "yes", "y", "예", "o", "서명", "체결", "확정", "서명완료", "완료"}
SIGNED_FALSE_SET = {"false", "0", "no", "n", "아니오", "x", "미서명", "협의", ""}
PURE_INTEGER_RE = re.compile(r"^-?\d+$")
DANGEROUS_CSV_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

_GIT_BIN_CACHE: str | None | bool = False


def resolve_git_binary() -> str | None:
    global _GIT_BIN_CACHE
    if _GIT_BIN_CACHE is not False:
        return _GIT_BIN_CACHE  # type: ignore[return-value]
    candidates: list[str] = []
    found = shutil.which("git")
    if found:
        candidates.append(found)
    if os.name == "nt":
        for p in (Path(r"C:\Program Files\Git\cmd\git.exe"), Path(r"C:\Program Files\Git\bin\git.exe")):
            if p.is_file():
                candidates.append(str(p))
    else:
        for p in (Path("/opt/homebrew/bin/git"), Path("/usr/local/bin/git")):
            if p.is_file() and os.access(p, os.X_OK):
                candidates.append(str(p))

    clt_ok: bool | None = None
    for cand in candidates:
        if sys.platform == "darwin" and cand == "/usr/bin/git":
            if clt_ok is None:
                try:
                    clt_ok = subprocess.run(["xcode-select", "-p"], capture_output=True, check=False).returncode == 0
                except FileNotFoundError:
                    clt_ok = False
            if not clt_ok:
                continue
        _GIT_BIN_CACHE = cand
        return cand
    _GIT_BIN_CACHE = None
    return None


def is_gitless_desk(desk_root: Path) -> bool:
    mode_file = desk_root / ".desk" / "mode.json"
    if not mode_file.is_file():
        return False
    try:
        data = json.loads(mode_file.read_text(encoding="utf-8", errors="replace"))
        return isinstance(data, dict) and data.get("gitless") is True
    except (json.JSONDecodeError, OSError):
        return False


def is_junction(path: Path) -> bool:
    if hasattr(os.path, "isjunction"):
        return os.path.isjunction(path)
    if os.name != "nt":
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if hasattr(stat, "IO_REPARSE_TAG_MOUNT_POINT") and hasattr(st, "st_reparse_tag"):
        return st.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    attrs = getattr(st, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(attrs & reparse_flag) and not path.is_symlink()


def detect_desk_root(cli_root: Path | None) -> Path:
    if cli_root is not None:
        return cli_root.expanduser().resolve()
    cwd = Path.cwd().resolve()
    if (cwd / "scripts" / "check_desk.py").is_file():
        return cwd
    candidate = Path(__file__).resolve().parents[4]
    if (candidate / "scripts" / "check_desk.py").is_file():
        return candidate
    return cwd


def resolve_uv_binary() -> str | None:
    candidates: list[str] = []
    found = shutil.which("uv")
    if found:
        candidates.append(found)
    if os.name == "nt":
        user_profile = os.environ.get("USERPROFILE", "")
        for base in (Path(user_profile) / ".local" / "bin", Path(user_profile) / ".cargo" / "bin"):
            for ext in (".exe", ".cmd", ".bat", ""):
                cand = base / f"uv{ext}"
                if cand.is_file():
                    candidates.append(str(cand))
    else:
        for base in (
            Path("/opt/homebrew/bin"),
            Path("/usr/local/bin"),
            Path.home() / ".local" / "bin",
            Path.home() / ".cargo" / "bin",
        ):
            cand = base / "uv"
            if cand.is_file() and os.access(cand, os.X_OK):
                candidates.append(str(cand))
    for cand_str in candidates:
        if "windowsapps" in cand_str.replace("\\", "/").lower():
            try:
                if Path(cand_str).stat().st_size == 0:
                    continue
            except OSError:
                continue
        return cand_str
    return None


def run_cmd(cmd: list[str], cwd: Path, timeout: int = 30) -> tuple[int, str, str]:
    run_env = dict(os.environ)
    run_env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=run_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"Command timed out after {timeout}s: {cmd[0]}"


def decode_scannable_file(fp: Path, rel_posix: str = "") -> str | None:
    ext = fp.suffix.lower()
    if not fp.is_file() or ext in BINARY_EXTENSIONS:
        return None
    try:
        raw = fp.read_bytes()
    except OSError:
        return None
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            return None
    if b"\x00" in raw[:8192]:
        return None
    for enc in ("utf-8-sig", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def parse_env_secrets(env_path: Path) -> list[tuple[str, str]]:
    secrets: list[tuple[str, str]] = []
    if not env_path.is_file():
        return secrets
    try:
        lines = env_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return secrets
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        val = v.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
            val = val[1:-1]
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        upper = val.upper()
        if (
            len(val) >= 8
            and not (val.startswith("<") and val.endswith(">"))
            and not (val.startswith("${") and val.endswith("}"))
            and not upper.startswith(("YOUR_", "CHANGE_ME", "REPLACE_", "EXAMPLE_", "TODO"))
        ):
            secrets.append((k.strip(), val))
    return secrets


def load_all_local_env_secrets(desk_root: Path) -> list[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    out: list[tuple[str, str]] = []
    for name in (".env", ".env.local", ".dev.vars"):
        for pair in parse_env_secrets(desk_root / name):
            if pair not in seen:
                seen.add(pair)
                out.append(pair)
    return out


def _invoke_check_desk(desk_root: Path, extra_args: list[str]) -> tuple[int, dict[str, Any] | None, str]:
    chk = desk_root / "scripts" / "check_desk.py"
    if not chk.is_file():
        return 127, None, "scripts/check_desk.py is missing."
    cmd = [sys.executable, str(chk), "--desk-root", str(desk_root), *extra_args, "--json"]
    rc, out, err = run_cmd(cmd, desk_root)
    try:
        parsed = json.loads(out)
        if not isinstance(parsed, dict):
            return rc, None, f"check_desk.py returned non-object JSON (exit {rc})."
        return rc, parsed, ""
    except json.JSONDecodeError:
        return rc, None, f"check_desk.py invalid output (exit {rc}): {(err or out).strip()}"


def check_1_harness(
    desk_root: Path,
    allow_gitless: bool,
    precomputed: tuple[int, dict[str, Any] | None, str] | None = None,
) -> dict[str, Any]:
    rc, parsed, parse_err = (
        precomputed
        if precomputed is not None
        else _invoke_check_desk(desk_root, ["--allow-gitless"] if allow_gitless else [])
    )
    if parsed is None:
        return {"status": "FAIL", "issues": [parse_err]}

    issues: list[str] = []
    if not parsed.get("overall_pass"):
        for sec in parsed.get("failing_sections", []):
            sec_obj = parsed.get(sec, {})
            sec_issues = sec_obj.get("issues") or sec_obj.get("missing") or [sec_obj.get("detail", "failed")]
            for item in sec_issues:
                issues.append(f"[{sec}] {item}")
    return {"status": "PASS" if (rc == 0 and not issues) else "FAIL", "issues": issues}


def check_2_zero_network(
    desk_root: Path,
    precomputed_r_e1: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if isinstance(precomputed_r_e1, dict):
        net_data = precomputed_r_e1
    else:
        _, parsed, parse_err = _invoke_check_desk(desk_root, ["--r-e1-only"])
        if parsed is None:
            return {"status": "FAIL", "py_scanned": 0, "html_scanned": 0, "issues": [parse_err]}
        net_data = parsed

    issues = list(net_data.get("issues", []))
    return {
        "status": "PASS" if (net_data.get("status") == "PASS" and not issues) else "FAIL",
        "py_scanned": int(net_data.get("scanned_py", 0)),
        "html_scanned": int(net_data.get("scanned_html", 0)),
        "issues": issues,
    }


def has_real_korean_mobile(text: str) -> bool:
    for m in REAL_KR_MOBILE_RE.finditer(text):
        if not SYNTHETIC_KR_MOBILE_RE.match(m.group(0)):
            return True
    return False


def check_3_pii_and_secrets(desk_root: Path) -> dict[str, Any]:
    issues: list[str] = []
    env_secrets = load_all_local_env_secrets(desk_root)
    git_bin = resolve_git_binary()
    has_git = (desk_root / ".git").is_dir() and bool(git_bin)
    tracked_in_index: set[str] = set()

    if has_git and git_bin:
        try:
            proc_ls = subprocess.run(
                [git_bin, "ls-files", "-z"],
                cwd=str(desk_root),
                capture_output=True,
                timeout=15,
                check=False,
            )
            if proc_ls.returncode == 0:
                tracked_in_index = {
                    item.decode("utf-8", errors="replace").strip()
                    for item in proc_ls.stdout.split(b"\x00")
                    if item
                }
        except (OSError, subprocess.TimeoutExpired):
            pass

        for rel_tracked in sorted(tracked_in_index):
            is_local_env = rel_tracked in {".env", ".env.local", ".dev.vars"} or (
                rel_tracked.startswith(".env.") and rel_tracked != ".env.example"
            )
            if rel_tracked in LOCAL_GENERATED_MCP_PATHS or is_local_env:
                issues.append(f"{rel_tracked}: local secret/MCP config file must NOT be tracked in Git index.")

    scanned = 0
    for dirpath, dirnames, filenames in os.walk(desk_root, followlinks=False):
        current = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not (current / d).is_symlink() and not is_junction(current / d)
        )
        for f in sorted(filenames):
            fp = current / f
            if fp.is_symlink() or not fp.is_file():
                continue
            rel = fp.relative_to(desk_root).as_posix()
            if rel in {".env", ".env.local", ".dev.vars"} or (rel.startswith(".env.") and rel != ".env.example"):
                continue
            if rel in LOCAL_GENERATED_MCP_PATHS:
                if has_git and git_bin and rel not in tracked_in_index:
                    rc_ig, _, _ = run_cmd([git_bin, "check-ignore", "-q", "--", rel], desk_root)
                    if rc_ig != 0:
                        issues.append(f"{rel}: local generated MCP config is not ignored by .gitignore.")
                continue
            if fp.name.endswith(".pending.meta.json") and rel not in tracked_in_index:
                continue
            text = decode_scannable_file(fp, rel)
            if text is None:
                continue
            scanned += 1

            for key, secret_val in env_secrets:
                if secret_val in text:
                    issues.append(f"{rel}: leaked .env/.env.local secret literal ({key}).")

            if rel in SELF_PATTERN_FILES:
                continue

            for label, pat in TOKEN_PATTERNS:
                if pat.search(text):
                    issues.append(f"{rel}: detected secret token pattern ({label}).")

            if KOREAN_RRN_RE.search(text):
                issues.append(f"{rel}: detected Korean RRN/FRN pattern.")

            if has_real_korean_mobile(text):
                issues.append(f"{rel}: detected unmasked real Korean mobile number (use synthetic 010-0000-XXXX or Drop).")

    return {"status": "FAIL" if issues else "PASS", "files_scanned": scanned, "issues": issues}


def check_4_legal_disclaimers(desk_root: Path) -> dict[str, Any]:
    issues: list[str] = []
    checked = 0

    targets: list[Path] = []
    # workspace/contracts: check .md, .txt, .html
    contracts_dir = desk_root / "workspace" / "contracts"
    if contracts_dir.is_dir():
        for fp in sorted(contracts_dir.rglob("*")):
            if fp.is_symlink() or not fp.is_file():
                continue
            if fp.suffix.lower() in {".md", ".txt", ".html", ".htm"}:
                targets.append(fp)

    # exports/briefs: check .md (only exact YYYY-MM-DD-ax-transition-brief.md exempt)
    briefs_dir = desk_root / "exports" / "briefs"
    if briefs_dir.is_dir():
        for fp in sorted(briefs_dir.rglob("*.md")):
            if fp.is_symlink() or not fp.is_file():
                continue
            if AX_BRIEF_RE.match(fp.name):
                continue
            targets.append(fp)

    # exports/memos: check .md whose filename OR full body matches legal/labor/tax keywords
    memos_dir = desk_root / "exports" / "memos"
    if memos_dir.is_dir():
        for fp in sorted(memos_dir.rglob("*.md")):
            if fp.is_symlink() or not fp.is_file():
                continue
            low_name = fp.name.lower()
            full_text = decode_scannable_file(fp) or ""
            low_text = full_text.lower()
            if any(kw in low_name or kw in low_text for kw in MEMO_LEGAL_KEYWORDS):
                targets.append(fp)

    for fp in targets:
        checked += 1
        rel = fp.relative_to(desk_root).as_posix()
        text = decode_scannable_file(fp) or ""
        visible_text = HTML_COMMENT_RE.sub("", text)
        if DISCLAIMER_MARKER not in visible_text:
            issues.append(f"{rel}: missing mandatory visible legal/labor disclaimer banner '{DISCLAIMER_MARKER}'.")

    return {"status": "FAIL" if issues else "PASS", "files_checked": checked, "issues": issues}


def _parse_int_strict(val: str) -> tuple[int | None, str | None]:
    s = val.strip()
    if not s:
        return None, None
    cleaned = re.sub(r"[₩￦,\s]", "", s)
    cleaned = re.sub(r"(?:KRW|원)$", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"\.0+$", "", cleaned)
    if not re.fullmatch(r"-?\d+", cleaned):
        return None, f"unparseable amount {val!r}"
    return int(cleaned), None


def _is_formula_injection_cell(val: str) -> bool:
    if not val or val.startswith("'"):
        return False
    if PURE_INTEGER_RE.match(val.strip()):
        return False
    if val[0] in DANGEROUS_CSV_PREFIXES:
        return True
    if val.lstrip(" ").startswith(("=", "+", "-", "@")):
        return True
    return False


def check_5_financial_csvs(desk_root: Path, check_samples: bool) -> dict[str, Any]:
    issues: list[str] = []
    csv_checked = 0

    search_dirs: list[Path] = [desk_root / "workspace"]
    if check_samples:
        search_dirs.append(desk_root / "samples")
        search_dirs.append(desk_root / "inbox" / "체험샘플")

    seen_paths: set[Path] = set()
    for d in search_dirs:
        if not d.is_dir():
            continue
        for fp in sorted(d.rglob("*.csv")):
            if fp.is_symlink() or not fp.is_file():
                continue
            resolved = fp.resolve()
            if resolved in seen_paths or fp.name.endswith(".pending.csv"):
                continue
            seen_paths.add(resolved)
            rel = fp.relative_to(desk_root).as_posix()
            text = decode_scannable_file(fp)
            if text is None:
                issues.append(f"{rel}: cannot decode CSV.")
                continue

            reader = csv.reader(io.StringIO(text, newline=""))
            raw_rows = list(reader)
            if not raw_rows:
                continue
            cols = [c.lstrip("\ufeff").strip() for c in raw_rows[0]]
            cols_lower = [c.lower() for c in cols]
            if any(c == "" for c in cols) or len(set(cols_lower)) != len(cols_lower):
                issues.append(f"{rel}: empty or duplicate CSV header columns detected: {cols}")
                continue

            csv_checked += 1
            col_map = {c.lower(): c for c in cols}
            is_financial = "supply_krw" in col_map and "vat_krw" in col_map
            pk_col = col_map.get("deal_id", cols[0]) if is_financial else cols[0]
            seen_pks: set[str] = set()

            for row_idx, cells in enumerate(raw_rows[1:], 2):
                if not cells or all(c.strip() == "" for c in cells):
                    continue
                if len(cells) > len(cols):
                    issues.append(f"{rel}:{row_idx}: overflow columns ({len(cells)} cells > {len(cols)} headers).")
                    continue
                padded = cells + [""] * (len(cols) - len(cells))
                row = {col: val.strip() for col, val in zip(cols, padded)}

                # Formula injection check across ALL CSV cells
                for col_name, raw_cell in zip(cols, padded):
                    if _is_formula_injection_cell(raw_cell):
                        issues.append(f"{rel}:{row_idx} ({col_name}): unescaped CSV formula-injection prefix detected.")

                if not is_financial:
                    continue

                pk = row.get(pk_col, "")
                if not pk:
                    issues.append(f"{rel}:{row_idx}: empty primary key ({pk_col}).")
                elif pk in seen_pks:
                    issues.append(f"{rel}:{row_idx}: duplicate primary key ({pk_col}={pk}).")
                else:
                    seen_pks.add(pk)

                if "signed" in col_map:
                    s_raw = row.get(col_map["signed"], "").strip().lower()
                    if s_raw not in SIGNED_TRUE_SET and s_raw not in SIGNED_FALSE_SET:
                        issues.append(f"{rel}:{row_idx} ({pk}): invalid signed value {row.get(col_map['signed'])!r}.")

                supply, s_err = _parse_int_strict(row.get(col_map["supply_krw"], ""))
                vat, v_err = _parse_int_strict(row.get(col_map["vat_krw"], ""))
                if s_err:
                    issues.append(f"{rel}:{row_idx} ({pk}): supply_krw {s_err}.")
                    continue
                if v_err:
                    issues.append(f"{rel}:{row_idx} ({pk}): vat_krw {v_err}.")
                    continue
                if supply is None:
                    continue
                vat_exempt = row.get(col_map.get("vat_exempt", ""), "").lower() in SIGNED_TRUE_SET
                allowed_vats = {0} if vat_exempt else {(supply * 10) // 100, (supply * 10 + 50) // 100}
                if vat not in allowed_vats:
                    issues.append(
                        f"{rel}:{row_idx} ({pk}): VAT mismatch (supply={supply:,}, vat={vat}, allowed={sorted(allowed_vats)})."
                    )
                if "total_krw" in col_map and row.get(col_map["total_krw"], "") != "":
                    total, t_err = _parse_int_strict(row.get(col_map["total_krw"], ""))
                    if t_err:
                        issues.append(f"{rel}:{row_idx} ({pk}): total_krw {t_err}.")
                    elif vat is not None and total != supply + vat:
                        issues.append(
                            f"{rel}:{row_idx} ({pk}): total_krw mismatch (total={total}, expected={supply + vat:,})."
                        )

    return {"status": "FAIL" if issues else "PASS", "csv_files_checked": csv_checked, "issues": issues}


def check_6_okf_bundle(desk_root: Path) -> dict[str, Any]:
    validator = desk_root / ".agents" / "skills" / "okf-generate" / "scripts" / "validate.py"
    kb_dir = desk_root / "kb"
    if not validator.is_file() or not kb_dir.is_dir():
        return {"status": "FAIL", "issues": ["okf-generate/scripts/validate.py or kb/ directory is missing."]}
    uv_bin = resolve_uv_binary()
    if not uv_bin:
        return {"status": "FAIL", "issues": ["uv binary is required to run OKF v0.3 validate.py."]}
    rc, out, err = run_cmd(
        [uv_bin, "run", "--script", str(validator), str(kb_dir), "--strict", "--json"],
        desk_root,
        timeout=60,
    )
    try:
        parsed = json.loads(out)
    except json.JSONDecodeError:
        return {"status": "FAIL", "issues": [f"validate.py error (exit {rc}): {(err or out).strip()}"]}
    errors = int(parsed.get("errors", 0))
    warnings = int(parsed.get("warnings", 0))
    info = int(parsed.get("info", 0))
    issues = [
        f"[{str(f.get('level', '')).upper()} {f.get('code', '')}] {f.get('path')}: {f.get('message')}"
        for f in parsed.get("findings", [])
        if str(f.get("level", "")).lower() != "info"
    ]
    return {
        "status": "PASS" if (rc == 0 and errors == 0 and warnings == 0) else "FAIL",
        "errors": errors,
        "warnings": warnings,
        "info": info,
        "issues": issues,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description=(__doc__ or ""))
    parser.add_argument("--desk-root", type=Path, default=None, help="Target workspace root directory.")
    parser.add_argument("--check-samples", action="store_true", help="Also audit CSV ledgers in samples/ and inbox/체험샘플/.")
    parser.add_argument("--allow-gitless", action="store_true", help="Allow Gitless Mode (.desk/mode.json).")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report only.")
    args = parser.parse_args()

    desk_root = detect_desk_root(args.desk_root)
    allow_gitless = args.allow_gitless or is_gitless_desk(desk_root) or (
        (desk_root / "scripts" / "provision_desk.py").is_file() and not (desk_root / ".git").is_dir()
    )

    raw_chk = _invoke_check_desk(desk_root, ["--allow-gitless"] if allow_gitless else [])
    c1 = check_1_harness(desk_root, allow_gitless=allow_gitless, precomputed=raw_chk)
    parsed_chk = raw_chk[1]
    precomputed_r_e1 = (
        parsed_chk.get("zero_outbound_network")
        if isinstance(parsed_chk, dict) and isinstance(parsed_chk.get("zero_outbound_network"), dict)
        else None
    )
    c2 = check_2_zero_network(desk_root, precomputed_r_e1=precomputed_r_e1)
    c3 = check_3_pii_and_secrets(desk_root)
    c4 = check_4_legal_disclaimers(desk_root)
    c5 = check_5_financial_csvs(desk_root, check_samples=args.check_samples)
    c6 = check_6_okf_bundle(desk_root)

    checks = {
        "harness_and_links": c1,
        "zero_outbound_network": c2,
        "pii_and_secrets": c3,
        "legal_disclaimers": c4,
        "financial_csv_math": c5,
        "okf_validation": c6,
    }
    failing = [name for name, res in checks.items() if res["status"] != "PASS"]
    report = {
        "desk_root": str(desk_root),
        "overall_pass": len(failing) == 0,
        "worklog_gate": "disabled_by_design (R-E6: No MISSING_WORKLOG)",
        "failing_checks": failing,
        "checks": checks,
    }

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"=== Executive Desk Cross-Audit ({desk_root.name}) ===")
        labels = [
            ("1. Harness, Links & Settings", c1),
            ("2. Zero-Outbound-Network (R-E1)", c2),
            ("3. Deep PII & Secret Scan", c3),
            ("4. Legal/Labor Disclaimer Check", c4),
            ("5. Financial CSV Ledger Math", c5),
            ("6. OKF v0.3 Bundle Validation", c6),
        ]
        for label, res in labels:
            print(f"  [{res['status']}] {label}")
            for issue in res.get("issues", []):
                print(f"         - {issue}")
        print("------------------------------------------------------------")
        print(f"CROSS-AUDIT RESULT : {'PASS (Exit Code 0)' if report['overall_pass'] else 'FAIL (Exit Code 1)'}")

    return 0 if report["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
