#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Deterministic 6-Check Cross-Audit Runner (cross-audit, executive-desk-template v1.1.0).

100% stdlib, zero outbound data exfiltration (R-E1). Explicitly NEVER checks or fails on MISSING_WORKLOG.
Hardened against Hangul-particle PII bypass, non-UTF-8 (CP949/UTF-16) exports, CSV formula
injection, expanded R-E1 Python/shell/web vectors, and legal/labor disclaimer omissions.
Note: R-E1 is a defense-in-depth static guardrail for non-developer executive desks (not an OS/VM runtime sandbox);
deliberate adversarial evasion (e.g., _ctypes, combined short flags like -Ic/-lc, runtime string assembly via
"".join/f-strings, or command strings stored in variables) is accepted residual risk under this model.
"""

from __future__ import annotations

import argparse
import ast
import csv
import html
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

DISCLAIMER_MARKER = "⚠️ [AI 사전 점검 고지]"
FORBIDDEN_LEGACY_HOST = ".".join(("desk", "maskit", "info"))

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

FORBIDDEN_PY_MODULES = {
    "urllib",
    "urllib3",
    "http.client",
    "http.server",
    "http.cookiejar",
    "wsgiref",
    "importlib",
    "builtins",
    "runpy",
    "operator.attrgetter",
    "operator.methodcaller",
    "operator.itemgetter",
    "_socket",
    "_ssl",
    "ctypes",
    "pty",
    "multiprocessing.managers",
    "email.utils",
    "socket",
    "socketserver",
    "ssl",
    "asyncio",
    "telnetlib",
    "imaplib",
    "poplib",
    "nntplib",
    "ftplib",
    "smtplib",
    "xmlrpc",
    "requests",
    "httpx",
    "aiohttp",
    "websocket",
    "websockets",
    "pycurl",
    "paramiko",
    "webbrowser",
    "logging.handlers",
    "multiprocessing.connection",
}

ALLOWED_PYYAML_SCRIPT_PATHS = frozenset({
    ".agents/skills/okf-consume/scripts/scan.py",
    ".agents/skills/okf-generate/scripts/validate.py",
    ".agents/skills/okf-garden/scripts/audit_okf.py",
    ".agents/skills/okf-garden/scripts/move_okf.py",
    ".claude/skills/okf-consume/scripts/scan.py",
    ".claude/skills/okf-generate/scripts/validate.py",
    ".claude/skills/okf-garden/scripts/audit_okf.py",
    ".claude/skills/okf-garden/scripts/move_okf.py",
})
ALLOWED_PYYAML_LOCK_PATHS = frozenset(f"{p}.lock" for p in ALLOWED_PYYAML_SCRIPT_PATHS)
ALLOWED_OKF_DEPS = ["pyyaml==6.0.5"]
ALLOWED_PEP723_KEYS = frozenset({"requires-python", "dependencies"})
ALLOWED_LOCK_URL_PREFIXES = ("https://pypi.org/simple", "https://files.pythonhosted.org/")
SUSPICIOUS_URL_PREFIXES = ("http://", "https://", "ftp://", "git+", "file://", "ssh://")
PEP723_BLOCK_RE = re.compile(r"(?m)^# /// script[ \t]*\n((?:#(?:[ \t].*)?\n)*?)# ///[ \t]*$")
PEP723_OPEN_RE = re.compile(r"(?m)^# /// script[ \t]*$")
SHEBANG_FORBIDDEN_RE = re.compile(
    r"(?:--with\b|--index(?:-url)?\b|--default-index\b|--extra-index-url\b|--find-links\b"
    r"|(?:^|\s)-(?:w|i|f)\S*|\buv(?:\.exe)?\s+tool\s+(?:run|install)\b|\b(?:uvx|npx|bunx|pipx)\b)",
    re.IGNORECASE,
)
SHEBANG_PY_OR_UV_RE = re.compile(r"(?:python|(?:^|[\s/])uvx?(?=$|\s))", re.IGNORECASE)
UV_TOML_FORBIDDEN_KEYS = frozenset({"index-url", "default-index", "extra-index-url", "find-links", "index"})
PYPROJECT_UV_FORBIDDEN_KEYS = frozenset({"index-url", "default-index", "extra-index-url", "find-links", "index", "sources"})
BENIGN_HEREDOC_RE = re.compile(
    r"""^\s*(?:cat|echo|printf)(?:\s+>&[12])?\s*<<-?\s*(['"])([A-Za-z0-9_]+)\1(?:\s+>&[12])?\s*$"""
)
SUBPROCESS_INLINE_EXEC_RE = re.compile(r"(?:^|\s)-c(?:\s|$)")
SUBPROCESS_UV_RUN_FLAG_RE = re.compile(
    r"^(?:--with(?:=.*)?|-w\S*|--index(?:-url)?(?:=.*)?|--default-index(?:=.*)?|--extra-index-url(?:=.*)?|--find-links(?:=.*)?|-i\S*|-f\S*)$",
    re.IGNORECASE,
)
FORBIDDEN_AST_NAMES = frozenset({"__builtins__", "__import__", "eval", "exec", "compile", "globals", "vars"})
FORBIDDEN_NET_ATTRS = frozenset({
    "__import__",
    "import_module",
    "__builtins__",
    "__dict__",
    "modules",
    "urlopen",
    "urlretrieve",
    "build_opener",
    "HTTPConnection",
    "HTTPSConnection",
    "create_connection",
    "attrgetter",
    "methodcaller",
    "itemgetter",
})
FORBIDDEN_URLLIB_SUBATTRS = frozenset({"request", "error", "response"})
FORBIDDEN_BUILTINS_IMPORTS = frozenset({"eval", "exec", "__import__", "compile"})
FORBIDDEN_GETATTR_NAMES = frozenset({
    "__import__",
    "import_module",
    "__builtins__",
    "__dict__",
    "modules",
    "eval",
    "exec",
    "compile",
    "urlopen",
    "urlretrieve",
    "build_opener",
    "request",
    "error",
    "response",
    "client",
    "HTTPConnection",
    "HTTPSConnection",
    "create_connection",
    "run",
    "Popen",
    "call",
    "check_call",
    "check_output",
    "getoutput",
    "getstatusoutput",
    "system",
    "popen",
})
SUBPROCESS_EXEC_FUNCS = frozenset({"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"})

SUBPROCESS_NET_RE = re.compile(
    r"(?:\b(?:curl|wget|nc|ncat|netcat|scp|sftp|rsync|ssh|ftp|uvx|npx|bunx|pipx|certutil|bitsadmin|Invoke-WebRequest|Invoke-RestMethod|Start-BitsTransfer|irm|iwr)(?:\.exe|\.cmd|\.bat)?\b"
    r"|\bNet\.WebClient\b"
    r"|\bpip3?(?:\.exe)?\s+install\b"
    r"|\bnpm(?:\.cmd|\.exe)?\s+(?:i|install|ci|exec)\b"
    r"|\bpnpm(?:\.cmd|\.exe)?\s+(?:i|install|add|dlx)\b"
    r"|\byarn(?:\.cmd|\.exe)?\s+(?:install|add|dlx)\b"
    r"|\buv(?:\.exe)?\s+(?:pip\s+install|tool\s+(?:run|install)|add|sync)\b"
    r"""|(?:(?:\buv(?:\.exe)?|["']?\$\{?[A-Za-z_][A-Za-z0-9_]*\}?["']?)\s+run\b[^\n]*(?:--with\b|--index(?:-url)?\b|--default-index\b|--extra-index-url\b|--find-links\b|(?:^|\s)-(?:w|i|f)\S*))"""
    r"|\bUV_(?:INDEX_URL|DEFAULT_INDEX|EXTRA_INDEX_URL|FIND_LINKS|INDEX)\s*="
    r"|https?://|wss?://|ftp://|/dev/tcp/)",
    re.IGNORECASE,
)

SHELL_NET_RE = re.compile(
    r"""(?:^|[\s;|&`(/\\"'])(?:curl|wget|nc|ncat|netcat|scp|sftp|rsync|ssh|ftp|uvx|npx|bunx|pipx|certutil|bitsadmin|Invoke-WebRequest|Invoke-RestMethod|Start-BitsTransfer|irm|iwr)(?:\.exe|\.cmd|\.bat)?['"]?(?=$|[\s;|&)`])"""
    r"""|\bNet\.WebClient\b"""
    r"""|(?:^|[\s;|&`(/\\"'])(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?['"]?(?=\s)[^|;&\n]*\s-c(?:\s|$)"""
    r"""|(?:^|[\s;|&`(/\\"'])node(?:\.exe)?['"]?(?=\s)[^|;&\n]*\s(?:-(?:e|p)|--(?:eval|print))(?:\s|=|$)"""
    r"""|(?:^|[\s;|&`(/\\"'])(?:perl|ruby)(?:\.exe)?['"]?(?=\s)[^|;&\n]*\s-[eE](?:\s|$)"""
    r"""|(?:^|[\s;|&`(/\\"'])pip3?(?:\.exe)?['"]?\s+install\b"""
    r"""|(?:^|[\s;|&`(/\\"'])npm(?:\.cmd|\.exe)?['"]?\s+(?:i|install|ci|exec)\b"""
    r"""|(?:^|[\s;|&`(/\\"'])pnpm(?:\.cmd|\.exe)?['"]?\s+(?:i|install|add|dlx)\b"""
    r"""|(?:^|[\s;|&`(/\\"'])yarn(?:\.cmd|\.exe)?['"]?\s+(?:install|add|dlx)\b"""
    r"""|(?:^|[\s;|&`(/\\"'])uv(?:\.exe)?['"]?\s+(?:pip\s+install|tool\s+(?:run|install)|add|sync)\b"""
    r"""|(?:(?:(?:^|[\s;|&`(/\\"'])uv(?:\.exe)?['"]?|["']?\$\{?[A-Za-z_][A-Za-z0-9_]*\}?["']?)\s+run\b[^|;&\n]*(?:--with\b|--index(?:-url)?\b|--default-index\b|--extra-index-url\b|--find-links\b|(?:^|\s)-(?:w|i|f)\S*))"""
    r"""|\bUV_(?:INDEX_URL|DEFAULT_INDEX|EXTRA_INDEX_URL|FIND_LINKS|INDEX)\s*="""
    r"""|/dev/tcp/""",
    re.IGNORECASE,
)

WEB_EXTENSIONS = frozenset({".html", ".htm", ".css", ".js", ".mjs", ".svg"})
SHELL_EXTENSIONS = frozenset({".sh", ".bash", ".zsh", ".ps1", ".cmd", ".bat", ".command"})
FORCE_TEXT_EXTENSIONS = WEB_EXTENSIONS | SHELL_EXTENSIONS | {".py", ".pyw"}
ALLOWED_ANCHOR_RE = re.compile(r"<a\b(?![^>]*\bping\s*=)[^>]*>", re.IGNORECASE | re.DOTALL)
ANCHOR_HREF_RE = re.compile(r"""(\bhref\s*=\s*)(?:"https?://[^"]*"|'https?://[^']*'|https?://[^\s>]+)""", re.IGNORECASE)
WEB_ATTR_URL_RE = re.compile(
    r"""\b(?:src|href|data|action|poster|ping|formaction|background)\s*=\s*["']?\s*(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""",
    re.IGNORECASE,
)
WEB_SRCSET_RE = re.compile(r"""\bsrcset\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.IGNORECASE | re.DOTALL)
WEB_URL_TOKEN_RE = re.compile(r"""^(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""", re.IGNORECASE)
WEB_META_REFRESH_RE = re.compile(
    r"""<meta\b[^>]*?\burl\s*=\s*["']?\s*(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""",
    re.IGNORECASE | re.DOTALL,
)
WEB_CSS_URL_RE = re.compile(r"""url\(\s*["']?\s*(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""", re.IGNORECASE)
WEB_CSS_IMPORT_RE = re.compile(r"""@import\s+(?:url\(\s*)?["']?\s*(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""", re.IGNORECASE)
WEB_JS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("JS fetch() call", re.compile(r"\bfetch\s*\(")),
    ("JS XMLHttpRequest reference", re.compile(r"\bXMLHttpRequest\b")),
    ("JS sendBeacon reference", re.compile(r"\bsendBeacon\b")),
    ("JS WebSocket/EventSource call", re.compile(r"\b(?:WebSocket|EventSource)\s*\(")),
    ("JS dynamic network import()", re.compile(r"""\bimport\s*\(\s*["'`]\s*(?:https?:)?//[A-Za-z0-9]""", re.IGNORECASE)),
    (
        "JS static ES-module external from import/export",
        re.compile(r"""\b(?:import|export)\b[^;\n]{0,200}\bfrom\s*["'`]\s*(?:https?:|wss?:)?//[A-Za-z0-9]""", re.IGNORECASE),
    ),
    (
        "JS static side-effect external import",
        re.compile(r"""\bimport\s*["'`]\s*(?:https?:|wss?:)?//[A-Za-z0-9]""", re.IGNORECASE),
    ),
    ("JS Image/.src external URL assignment", re.compile(r"""\.src\s*=\s*["'`]\s*(?:https?:)?//[A-Za-z0-9]""", re.IGNORECASE)),
]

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
    force_text = (
        ext in FORCE_TEXT_EXTENSIONS
        or rel_posix.startswith("scripts/hooks/")
        or fp.name.lower() in {"uv.toml", "pyproject.toml"}
    )
    if b"\x00" in raw[:8192]:
        if not force_text:
            return None
        raw = raw.replace(b"\x00", b"")
    elif force_text and b"\x00" in raw:
        raw = raw.replace(b"\x00", b"")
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
    for name in (".env", ".env.local"):
        for pair in parse_env_secrets(desk_root / name):
            if pair not in seen:
                seen.add(pair)
                out.append(pair)
    return out


def check_1_harness(desk_root: Path, allow_gitless: bool) -> dict[str, Any]:
    chk = desk_root / "scripts" / "check_desk.py"
    if not chk.is_file():
        return {"status": "FAIL", "issues": ["scripts/check_desk.py is missing."]}
    cmd = [sys.executable, str(chk), "--json"]
    if allow_gitless:
        cmd.append("--allow-gitless")
    rc, out, err = run_cmd(cmd, desk_root)
    try:
        parsed = json.loads(out)
    except json.JSONDecodeError:
        return {"status": "FAIL", "issues": [f"check_desk.py invalid output (exit {rc}): {(err or out).strip()}"]}

    issues: list[str] = []
    if not parsed.get("overall_pass"):
        for sec in parsed.get("failing_sections", []):
            sec_obj = parsed.get(sec, {})
            sec_issues = sec_obj.get("issues") or sec_obj.get("missing") or [sec_obj.get("detail", "failed")]
            for item in sec_issues:
                issues.append(f"[{sec}] {item}")
    return {"status": "PASS" if (rc == 0 and not issues) else "FAIL", "issues": issues}


def _matches_forbidden_mod(mod: str) -> bool:
    return any(mod == fb or mod.startswith(f"{fb}.") for fb in FORBIDDEN_PY_MODULES)


def _is_allowed_urllib_parse(kind: str, base: str, alias_name: str = "") -> bool:
    if kind == "import":
        return base == "urllib.parse"
    if kind == "import_from":
        if base == "urllib.parse":
            return bool(alias_name) and alias_name != "*" and not alias_name.startswith("_")
        if base == "urllib":
            return alias_name == "parse"
    return False


def _audit_script_shebang(rel_posix: str, source: str) -> list[str]:
    norm = source.replace("\r\n", "\n")
    first_line = norm.splitlines()[0] if norm else ""
    if first_line.startswith("#!") and SHEBANG_FORBIDDEN_RE.search(first_line):
        return [f"{rel_posix}:1: R-E1 forbidden shebang runner/flag ({first_line.strip()})."]
    return []


def _audit_uv_toml_text(rel_posix: str, raw_text: str) -> list[str]:
    issues: list[str] = []
    try:
        parsed = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as exc:
        return [f"{rel_posix}: R-E1 invalid uv.toml TOML ({exc})."]

    def _walk(val: Any, path: str = "") -> None:
        if isinstance(val, dict):
            for k, v in val.items():
                cur = f"{path}.{k}" if path else str(k)
                if str(k).lower() in UV_TOML_FORBIDDEN_KEYS:
                    issues.append(f"{rel_posix}: R-E1 forbidden uv.toml index redirect key ({cur}).")
                _walk(v, cur)
        elif isinstance(val, list):
            for idx, item in enumerate(val):
                _walk(item, f"{path}[{idx}]")

    _walk(parsed)
    return issues


def _audit_pyproject_toml_text(rel_posix: str, raw_text: str) -> list[str]:
    issues: list[str] = []
    try:
        parsed = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as exc:
        return [f"{rel_posix}: R-E1 invalid pyproject.toml TOML ({exc})."]

    tool_val = next((v for k, v in parsed.items() if str(k).lower() == "tool"), None)
    if not isinstance(tool_val, dict):
        return issues
    uv_val = next((v for k, v in tool_val.items() if str(k).lower() == "uv"), None)
    if uv_val is None:
        return issues

    def _walk(val: Any, path: str = "tool.uv") -> None:
        if isinstance(val, dict):
            for k, v in val.items():
                cur = f"{path}.{k}"
                if str(k).lower() in PYPROJECT_UV_FORBIDDEN_KEYS:
                    issues.append(f"{rel_posix}: R-E1 forbidden pyproject.toml uv redirect key ({cur}).")
                _walk(v, cur)
        elif isinstance(val, list):
            for idx, item in enumerate(val):
                _walk(item, f"{path}[{idx}]")

    _walk(uv_val)
    return issues


def _audit_uv_lockfile_text(lock_rel: str, raw_text: str) -> list[str]:
    issues: list[str] = []
    try:
        lock_data = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as exc:
        return [f"{lock_rel}: R-E1 invalid uv lockfile TOML ({exc})."]

    packages = lock_data.get("package")
    if not isinstance(packages, list) or not packages:
        return [f"{lock_rel}: R-E1 uv lockfile missing valid [[package]] entries."]

    found_pyyaml = False
    for pkg in packages:
        if not isinstance(pkg, dict):
            issues.append(f"{lock_rel}: R-E1 invalid package entry in uv lockfile.")
            continue
        src = pkg.get("source")
        if isinstance(src, dict) and src == {"virtual": "."}:
            continue
        name = str(pkg.get("name", "")).lower()
        ver = str(pkg.get("version", ""))
        if name != "pyyaml" or ver != "6.0.5":
            issues.append(
                f"{lock_rel}: R-E1 unauthorized package in uv lockfile ({name!r}=={ver!r}; only pyyaml==6.0.5 allowed)."
            )
            continue
        found_pyyaml = True
        if src != {"registry": "https://pypi.org/simple"}:
            issues.append(f"{lock_rel}: R-E1 unauthorized package source in uv lockfile ({src!r}).")

    if not found_pyyaml:
        issues.append(f"{lock_rel}: R-E1 uv lockfile missing pinned pyyaml==6.0.5 entry.")

    def _walk_lock(val: Any, key_path: str = "") -> None:
        if isinstance(val, dict):
            for k, v in val.items():
                cur = f"{key_path}.{k}" if key_path else str(k)
                if k in {"url", "registry", "git", "direct", "index"}:
                    if not isinstance(v, str) or not v.startswith(ALLOWED_LOCK_URL_PREFIXES):
                        issues.append(f"{lock_rel}: R-E1 unauthorized lockfile URL/source ({cur}={v!r}).")
                elif k in {"path", "directory", "editable"}:
                    issues.append(f"{lock_rel}: R-E1 unauthorized local/editable source ({cur}={v!r}).")
                elif isinstance(v, str) and v.lower().startswith(SUSPICIOUS_URL_PREFIXES):
                    if not v.startswith(ALLOWED_LOCK_URL_PREFIXES):
                        issues.append(f"{lock_rel}: R-E1 unauthorized lockfile URL ({cur}={v!r}).")
                _walk_lock(v, cur)
        elif isinstance(val, list):
            for idx, item in enumerate(val):
                cur = f"{key_path}[{idx}]"
                if isinstance(item, str) and item.lower().startswith(SUSPICIOUS_URL_PREFIXES):
                    if not item.startswith(ALLOWED_LOCK_URL_PREFIXES):
                        issues.append(f"{lock_rel}: R-E1 unauthorized lockfile URL ({cur}={item!r}).")
                _walk_lock(item, cur)

    _walk_lock(lock_data)
    return issues


def _audit_uv_lockfile(rel_posix: str, lock_path: Path) -> list[str]:
    lock_rel = f"{rel_posix}.lock"
    try:
        raw_text = lock_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{lock_rel}: R-E1 unreadable uv lockfile ({exc})."]
    return _audit_uv_lockfile_text(lock_rel, raw_text)


def _audit_pep723_dependencies(rel_posix: str, source: str, desk_root: Path | None) -> list[str]:
    issues: list[str] = []
    norm_source = source.replace("\r\n", "\n")
    matches = list(PEP723_BLOCK_RE.finditer(norm_source))
    open_markers = PEP723_OPEN_RE.findall(norm_source)
    if len(open_markers) != len(matches):
        issues.append(f"{rel_posix}: R-E1 malformed or unclosed PEP 723 script metadata block.")

    for match in matches:
        toml_lines: list[str] = []
        for raw_ln in match.group(1).splitlines():
            if raw_ln.startswith("# ") or raw_ln.startswith("#\t"):
                toml_lines.append(raw_ln[2:])
            elif raw_ln.startswith("#"):
                toml_lines.append(raw_ln[1:])
            else:
                toml_lines.append(raw_ln)
        try:
            parsed = tomllib.loads("\n".join(toml_lines))
        except tomllib.TOMLDecodeError as exc:
            issues.append(f"{rel_posix}: R-E1 invalid PEP 723 TOML metadata ({exc}).")
            continue
        extra_keys = sorted(set(parsed.keys()) - ALLOWED_PEP723_KEYS)
        if extra_keys:
            issues.append(
                f"{rel_posix}: R-E1 unauthorized PEP 723 metadata key(s) ({extra_keys!r}; "
                "only requires-python and dependencies are allowed)."
            )
        deps = parsed.get("dependencies", [])
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            issues.append(f"{rel_posix}: R-E1 invalid PEP 723 dependencies field ({deps!r}).")
            continue
        deps_clean = [d.strip() for d in deps]
        if rel_posix in ALLOWED_PYYAML_SCRIPT_PATHS:
            if deps_clean not in ([], ALLOWED_OKF_DEPS):
                issues.append(
                    f"{rel_posix}: R-E1 unauthorized PEP 723 dependencies in allowlisted OKF script ({deps_clean!r})."
                )
            elif deps_clean == ALLOWED_OKF_DEPS and desk_root is not None:
                lock_path = desk_root / f"{rel_posix}.lock"
                if not lock_path.is_file():
                    issues.append(f"{rel_posix}: R-E1 missing sibling uv lockfile ({rel_posix}.lock).")
                else:
                    issues.extend(_audit_uv_lockfile(rel_posix, lock_path))
        else:
            if deps_clean:
                issues.append(
                    f"{rel_posix}: R-E1 unauthorized PEP 723 dependencies ({deps_clean!r}; "
                    "only allowlisted OKF v0.3 scripts may declare pyyaml==6.0.5)."
                )
    return issues


def _bind_ast_target(
    tgt: ast.expr,
    val: ast.expr,
    mod_aliases: dict[str, str],
    func_aliases: dict[str, str],
    builtin_names: set[str],
) -> None:
    if isinstance(tgt, ast.Name):
        if isinstance(val, ast.Name):
            if val.id in mod_aliases:
                mod_aliases[tgt.id] = mod_aliases[val.id]
            if val.id in func_aliases:
                func_aliases[tgt.id] = func_aliases[val.id]
            elif val.id in builtin_names:
                func_aliases[tgt.id] = f"builtins.{val.id}"
        elif isinstance(val, ast.Attribute) and isinstance(val.value, ast.Name):
            if val.value.id in mod_aliases:
                func_aliases[tgt.id] = f"{mod_aliases[val.value.id]}.{val.attr}"
    elif isinstance(tgt, (ast.Tuple, ast.List)) and isinstance(val, (ast.Tuple, ast.List)):
        if len(tgt.elts) == len(val.elts):
            for t_el, v_el in zip(tgt.elts, val.elts):
                _bind_ast_target(t_el, v_el, mod_aliases, func_aliases, builtin_names)


def _collect_ast_bindings(tree: ast.AST) -> tuple[dict[str, str], dict[str, str]]:
    tracked_mods = ("urllib", "subprocess", "os", "importlib", "builtins", "__builtins__", "sys", "http", "operator")
    mod_aliases: dict[str, str] = {m: m for m in tracked_mods}
    func_aliases: dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    mod_aliases[alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    mod_aliases[top] = top
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if base:
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    local = alias.asname or alias.name
                    func_aliases[local] = f"{base}.{alias.name}"

    builtin_names = {"getattr", "__import__", "eval", "exec", "compile"}
    for _ in range(2):
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    _bind_ast_target(tgt, node.value, mod_aliases, func_aliases, builtin_names)
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                _bind_ast_target(node.target, node.value, mod_aliases, func_aliases, builtin_names)
            elif isinstance(node, ast.NamedExpr):
                _bind_ast_target(node.target, node.value, mod_aliases, func_aliases, builtin_names)

    return mod_aliases, func_aliases


def _is_sys_modules_expr(expr: ast.expr, mod_aliases: dict[str, str], func_aliases: dict[str, str]) -> bool:
    if isinstance(expr, ast.Attribute) and expr.attr == "modules":
        if isinstance(expr.value, ast.Name) and mod_aliases.get(expr.value.id) == "sys":
            return True
    if isinstance(expr, ast.Name) and func_aliases.get(expr.id) == "sys.modules":
        return True
    return False


def _resolve_call_target(
    fn: ast.expr,
    mod_aliases: dict[str, str],
    func_aliases: dict[str, str],
) -> tuple[str, str]:
    while isinstance(fn, ast.NamedExpr):
        fn = fn.value
    if isinstance(fn, ast.Name):
        if fn.id in func_aliases:
            return "resolved", func_aliases[fn.id]
        if fn.id in {"eval", "exec", "__import__", "getattr", "compile"}:
            return "resolved", f"builtins.{fn.id}"
        return "name", fn.id
    if isinstance(fn, ast.Attribute):
        if isinstance(fn.value, ast.Name) and fn.value.id in mod_aliases:
            return "resolved", f"{mod_aliases[fn.value.id]}.{fn.attr}"
        if _is_sys_modules_expr(fn.value, mod_aliases, func_aliases) and fn.attr in {"get", "setdefault", "pop"}:
            return "sys_modules_method", fn.attr
        return "attr", fn.attr
    if isinstance(fn, ast.Subscript):
        return "subscript_call", ""
    if isinstance(fn, ast.Call):
        return "indirect_call", ""
    return "other", ""


def _fold_ast_str(expr: ast.AST) -> str | None:
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        left = _fold_ast_str(expr.left)
        right = _fold_ast_str(expr.right)
        if left is not None and right is not None:
            return left + right
    return None


def _iter_ast_strings(node: ast.AST) -> list[str]:
    found: list[str] = []

    def _visit(n: ast.AST) -> None:
        folded = _fold_ast_str(n)
        if folded is not None:
            found.append(folded)
            return
        for child in ast.iter_child_nodes(n):
            _visit(child)

    _visit(node)
    return found


def audit_python_source_network(rel: str, text: str, desk_root: Path | None = None) -> list[str]:
    issues: list[str] = []
    issues.extend(_audit_script_shebang(rel, text))
    issues.extend(_audit_pep723_dependencies(rel, text, desk_root))
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError as exc:
        return [*issues, f"{rel}:{exc.lineno}: Python syntax error ({exc.msg})."]

    mod_aliases, func_aliases = _collect_ast_bindings(tree)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if _matches_forbidden_mod(a.name) and not _is_allowed_urllib_parse("import", a.name):
                    issues.append(f"{rel}:{node.lineno}: forbidden network import ({a.name}).")
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if base == "urllib.parse":
                for a in node.names:
                    if not _is_allowed_urllib_parse("import_from", base, a.name):
                        issues.append(f"{rel}:{node.lineno}: forbidden urllib.parse import (from {base} import {a.name}).")
            elif base == "urllib":
                for a in node.names:
                    if not _is_allowed_urllib_parse("import_from", base, a.name):
                        issues.append(f"{rel}:{node.lineno}: forbidden network import (from {base} import {a.name}).")
            elif base == "builtins":
                for a in node.names:
                    issues.append(f"{rel}:{node.lineno}: forbidden builtins import (from builtins import {a.name}).")
            elif base and _matches_forbidden_mod(base):
                issues.append(f"{rel}:{node.lineno}: forbidden network import (from {base}).")
            else:
                for a in node.names:
                    if base in {"http", "importlib", "subprocess", "os", "operator"} and a.name == "*":
                        issues.append(f"{rel}:{node.lineno}: forbidden wildcard import (from {base} import *).")
                        continue
                    full = f"{base}.{a.name}" if base else a.name
                    if _matches_forbidden_mod(full) and not _is_allowed_urllib_parse("import_from", base, a.name):
                        issues.append(f"{rel}:{node.lineno}: forbidden network import (from {base} import {a.name}).")
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_AST_NAMES:
                issues.append(f"{rel}:{node.lineno}: R-E1 forbidden dynamic identifier ({node.id}).")
        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_NET_ATTRS:
                issues.append(f"{rel}:{node.lineno}: R-E1 forbidden network call attribute: .{node.attr}")
            elif (
                node.attr in FORBIDDEN_URLLIB_SUBATTRS
                and isinstance(node.value, ast.Name)
                and mod_aliases.get(node.value.id) == "urllib"
            ):
                issues.append(f"{rel}:{node.lineno}: R-E1 forbidden urllib submodule access: {node.value.id}.{node.attr}")
            elif (
                node.attr in {"util", "machinery"}
                and isinstance(node.value, ast.Name)
                and mod_aliases.get(node.value.id) == "importlib"
            ):
                issues.append(f"{rel}:{node.lineno}: R-E1 forbidden importlib submodule access: {node.value.id}.{node.attr}")
        elif isinstance(node, ast.Subscript):
            if _is_sys_modules_expr(node.value, mod_aliases, func_aliases):
                if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                    mod_key = node.slice.value
                    if _matches_forbidden_mod(mod_key) and mod_key != "urllib.parse":
                        issues.append(f"{rel}:{node.lineno}: R-E1 forbidden sys.modules lookup ({mod_key!r}).")
                else:
                    issues.append(f"{rel}:{node.lineno}: R-E1 non-constant sys.modules subscript prohibited.")
        elif isinstance(node, ast.Call):
            fn = node.func
            while isinstance(fn, ast.NamedExpr):
                fn = fn.value
            if isinstance(fn, ast.Subscript):
                issues.append(f"{rel}:{node.lineno}: R-E1 indirect subscript call prohibited.")
                continue
            if isinstance(fn, ast.Call):
                inner_fn = fn.func
                while isinstance(inner_fn, ast.NamedExpr):
                    inner_fn = inner_fn.value
                if isinstance(inner_fn, ast.Call):
                    issues.append(f"{rel}:{node.lineno}: R-E1 chained dynamic call prohibited.")
                    continue
                inner_kind, inner_canon = _resolve_call_target(inner_fn, mod_aliases, func_aliases)
                if inner_canon in {
                    "builtins.getattr",
                    "builtins.__import__",
                    "importlib.import_module",
                    "operator.attrgetter",
                    "operator.methodcaller",
                    "operator.itemgetter",
                } or (
                    inner_kind in {"name", "attr"}
                    and inner_canon in {"getattr", "__import__", "import_module", "attrgetter", "methodcaller", "itemgetter"}
                ):
                    issues.append(f"{rel}:{node.lineno}: R-E1 indirect dynamic call via {inner_canon}()() prohibited.")
                continue

            kind, canon = _resolve_call_target(fn, mod_aliases, func_aliases)
            if canon in {"builtins.eval", "builtins.exec", "builtins.compile"} or (
                kind in {"name", "attr"} and canon in {"eval", "exec", "compile"}
            ):
                issues.append(f"{rel}:{node.lineno}: forbidden dynamic execution ({canon}).")
            elif kind == "sys_modules_method":
                key_node = node.args[0] if node.args else next((kw.value for kw in node.keywords if kw.arg == "key"), None)
                if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
                    if _matches_forbidden_mod(key_node.value) and key_node.value != "urllib.parse":
                        issues.append(f"{rel}:{node.lineno}: R-E1 forbidden sys.modules.{canon}() lookup ({key_node.value!r}).")
                else:
                    issues.append(f"{rel}:{node.lineno}: R-E1 non-constant sys.modules.{canon}() lookup prohibited.")
            elif canon in {"builtins.__import__", "importlib.import_module"} or (
                kind in {"name", "attr"} and canon in {"__import__", "import_module"}
            ):
                name_node = node.args[0] if node.args else next((kw.value for kw in node.keywords if kw.arg == "name"), None)
                pkg_node = (
                    node.args[1]
                    if len(node.args) >= 2
                    else next((kw.value for kw in node.keywords if kw.arg == "package"), None)
                )
                if not (isinstance(name_node, ast.Constant) and isinstance(name_node.value, str)):
                    issues.append(f"{rel}:{node.lineno}: non-constant dynamic import prohibited ({canon}).")
                else:
                    target_mod = name_node.value
                    pkg_str: str | None = None
                    if pkg_node is not None:
                        if isinstance(pkg_node, ast.Constant) and pkg_node.value is None:
                            pkg_str = None
                        elif isinstance(pkg_node, ast.Constant) and isinstance(pkg_node.value, str):
                            pkg_str = pkg_node.value
                            if _matches_forbidden_mod(pkg_str):
                                issues.append(f"{rel}:{node.lineno}: forbidden dynamic import package ({pkg_str!r}).")
                            resolved = f"{pkg_str}.{target_mod.lstrip('.')}" if target_mod.startswith(".") else target_mod
                            if _matches_forbidden_mod(resolved) and resolved != "urllib.parse":
                                issues.append(f"{rel}:{node.lineno}: forbidden dynamic import ({resolved!r}).")
                        else:
                            issues.append(f"{rel}:{node.lineno}: non-constant dynamic import package prohibited ({canon}).")
                    if target_mod.startswith(".") and not pkg_str:
                        issues.append(f"{rel}:{node.lineno}: relative dynamic import without safe constant package ({target_mod!r}).")
                    if _matches_forbidden_mod(target_mod):
                        issues.append(f"{rel}:{node.lineno}: forbidden dynamic import ({target_mod!r}).")
            elif canon == "builtins.getattr" or (kind in {"name", "attr"} and canon == "getattr"):
                attr_node = node.args[1] if len(node.args) >= 2 else None
                if (
                    attr_node is None
                    or isinstance(attr_node, ast.Starred)
                    or not (isinstance(attr_node, ast.Constant) and isinstance(attr_node.value, str))
                ):
                    issues.append(f"{rel}:{node.lineno}: R-E1 dynamic/non-constant getattr() prohibited.")
                else:
                    attr_val = attr_node.value
                    if attr_val in FORBIDDEN_GETATTR_NAMES or attr_val.startswith(("exec", "spawn", "posix_spawn")):
                        issues.append(f"{rel}:{node.lineno}: R-E1 forbidden getattr() lookup ({attr_val!r}).")
            else:
                is_subproc = False
                if kind == "resolved":
                    if canon.startswith("subprocess.") and canon.split(".", 1)[1] in SUBPROCESS_EXEC_FUNCS:
                        is_subproc = True
                    elif canon.startswith("os."):
                        os_fn = canon.split(".", 1)[1]
                        if os_fn in {"system", "popen"} or os_fn.startswith(("exec", "spawn", "posix_spawn")):
                            is_subproc = True
                if is_subproc:
                    str_args = _iter_ast_strings(node)
                    joined_args = " ".join(str_args)
                    if any(SUBPROCESS_NET_RE.search(s) for s in str_args) or (
                        joined_args and SUBPROCESS_NET_RE.search(joined_args)
                    ):
                        issues.append(f"{rel}:{node.lineno}: forbidden network command/URL in subprocess/os call.")
                    if any(s == "-c" or SUBPROCESS_INLINE_EXEC_RE.search(s) for s in str_args):
                        issues.append(f"{rel}:{node.lineno}: R-E1 forbidden inline code execution (-c) in subprocess/os call.")
                    if any(s.strip().lower() == "run" for s in str_args) and any(
                        SUBPROCESS_UV_RUN_FLAG_RE.match(tok) for s in str_args for tok in s.split()
                    ):
                        issues.append(f"{rel}:{node.lineno}: R-E1 forbidden uv run supply-chain flag in subprocess/os call.")
    return issues


def is_python_or_pep723_file(rel: str, text: str) -> bool:
    ext = Path(rel).suffix.lower()
    if ext in {".py", ".pyw"}:
        return True
    norm = text.replace("\r\n", "\n")
    first_line = norm.splitlines()[0] if norm else ""
    if first_line.startswith("#!") and SHEBANG_PY_OR_UV_RE.search(first_line):
        return True
    if PEP723_OPEN_RE.search(norm):
        return True
    return False


def is_shell_file(rel: str, text: str) -> bool:
    ext = Path(rel).suffix.lower()
    if ext in SHELL_EXTENSIONS or rel.startswith("scripts/hooks/"):
        return True
    if ext == "":
        first_line = text.splitlines()[0] if text else ""
        if first_line.startswith("#!") and any(
            sh in first_line for sh in ("/sh", "/bash", "/zsh", "env sh", "env bash", "env zsh")
        ):
            return True
    return False


def audit_shell_source_network(rel: str, text: str) -> list[str]:
    issues: list[str] = []
    issues.extend(_audit_script_shebang(rel, text))
    lines = text.replace("\r\n", "\n").splitlines()
    in_hd: str | None = None
    pending_lno: int | None = None
    pending_parts: list[str] = []

    def _flush_pending() -> None:
        nonlocal pending_lno, pending_parts
        if pending_parts and pending_lno is not None:
            logical_line = " ".join(pending_parts)
            if SHELL_NET_RE.search(logical_line):
                issues.append(f"{rel}:{pending_lno}: forbidden shell network command.")
        pending_lno = None
        pending_parts = []

    for lno, ln in enumerate(lines, 1):
        if in_hd is not None:
            if ln.strip() == in_hd:
                in_hd = None
            continue
        if pending_lno is None:
            if not ln.strip() or ln.strip().startswith("#"):
                continue
            m_hd = BENIGN_HEREDOC_RE.match(ln)
            if m_hd:
                in_hd = m_hd.group(2)
                continue
            pending_lno = lno
        ln_clean = ln.rstrip("\r")
        if ln_clean.endswith("\\") and (len(ln_clean) - len(ln_clean.rstrip("\\"))) % 2 == 1:
            pending_parts.append(ln_clean[:-1])
            continue
        pending_parts.append(ln_clean)
        _flush_pending()
    _flush_pending()
    return issues


def check_2_zero_network(desk_root: Path) -> dict[str, Any]:
    issues: list[str] = []
    py_scanned = 0
    html_scanned = 0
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
            ext = fp.suffix.lower()
            text = decode_scannable_file(fp, rel)
            if text is None:
                continue
            norm_text = text.replace("\r\n", "\n")
            is_py = is_python_or_pep723_file(rel, norm_text)
            is_sh = is_shell_file(rel, norm_text)
            if FORBIDDEN_LEGACY_HOST in text.lower():
                issues.append(f"{rel}: prohibited legacy remote host detected.")
            if fp.name.lower() == "uv.toml":
                issues.extend(_audit_uv_toml_text(rel, norm_text))
            elif fp.name.lower() == "pyproject.toml":
                issues.extend(_audit_pyproject_toml_text(rel, norm_text))

            if is_py:
                py_scanned += 1
                issues.extend(audit_python_source_network(rel, text, desk_root=desk_root))
            elif ext in WEB_EXTENSIONS:
                html_scanned += 1
                decoded = html.unescape(text)
                scrubbed = (
                    ALLOWED_ANCHOR_RE.sub(lambda m: ANCHOR_HREF_RE.sub(r'\1"#allowed-anchor"', m.group(0)), decoded)
                    if ext in {".html", ".htm", ".svg"}
                    else decoded
                )
                if ext in {".html", ".htm", ".svg"}:
                    if WEB_ATTR_URL_RE.search(scrubbed):
                        issues.append(f"{rel}: forbidden external URL attribute.")
                    for m in WEB_SRCSET_RE.finditer(scrubbed):
                        raw_ss = m.group(1) or m.group(2) or m.group(3) or ""
                        for part in raw_ss.split(","):
                            tok = part.strip().split()[0] if part.strip() else ""
                            if tok and WEB_URL_TOKEN_RE.match(tok):
                                issues.append(f"{rel}: forbidden external URL in srcset.")
                                break
                    if WEB_META_REFRESH_RE.search(scrubbed):
                        issues.append(f"{rel}: forbidden external <meta> refresh URL.")
                if ext in {".html", ".htm", ".css", ".svg"}:
                    if WEB_CSS_URL_RE.search(scrubbed):
                        issues.append(f"{rel}: forbidden external CSS url().")
                    if WEB_CSS_IMPORT_RE.search(scrubbed):
                        issues.append(f"{rel}: forbidden external CSS @import.")
                if ext in {".html", ".htm", ".js", ".mjs", ".svg"}:
                    for label, pat in WEB_JS_PATTERNS:
                        if pat.search(scrubbed):
                            issues.append(f"{rel}: forbidden network JS construct ({label}).")
            elif is_sh:
                issues.extend(audit_shell_source_network(rel, norm_text))
            else:
                issues.extend(_audit_script_shebang(rel, norm_text))

    return {
        "status": "FAIL" if issues else "PASS",
        "py_scanned": py_scanned,
        "html_scanned": html_scanned,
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
            is_local_env = rel_tracked in {".env", ".env.local"} or (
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
            if rel in {".env", ".env.local"} or (rel.startswith(".env.") and rel != ".env.example"):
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

    c1 = check_1_harness(desk_root, allow_gitless=allow_gitless)
    c2 = check_2_zero_network(desk_root)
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
