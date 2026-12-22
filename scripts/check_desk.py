#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Cross-Platform Executive Desk Verifier (executive-desk-template v1.1.0).

Enforces Hard Architectural Invariants (R-E1 ~ R-E8) across Factory Mode,
Active Desk Git Mode, Active Desk Gitless Mode, and Pure-Agent Fallback:

1. Lightweight Runtimes (R-E5 — NO node/pnpm check, uv standard runtime, CLT-safe macOS).
2. Parent & Path Trap Detection (R-E3 — double-ZIP, Temp/.zip, Downloads, Cloud-Sync).
3. Standard Harness Guard & Tri-Agent Linking (R-E2, R-E4, Pure-Agent Fallback aware).
4. No Outbound Data Exfiltration Static Audit (R-E1 — Python AST + subprocess/exec/eval + shell + HTML/CSS/JS/SVG).
   Note: R-E1 is a defense-in-depth static guardrail for non-developer executive desks (not an OS/VM runtime sandbox);
   deliberate adversarial evasion (e.g., _ctypes, combined short flags like -Ic/-lc, runtime string assembly via
   "".join/f-strings, or command strings stored in variables) is accepted residual risk under this model.
5. .claude/settings.json MaskitSec Dual Lock (recursive globs, MCP configs, shell guards).
6. POSIX LF Git Hooks & core.hooksPath verification.
7. MaskitSec Secret, API Token, Korean RRN & Mobile PII Scan (UTF-8 / UTF-16 / CP949 / Latin-1).
8. Strict OKF v0.3 Validation (validate.py kb --strict: 0 error(s), 0 warning(s)).
"""

from __future__ import annotations

import argparse
import ast
import html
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

SKIP_WALK_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
IGNORED_MIRROR_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__"}
ALL_HOOK_NAMES = ("pre-commit", "pre-push", "post-checkout", "post-merge")
FACTORY_INSTALLED_HOOKS = ("pre-commit", "pre-push")
ACTIVE_DESK_INSTALLED_HOOKS = ("pre-commit", "pre-push", "post-checkout", "post-merge")

# Dynamically constructed so static greps across the repository get 0 literal hits
FORBIDDEN_LEGACY_HOST = ".".join(("desk", "maskit", "info"))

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
WEB_CSS_URL_RE = re.compile(
    r"""url\(\s*["']?\s*(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""",
    re.IGNORECASE,
)
WEB_CSS_IMPORT_RE = re.compile(
    r"""@import\s+(?:url\(\s*)?["']?\s*(?:(?:https?|wss?|ftp):)?//[A-Za-z0-9]""",
    re.IGNORECASE,
)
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

CLOUD_SYNC_MARKERS = (
    "onedrive",
    "icloud",
    "mobile documents",
    "library/cloudstorage",
    "dropbox",
    "google drive",
    "my drive",
    "내 드라이브",
    "naver mybox",
    "mybox",
    "box-box",
)

FORBIDDEN_FILE_RE = re.compile(
    r"(^|/)\.env($|\.(?!example$))"
    r"|(^|/)\.agents/mcp_config\.json$"
    r"|(^|/)\.mcp\.json$"
    r"|(^|/)\.codex/config\.toml$"
    r"|(^|/)\.claude/settings\.local\.json$"
    r"|\.(pem|key|p12|pfx)$",
    re.IGNORECASE,
)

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

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

SELF_PATTERN_FILES = {
    "scripts/check_desk.py",
    ".agents/skills/cross-audit/scripts/audit_desk.py",
    ".claude/skills/cross-audit/scripts/audit_desk.py",
}

RUNTIME_HINTS = {
    "windows": {
        "uv": 'powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"',
        "git": "winget install --id Git.Git -e --source winget",
    },
    "darwin": {
        "uv": "curl -LsSf https://astral.sh/uv/install.sh | sh (또는 brew install uv)",
        "git": "xcode-select --install (또는 brew install git)",
    },
    "posix": {
        "uv": "curl -LsSf https://astral.sh/uv/install.sh | sh",
        "git": "패키지 관리자(apt/dnf/brew)로 git 설치",
    },
}

_MACOS_CLT_INSTALLED: bool | None = None
_GIT_BIN_CACHE: str | None | bool = False  # False = uninitialized


def is_factory_mode(desk_root: Path) -> bool:
    return (desk_root / "scripts" / "provision_desk.py").is_file()


def read_desk_mode_json(desk_root: Path) -> dict[str, Any]:
    mode_file = desk_root / ".desk" / "mode.json"
    if not mode_file.is_file():
        return {}
    try:
        data = json.loads(mode_file.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def is_gitless_desk(desk_root: Path) -> bool:
    return read_desk_mode_json(desk_root).get("gitless") is True


def is_pure_agent_fallback_desk(desk_root: Path) -> bool:
    return read_desk_mode_json(desk_root).get("reason") == "pure_agent_fallback"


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


def detect_effective_os(simulate_os: str | None) -> str:
    if simulate_os:
        return simulate_os
    if os.name == "nt":
        return "windows"
    if sys.platform == "darwin":
        return "darwin"
    return "posix"


def is_ignored_mirror_path(rel_parts: tuple[str, ...]) -> bool:
    for part in rel_parts:
        if part in IGNORED_MIRROR_NAMES or part.endswith(".pyc") or part.endswith(".pyo"):
            return True
    return False


def run_cmd(
    cmd: list[str],
    cwd: Path | None = None,
    timeout: int = 15,
    env: dict[str, str] | None = None,
) -> tuple[int, str, str]:
    run_env = dict(os.environ if env is None else env)
    run_env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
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
        return 124, "", f"Timed out after {timeout}s"


def run_cmd_bytes(cmd: list[str], cwd: Path | None = None, timeout: int = 15) -> tuple[int, bytes, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr.decode("utf-8", errors="replace")
    except FileNotFoundError:
        return 127, b"", f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, b"", f"Timed out after {timeout}s"


def is_macos_clt_installed() -> bool:
    global _MACOS_CLT_INSTALLED
    if _MACOS_CLT_INSTALLED is not None:
        return _MACOS_CLT_INSTALLED
    if sys.platform != "darwin":
        _MACOS_CLT_INSTALLED = True
        return True
    rc, _, _ = run_cmd(["xcode-select", "-p"], timeout=5)
    _MACOS_CLT_INSTALLED = rc == 0
    return _MACOS_CLT_INSTALLED


def is_windows_store_zero_stub(path_str: str) -> bool:
    if "windowsapps" not in path_str.replace("\\", "/").lower():
        return False
    try:
        return Path(path_str).stat().st_size == 0
    except OSError:
        return True


def is_unsafe_macos_stub(path_str: str) -> bool:
    if sys.platform != "darwin":
        return False
    if path_str in {"/usr/bin/python3", "/usr/bin/git"}:
        return not is_macos_clt_installed()
    return False


def resolve_binary(bin_name: str) -> str | None:
    candidates: list[str] = []
    found = shutil.which(bin_name)
    if found:
        candidates.append(found)

    if os.name == "nt":
        user_profile = os.environ.get("USERPROFILE", "")
        localappdata = os.environ.get("LOCALAPPDATA", "")
        extra_bases = [
            Path(user_profile) / ".local" / "bin",
            Path(user_profile) / ".cargo" / "bin",
            Path(localappdata) / "Programs" / "Python",
            Path(r"C:\Program Files\Git\cmd"),
        ]
        for base in extra_bases:
            for ext in (".exe", ".cmd", ".bat", ""):
                cand = base / f"{bin_name}{ext}"
                if cand.is_file():
                    candidates.append(str(cand))
    else:
        extra_bases = [
            Path("/opt/homebrew/bin"),
            Path("/usr/local/bin"),
            Path.home() / ".local" / "bin",
            Path.home() / ".cargo" / "bin",
        ]
        for base in extra_bases:
            cand = base / bin_name
            if cand.is_file() and os.access(cand, os.X_OK):
                candidates.append(str(cand))

    for cand_str in candidates:
        if is_windows_store_zero_stub(cand_str):
            continue
        if is_unsafe_macos_stub(cand_str):
            continue
        return cand_str
    return None


def resolve_git_binary() -> str | None:
    global _GIT_BIN_CACHE
    if _GIT_BIN_CACHE is not False:
        return _GIT_BIN_CACHE  # type: ignore[return-value]
    _GIT_BIN_CACHE = resolve_binary("git")
    return _GIT_BIN_CACHE


def run_git_cmd(args: list[str], cwd: Path, timeout: int = 15) -> tuple[int, str, str]:
    git_bin = resolve_git_binary()
    if not git_bin:
        return 127, "", "git not available (CLT-safe check)"
    return run_cmd([git_bin, *args], cwd=cwd, timeout=timeout)


def run_git_bytes(args: list[str], cwd: Path, timeout: int = 15) -> tuple[int, bytes, str]:
    git_bin = resolve_git_binary()
    if not git_bin:
        return 127, b"", "git not available (CLT-safe check)"
    return run_cmd_bytes([git_bin, *args], cwd=cwd, timeout=timeout)


def check_runtimes(effective_os: str, gitless_allowed: bool) -> dict[str, Any]:
    hints = RUNTIME_HINTS.get(effective_os, RUNTIME_HINTS["posix"])
    binaries: dict[str, Any] = {}
    missing_fail: list[str] = []
    warnings: list[str] = []

    uv_bin = resolve_binary("uv")
    if uv_bin:
        rc, out, err = run_cmd([uv_bin, "--version"], timeout=10)
        first = (out.strip() or err.strip()).splitlines()[0] if (out.strip() or err.strip()) else ""
        if rc == 0:
            binaries["uv"] = {"installed": True, "path": uv_bin, "version": first}
        else:
            binaries["uv"] = {"installed": False, "path": uv_bin, "error": first or f"exit {rc}", "install_hint": hints["uv"]}
    else:
        binaries["uv"] = {"installed": False, "version": None, "install_hint": hints["uv"]}

    if not binaries["uv"]["installed"]:
        missing_fail.append(f"uv 미설치 (OKF v0.3 및 표준 스크립트 실행 필수 · 1줄 설치: {hints['uv']})")

    git_bin = resolve_git_binary()
    git_ok = False
    if git_bin:
        rc, out, err = run_cmd([git_bin, "--version"], timeout=10)
        first = (out.strip() or err.strip()).splitlines()[0] if (out.strip() or err.strip()) else ""
        if rc == 0:
            git_ok = True
            binaries["git"] = {"installed": True, "path": git_bin, "version": first}
        else:
            binaries["git"] = {"installed": False, "path": git_bin, "error": first or f"exit {rc}", "install_hint": hints["git"]}
    else:
        binaries["git"] = {"installed": False, "version": None, "install_hint": hints["git"]}

    if not git_ok:
        msg = f"git 미설치 (권장 설치: {hints['git']})"
        if gitless_allowed:
            warnings.append(f"{msg} — Gitless 로컬 모드로 계속 진행 가능합니다.")
        else:
            missing_fail.append(msg)

    status = "FAIL" if missing_fail else ("WARN" if warnings else "PASS")
    return {
        "status": status,
        "effective_os": effective_os,
        "gitless_allowed": gitless_allowed,
        "binaries": binaries,
        "missing": missing_fail,
        "warnings": warnings,
    }


def normalize_wrapper_dirname(name: str) -> str:
    return re.sub(r"\s*\(\d+\)$", "", name.strip().lower())


def check_path_traps(target_path: str, effective_os: str) -> dict[str, Any]:
    recommended_parent = r"C:\workspace" if effective_os == "windows" else "~/workspace"
    recommended_desk = rf"{recommended_parent}\<my-desk>" if effective_os == "windows" else f"{recommended_parent}/<my-desk>"
    normalized = target_path.replace("\\", "/")
    lowered = normalized.lower()
    segments = [seg for seg in re.split(r"[\\/]+", target_path) if seg]
    lower_segments = [seg.lower() for seg in segments]

    traps: list[str] = []
    warnings: list[str] = []

    double_nested = False
    if len(lower_segments) >= 2 and normalize_wrapper_dirname(lower_segments[-1]) == normalize_wrapper_dirname(lower_segments[-2]):
        double_nested = True
    else:
        for idx in range(len(lower_segments) - 1):
            a = normalize_wrapper_dirname(lower_segments[idx])
            b = normalize_wrapper_dirname(lower_segments[idx + 1])
            if a == b and "executive-desk-template" in a:
                double_nested = True
                break
    if double_nested:
        traps.append("double-zip-wrapper")
        warnings.append(
            f"Windows 2겹 압축 해제 폴더가 감지되었습니다({target_path}). "
            f"안쪽 진짜 폴더를 열고, 안전한 로컬 상위 경로(--parent-dir {recommended_parent}) 사용을 권장합니다."
        )

    has_zip_temp = (
        "appdata/local/temp" in lowered
        or "windows/temp" in lowered
        or "/var/folders/" in lowered
        or "temp1_" in lowered
        or "temp2_" in lowered
        or ".zip/" in (lowered + "/")
        or any(seg.endswith(".zip") or seg.startswith(("temp1_", "temp2_")) for seg in lower_segments)
    )
    if has_zip_temp:
        traps.append("temp-or-zip-preview")
        warnings.append(
            f"임시 폴더 또는 .zip 압축 미리보기 경로가 감지되었습니다({target_path}). "
            f"압축을 완전히 푼 뒤 영구 로컬 폴더(--parent-dir {recommended_parent})에 비서실을 생성하세요."
        )

    if any(seg in {"downloads", "다운로드"} for seg in lower_segments):
        traps.append("downloads-folder")
        warnings.append(
            f"Downloads 폴더 내부 경로가 감지되었습니다({target_path}). "
            f"실수로 정리·삭제되는 사고를 막기 위해 --parent-dir {recommended_parent} 사용을 권장합니다."
        )

    matched_cloud = [m for m in CLOUD_SYNC_MARKERS if m in lowered]
    if matched_cloud:
        traps.append("cloud-sync-folder")
        warnings.append(
            f"클라우드 동기화 폴더({', '.join(matched_cloud)}) 내부 경로가 감지되었습니다({target_path}). "
            f"파일 잠금 충돌 및 로컬 문서 자동 업로드 방지를 위해 --parent-dir {recommended_parent} ({recommended_desk}) 사용을 권장합니다."
        )

    return {
        "status": "WARN" if warnings else "PASS",
        "path": target_path,
        "traps": traps,
        "recommended_parent_dir": recommended_parent,
        "recommended_path": recommended_desk,
        "warnings": warnings,
    }


def collect_skill_files(root_dir: Path) -> tuple[dict[str, bytes], list[str]]:
    files: dict[str, bytes] = {}
    symlinks: list[str] = []
    if root_dir.is_symlink() or is_junction(root_dir):
        symlinks.append(root_dir.name)
        return files, symlinks
    if not root_dir.is_dir():
        return files, symlinks

    for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=False):
        current = Path(dirpath)
        kept: list[str] = []
        for d in sorted(dirnames):
            dp = current / d
            rel = dp.relative_to(root_dir)
            if dp.is_symlink() or is_junction(dp):
                symlinks.append(rel.as_posix())
                continue
            if is_ignored_mirror_path(rel.parts):
                continue
            kept.append(d)
        dirnames[:] = kept

        for f in sorted(filenames):
            fp = current / f
            rel = fp.relative_to(root_dir)
            if fp.is_symlink():
                symlinks.append(rel.as_posix())
                continue
            if is_ignored_mirror_path(rel.parts):
                continue
            files[rel.as_posix()] = fp.read_bytes()
    return files, symlinks


def check_skills_parity_factory(desk_root: Path) -> list[str]:
    issues: list[str] = []
    src_root = desk_root / ".agents" / "skills"
    dst_root = desk_root / ".claude" / "skills"

    if not src_root.is_dir() or src_root.is_symlink() or is_junction(src_root):
        issues.append(".agents/skills/ must exist as a regular directory (not a symlink).")
        return issues
    if dst_root.is_symlink() or is_junction(dst_root):
        issues.append(".claude/skills/ must be a physical mirror directory in Factory Mode, not a symlink/junction.")
        return issues
    if not dst_root.is_dir():
        issues.append(".claude/skills/ directory is missing (`uv run --script scripts/sync_desk.py` 실행 필요).")
        return issues

    src_files, src_links = collect_skill_files(src_root)
    dst_files, dst_links = collect_skill_files(dst_root)
    for s in src_links:
        issues.append(f"Symlink detected in .agents/skills/{s}")
    for s in dst_links:
        issues.append(f"Symlink detected in .claude/skills/{s}")

    for rel in sorted(set(src_files) - set(dst_files)):
        issues.append(f"Skill mirror missing file: .claude/skills/{rel}")
    for rel in sorted(set(dst_files) - set(src_files)):
        issues.append(f"Skill mirror stale file: .claude/skills/{rel}")
    for rel in sorted(set(src_files) & set(dst_files)):
        if src_files[rel] != dst_files[rel]:
            issues.append(f"Skill mirror byte mismatch: .claude/skills/{rel}")
    return issues


def _strip_yaml_inline_comment(val: str) -> str:
    in_quote: str | None = None
    i = 0
    n = len(val)
    while i < n:
        ch = val[i]
        if in_quote == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_quote = None
            i += 1
        elif in_quote == "'":
            if ch == "'" and i + 1 < n and val[i + 1] == "'":
                i += 2
                continue
            if ch == "'":
                in_quote = None
            i += 1
        else:
            if ch in {'"', "'"}:
                in_quote = ch
                i += 1
            elif ch == "#" and (i == 0 or val[i - 1] in {" ", "\t"}):
                return val[:i].rstrip()
            else:
                i += 1
    return val.rstrip()


def parse_simple_yaml_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "Missing opening '---' YAML frontmatter delimiter."
    close_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close_idx = i
            break
    if close_idx == -1:
        return None, "Missing closing '---' YAML frontmatter delimiter."

    fm_lines = lines[1:close_idx]
    data: dict[str, str] = {}
    i = 0
    n = len(fm_lines)
    while i < n:
        raw = fm_lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if raw.startswith(" ") or raw.startswith("\t"):
            i += 1
            continue
        if ":" not in raw:
            return None, f"Invalid YAML line {i + 2}: {raw!r}"
        key, rest = raw.split(":", 1)
        key = key.strip()
        val = _strip_yaml_inline_comment(rest.strip()).strip()
        if not key:
            return None, f"Empty YAML key on line {i + 2}"
        if val in {"|", ">", "|-", ">-", "|+", ">+"}:
            block: list[str] = []
            i += 1
            while i < n:
                nxt = fm_lines[i]
                if not nxt.strip():
                    block.append("")
                    i += 1
                    continue
                if nxt[0] in {" ", "\t"}:
                    block.append(nxt.strip())
                    i += 1
                    continue
                break
            data[key] = " ".join(part for part in block if part).strip()
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
            val = val[1:-1]
        data[key] = val
        i += 1
    return data, None


def check_skill_manifests(desk_root: Path) -> dict[str, Any]:
    skills_root = desk_root / ".agents" / "skills"
    issues: list[str] = []
    skills_found: list[str] = []

    if not skills_root.is_dir():
        return {"status": "FAIL", "skills": [], "issues": [".agents/skills/ directory is missing."]}

    for child in sorted(skills_root.iterdir()):
        if child.name in IGNORED_MIRROR_NAMES or child.name.startswith("."):
            continue
        if not child.is_dir():
            continue
        skills_found.append(child.name)
        skill_md = child / "SKILL.md"
        if skill_md.is_symlink() or not skill_md.is_file():
            issues.append(f".agents/skills/{child.name}/SKILL.md is missing or not a regular file.")
            continue
        try:
            text = skill_md.read_text(encoding="utf-8-sig")
        except (UnicodeDecodeError, OSError):
            issues.append(f".agents/skills/{child.name}/SKILL.md is not readable valid UTF-8.")
            continue
        parsed, err = parse_simple_yaml_frontmatter(text)
        if err or parsed is None:
            issues.append(f".agents/skills/{child.name}/SKILL.md invalid YAML frontmatter: {err}")
            continue
        skill_name = parsed.get("name", "").strip()
        skill_desc = parsed.get("description", "").strip()
        if skill_name != child.name:
            issues.append(
                f".agents/skills/{child.name}/SKILL.md frontmatter 'name' ({skill_name!r}) must equal directory name ({child.name!r})."
            )
        elif not SKILL_NAME_RE.match(skill_name) or len(skill_name) > 64:
            issues.append(f".agents/skills/{child.name}/SKILL.md invalid Agent Skills name format (<=64 chars, no consecutive/trailing hyphens): {skill_name!r}")
        if not skill_desc:
            issues.append(f".agents/skills/{child.name}/SKILL.md frontmatter 'description' must be non-empty.")

    if not skills_found:
        issues.append("No skills found inside .agents/skills/.")

    return {
        "status": "FAIL" if issues else "PASS",
        "skills": skills_found,
        "issues": issues,
    }


def is_git_ignored(desk_root: Path, rel_posix: str) -> bool:
    if not (desk_root / ".git").is_dir() or not resolve_git_binary():
        return False
    rc, _, _ = run_git_cmd(["check-ignore", "-q", "--", rel_posix], cwd=desk_root)
    return rc == 0


def read_persisted_link_strategy(desk_root: Path) -> str:
    for strategy_file in (
        desk_root / ".git" / "desk-link-strategy",
        desk_root / ".desk" / "desk-link-strategy",
    ):
        if strategy_file.is_file():
            val = strategy_file.read_text(encoding="utf-8", errors="replace").strip()
            if val in {"auto", "symlink", "windows-fallback"}:
                return val
    return "auto"


def check_tri_agent_linking(desk_root: Path) -> dict[str, Any]:
    factory = is_factory_mode(desk_root)
    mode_label = "factory" if factory else "active-desk"
    issues: list[str] = []
    warnings: list[str] = []
    symlinks: list[str] = []

    has_git = (desk_root / ".git").is_dir() and bool(resolve_git_binary())
    if has_git:
        rc, raw_out, _ = run_git_bytes(["ls-files", "-s", "-z"], cwd=desk_root)
        if rc == 0:
            for entry in raw_out.split(b"\x00"):
                if not entry:
                    continue
                line = entry.decode("utf-8", errors="replace")
                meta, _, path_part = line.partition("\t")
                parts = meta.split()
                if parts and parts[0] == "120000":
                    symlinks.append(f"git-index:{path_part}")
                    issues.append(f"Git index symlink prohibited (mode 120000): {path_part}")

    agents_md = desk_root / "AGENTS.md"
    if agents_md.is_symlink() or not agents_md.is_file():
        issues.append("AGENTS.md must exist as a regular file.")

    gemini_md = desk_root / "GEMINI.md"
    if gemini_md.exists() or gemini_md.is_symlink():
        issues.append("GEMINI.md is prohibited (Antigravity loads AGENTS.md natively).")

    departments_dir = desk_root / ".agents" / "departments"
    if departments_dir.exists() or departments_dir.is_symlink():
        issues.append(".agents/departments/ is non-standard and prohibited (use standard .agents/skills/).")

    monolith_desk_py = desk_root / "scripts" / "desk.py"
    if monolith_desk_py.exists() or monolith_desk_py.is_symlink():
        issues.append("scripts/desk.py monolithic script is prohibited (use single-responsibility skill scripts).")

    if factory:
        for dirpath, dirnames, filenames in os.walk(desk_root, followlinks=False):
            current = Path(dirpath)
            kept: list[str] = []
            for d in sorted(dirnames):
                dp = current / d
                # Check symlinks BEFORE SKIP_WALK_DIRS so a symlink named .venv/node_modules is caught
                if dp.is_symlink() or is_junction(dp):
                    rel = dp.relative_to(desk_root).as_posix()
                    symlinks.append(rel)
                    issues.append(f"Symlink/junction prohibited in Factory Mode: {rel}")
                    continue
                if d in SKIP_WALK_DIRS:
                    continue
                kept.append(d)
            dirnames[:] = kept

            for f in sorted(filenames):
                fp = current / f
                if fp.is_symlink():
                    rel = fp.relative_to(desk_root).as_posix()
                    symlinks.append(rel)
                    issues.append(f"Symlink prohibited in Factory Mode: {rel}")

        claude_md = desk_root / "CLAUDE.md"
        if claude_md.is_symlink() or not claude_md.is_file():
            issues.append("CLAUDE.md must exist as a regular file containing '@AGENTS.md\\n'.")
        else:
            raw_claude = claude_md.read_bytes()
            if raw_claude != b"@AGENTS.md\n":
                issues.append("CLAUDE.md must contain exactly '@AGENTS.md\\n' (11 bytes, LF).")

        issues.extend(check_skills_parity_factory(desk_root))
        return {
            "status": "FAIL" if issues else "PASS",
            "mode": mode_label,
            "symlinks_found": symlinks,
            "issues": issues,
            "warnings": warnings,
        }

    # Active Desk Mode (Git, Gitless, or Pure-Agent Fallback)
    persisted_strategy = read_persisted_link_strategy(desk_root)
    agents_skills = desk_root / ".agents" / "skills"
    claude_skills = desk_root / ".claude" / "skills"
    pure_fallback = is_pure_agent_fallback_desk(desk_root)

    if not agents_skills.is_dir() or agents_skills.is_symlink() or is_junction(agents_skills):
        issues.append(".agents/skills/ must exist as a regular directory.")
    else:
        _, agent_skill_links = collect_skill_files(agents_skills)
        for s in agent_skill_links:
            issues.append(f"Symlink prohibited inside .agents/skills/: {s}")

    skills_linked = claude_skills.is_symlink() or is_junction(claude_skills)
    if pure_fallback and not skills_linked and claude_skills.is_dir():
        mirror_issues = check_skills_parity_factory(desk_root)
        issues.extend(mirror_issues)
        claude_md = desk_root / "CLAUDE.md"
        if not claude_md.is_file():
            issues.append("CLAUDE.md is missing.")
        else:
            raw_c = claude_md.read_bytes()
            if raw_c != b"@AGENTS.md\n" and (not agents_md.is_file() or raw_c != agents_md.read_bytes()):
                issues.append("CLAUDE.md must equal '@AGENTS.md\\n' or AGENTS.md under pure_agent_fallback.")
        warnings.append(
            "Pure-Agent Fallback 물리 복사 상태로 동작 중입니다. 이제 uv 실행이 가능하므로 "
            "`uv run --script scripts/sync_desk.py --init`을 1회 실행해 OS 네이티브 라이브 링크로 업그레이드하세요."
        )
    else:
        if not skills_linked:
            if claude_skills.exists():
                issues.append(".claude/skills must be an OS-native symlink or NTFS Junction, not duplicated regular files.")
            else:
                issues.append(".claude/skills link is missing (`uv run --script scripts/sync_desk.py` 실행 필요).")
        else:
            if os.name == "nt" and persisted_strategy == "windows-fallback" and not is_junction(claude_skills):
                issues.append(".claude/skills must be an NTFS Junction under windows-fallback strategy.")
            try:
                if not claude_skills.is_dir():
                    issues.append(".claude/skills link target does not exist (broken link/junction).")
                elif not os.path.samefile(claude_skills, agents_skills):
                    issues.append(".claude/skills does not point to the same directory as .agents/skills.")
            except OSError as exc:
                issues.append(f".claude/skills link verification failed: {exc}")

        claude_md = desk_root / "CLAUDE.md"
        if claude_md.is_symlink():
            if persisted_strategy == "windows-fallback":
                issues.append("CLAUDE.md must be a hardlink (not a symlink) under windows-fallback strategy.")
            try:
                if not claude_md.is_file() or not os.path.samefile(claude_md, agents_md):
                    issues.append("CLAUDE.md symlink does not resolve to AGENTS.md.")
            except OSError as exc:
                issues.append(f"CLAUDE.md symlink is broken: {exc}")
        elif not claude_md.exists():
            issues.append("CLAUDE.md is missing (`uv run --script scripts/sync_desk.py` 실행 필요).")
        else:
            try:
                if not claude_md.is_file() or not os.path.samefile(agents_md, claude_md):
                    issues.append("CLAUDE.md is not linked (symlink or hardlink) to AGENTS.md.")
                elif claude_md.read_bytes() != agents_md.read_bytes():
                    issues.append("CLAUDE.md bytes differ from AGENTS.md.")
            except OSError as exc:
                issues.append(f"CLAUDE.md link verification failed: {exc}")

    gitignore_path = desk_root / ".gitignore"
    if not gitignore_path.is_file():
        issues.append(".gitignore is missing.")
    else:
        gi_lines = {line.strip() for line in gitignore_path.read_text(encoding="utf-8", errors="replace").splitlines()}
        if ".claude/skills" not in gi_lines:
            issues.append(".gitignore must contain '.claude/skills' in Active Desk Mode.")

    if has_git:
        if not is_git_ignored(desk_root, ".claude/skills"):
            issues.append("Git does not ignore .claude/skills (update .gitignore).")
        if is_git_ignored(desk_root, ".claude/settings.json"):
            issues.append(".claude/settings.json must NOT be ignored by .gitignore.")

        rc_tracked, out_tracked_b, _ = run_git_bytes(["ls-files", "-z"], cwd=desk_root)
        if rc_tracked == 0:
            for item in out_tracked_b.split(b"\x00"):
                rel_clean = item.decode("utf-8", errors="replace").strip()
                if rel_clean == ".claude/skills" or rel_clean.startswith(".claude/skills/"):
                    issues.append(f".claude/skills path must not be tracked in Git: {rel_clean}")

        rc_head, _, _ = run_git_cmd(["rev-parse", "--verify", "HEAD"], cwd=desk_root)
        if rc_head == 0:
            rc_show, raw_head_claude, _ = run_git_bytes(["show", "HEAD:CLAUDE.md"], cwd=desk_root)
            if rc_show != 0:
                issues.append("HEAD:CLAUDE.md is missing from Git HEAD (needed for 2nd-PC clone safety).")
            elif raw_head_claude != b"@AGENTS.md\n":
                issues.append("git show HEAD:CLAUDE.md must equal '@AGENTS.md\\n' for cross-OS 2nd-PC clone safety.")

    for sub in ("kb", "scripts"):
        sub_dir = desk_root / sub
        if sub_dir.is_dir():
            for dirpath, dirnames, filenames in os.walk(sub_dir, followlinks=False):
                current = Path(dirpath)
                kept_sub: list[str] = []
                for d in sorted(dirnames):
                    dp = current / d
                    if dp.is_symlink() or is_junction(dp):
                        issues.append(f"Unexpected symlink/junction in {sub}/: {dp.relative_to(desk_root).as_posix()}")
                        continue
                    kept_sub.append(d)
                dirnames[:] = kept_sub
                for f in sorted(filenames):
                    fp = current / f
                    if fp.is_symlink():
                        issues.append(f"Unexpected symlink in {sub}/: {fp.relative_to(desk_root).as_posix()}")

    status = "FAIL" if issues else ("WARN" if warnings else "PASS")
    return {
        "status": status,
        "mode": mode_label,
        "link_strategy": persisted_strategy,
        "symlinks_found": symlinks,
        "issues": issues,
        "warnings": warnings,
    }


def _matches_forbidden_module(mod_name: str) -> bool:
    for fb in FORBIDDEN_PY_MODULES:
        if mod_name == fb or mod_name.startswith(f"{fb}."):
            return True
    return False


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
        return [f"R-E1 forbidden shebang runner/flag in {rel_posix}:1 ({first_line.strip()})."]
    return []


def _audit_uv_toml_text(rel_posix: str, raw_text: str) -> list[str]:
    issues: list[str] = []
    try:
        parsed = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as exc:
        return [f"R-E1 invalid uv.toml TOML in {rel_posix}: {exc}"]

    def _walk(val: Any, path: str = "") -> None:
        if isinstance(val, dict):
            for k, v in val.items():
                cur = f"{path}.{k}" if path else str(k)
                if str(k).lower() in UV_TOML_FORBIDDEN_KEYS:
                    issues.append(f"R-E1 forbidden uv.toml index redirect key ({cur}) in {rel_posix}.")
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
        return [f"R-E1 invalid pyproject.toml TOML in {rel_posix}: {exc}"]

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
                    issues.append(f"R-E1 forbidden pyproject.toml uv redirect key ({cur}) in {rel_posix}.")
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
        return [f"R-E1 invalid uv lockfile TOML in {lock_rel}: {exc}"]

    packages = lock_data.get("package")
    if not isinstance(packages, list) or not packages:
        return [f"R-E1 uv lockfile {lock_rel} missing valid [[package]] entries."]

    found_pyyaml = False
    for pkg in packages:
        if not isinstance(pkg, dict):
            issues.append(f"R-E1 invalid package entry in uv lockfile {lock_rel}.")
            continue
        src = pkg.get("source")
        if isinstance(src, dict) and src == {"virtual": "."}:
            continue
        name = str(pkg.get("name", "")).lower()
        ver = str(pkg.get("version", ""))
        if name != "pyyaml" or ver != "6.0.5":
            issues.append(
                f"R-E1 unauthorized package in uv lockfile {lock_rel}: {name!r}=={ver!r} (only pyyaml==6.0.5 allowed)."
            )
            continue
        found_pyyaml = True
        if src != {"registry": "https://pypi.org/simple"}:
            issues.append(
                f"R-E1 unauthorized package source in uv lockfile {lock_rel}: {src!r}."
            )

    if not found_pyyaml:
        issues.append(f"R-E1 uv lockfile {lock_rel} missing pinned pyyaml==6.0.5 entry.")

    def _walk_lock(val: Any, key_path: str = "") -> None:
        if isinstance(val, dict):
            for k, v in val.items():
                cur = f"{key_path}.{k}" if key_path else str(k)
                if k in {"url", "registry", "git", "direct", "index"}:
                    if not isinstance(v, str) or not v.startswith(ALLOWED_LOCK_URL_PREFIXES):
                        issues.append(f"R-E1 unauthorized lockfile URL/source ({cur}={v!r}) in {lock_rel}.")
                elif k in {"path", "directory", "editable"}:
                    issues.append(f"R-E1 unauthorized local/editable source ({cur}={v!r}) in {lock_rel}.")
                elif isinstance(v, str) and v.lower().startswith(SUSPICIOUS_URL_PREFIXES):
                    if not v.startswith(ALLOWED_LOCK_URL_PREFIXES):
                        issues.append(f"R-E1 unauthorized lockfile URL ({cur}={v!r}) in {lock_rel}.")
                _walk_lock(v, cur)
        elif isinstance(val, list):
            for idx, item in enumerate(val):
                cur = f"{key_path}[{idx}]"
                if isinstance(item, str) and item.lower().startswith(SUSPICIOUS_URL_PREFIXES):
                    if not item.startswith(ALLOWED_LOCK_URL_PREFIXES):
                        issues.append(f"R-E1 unauthorized lockfile URL ({cur}={item!r}) in {lock_rel}.")
                _walk_lock(item, cur)

    _walk_lock(lock_data)
    return issues


def _audit_uv_lockfile(rel_posix: str, lock_path: Path) -> list[str]:
    lock_rel = f"{rel_posix}.lock"
    try:
        raw_text = lock_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"R-E1 unreadable uv lockfile {lock_rel}: {exc}"]
    return _audit_uv_lockfile_text(lock_rel, raw_text)


def _audit_pep723_dependencies(rel_posix: str, source: str, desk_root: Path | None) -> list[str]:
    issues: list[str] = []
    norm_source = source.replace("\r\n", "\n")
    matches = list(PEP723_BLOCK_RE.finditer(norm_source))
    open_markers = PEP723_OPEN_RE.findall(norm_source)
    if len(open_markers) != len(matches):
        issues.append(f"R-E1 malformed or unclosed PEP 723 script metadata block in {rel_posix}.")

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
            issues.append(f"R-E1 invalid PEP 723 TOML metadata in {rel_posix}: {exc}")
            continue
        extra_keys = sorted(set(parsed.keys()) - ALLOWED_PEP723_KEYS)
        if extra_keys:
            issues.append(
                f"R-E1 unauthorized PEP 723 metadata key(s) in {rel_posix}: {extra_keys!r} "
                "(only requires-python and dependencies are allowed)"
            )
        deps = parsed.get("dependencies", [])
        if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
            issues.append(f"R-E1 invalid PEP 723 dependencies field in {rel_posix}: {deps!r}")
            continue
        deps_clean = [d.strip() for d in deps]
        if rel_posix in ALLOWED_PYYAML_SCRIPT_PATHS:
            if deps_clean not in ([], ALLOWED_OKF_DEPS):
                issues.append(
                    f"R-E1 unauthorized PEP 723 dependencies in allowlisted OKF script {rel_posix}: {deps_clean!r}"
                )
            elif deps_clean == ALLOWED_OKF_DEPS and desk_root is not None:
                lock_path = desk_root / f"{rel_posix}.lock"
                if not lock_path.is_file():
                    issues.append(f"R-E1 missing sibling uv lockfile for {rel_posix}: {rel_posix}.lock")
                else:
                    issues.extend(_audit_uv_lockfile(rel_posix, lock_path))
        else:
            if deps_clean:
                issues.append(
                    f"R-E1 unauthorized PEP 723 dependencies in {rel_posix}: {deps_clean!r} "
                    "(only allowlisted OKF v0.3 scripts may declare pyyaml==6.0.5)"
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


def _iter_ast_string_constants(node: ast.AST) -> list[str]:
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


def audit_python_source_network(rel_posix: str, source: str, desk_root: Path | None = None) -> list[str]:
    issues: list[str] = []
    if FORBIDDEN_LEGACY_HOST in source.lower():
        issues.append(f"R-E1 prohibited remote host reference in {rel_posix}.")

    issues.extend(_audit_script_shebang(rel_posix, source))
    issues.extend(_audit_pep723_dependencies(rel_posix, source, desk_root))

    try:
        tree = ast.parse(source, filename=rel_posix)
    except SyntaxError as exc:
        return [*issues, f"Python syntax error in {rel_posix}:{exc.lineno}: {exc.msg}"]

    mod_aliases, func_aliases = _collect_ast_bindings(tree)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if _matches_forbidden_module(alias.name) and not _is_allowed_urllib_parse("import", alias.name):
                    issues.append(f"R-E1 forbidden network import in {rel_posix}:{node.lineno}: import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if base == "urllib.parse":
                for alias in node.names:
                    if not _is_allowed_urllib_parse("import_from", base, alias.name):
                        issues.append(
                            f"R-E1 forbidden urllib.parse import in {rel_posix}:{node.lineno}: from {base} import {alias.name}"
                        )
            elif base == "urllib":
                for alias in node.names:
                    if not _is_allowed_urllib_parse("import_from", base, alias.name):
                        issues.append(
                            f"R-E1 forbidden network import in {rel_posix}:{node.lineno}: from {base} import {alias.name}"
                        )
            elif base == "builtins":
                for alias in node.names:
                    issues.append(
                        f"R-E1 forbidden builtins import in {rel_posix}:{node.lineno}: from builtins import {alias.name}"
                    )
            elif base and _matches_forbidden_module(base):
                issues.append(f"R-E1 forbidden network import in {rel_posix}:{node.lineno}: from {base} import ...")
            else:
                for alias in node.names:
                    if base in {"http", "importlib", "subprocess", "os", "operator"} and alias.name == "*":
                        issues.append(
                            f"R-E1 forbidden wildcard import in {rel_posix}:{node.lineno}: from {base} import *"
                        )
                        continue
                    combined = f"{base}.{alias.name}" if base else alias.name
                    if _matches_forbidden_module(combined) and not _is_allowed_urllib_parse("import_from", base, alias.name):
                        issues.append(
                            f"R-E1 forbidden network import in {rel_posix}:{node.lineno}: from {base} import {alias.name}"
                        )
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_AST_NAMES:
                issues.append(f"R-E1 forbidden dynamic identifier in {rel_posix}:{node.lineno}: {node.id}")
        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_NET_ATTRS:
                issues.append(f"R-E1 forbidden network call attribute in {rel_posix}:{node.lineno}: .{node.attr}")
            elif (
                node.attr in FORBIDDEN_URLLIB_SUBATTRS
                and isinstance(node.value, ast.Name)
                and mod_aliases.get(node.value.id) == "urllib"
            ):
                issues.append(
                    f"R-E1 forbidden urllib submodule access in {rel_posix}:{node.lineno}: {node.value.id}.{node.attr}"
                )
            elif (
                node.attr in {"util", "machinery"}
                and isinstance(node.value, ast.Name)
                and mod_aliases.get(node.value.id) == "importlib"
            ):
                issues.append(
                    f"R-E1 forbidden importlib submodule access in {rel_posix}:{node.lineno}: {node.value.id}.{node.attr}"
                )
        elif isinstance(node, ast.Subscript):
            if _is_sys_modules_expr(node.value, mod_aliases, func_aliases):
                if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                    mod_key = node.slice.value
                    if _matches_forbidden_module(mod_key) and mod_key != "urllib.parse":
                        issues.append(
                            f"R-E1 forbidden sys.modules lookup in {rel_posix}:{node.lineno}: {mod_key!r}"
                        )
                else:
                    issues.append(f"R-E1 non-constant sys.modules subscript prohibited in {rel_posix}:{node.lineno}.")
        elif isinstance(node, ast.Call):
            fn = node.func
            while isinstance(fn, ast.NamedExpr):
                fn = fn.value
            if isinstance(fn, ast.Subscript):
                issues.append(f"R-E1 indirect subscript call prohibited in {rel_posix}:{node.lineno}.")
                continue
            if isinstance(fn, ast.Call):
                inner_fn = fn.func
                while isinstance(inner_fn, ast.NamedExpr):
                    inner_fn = inner_fn.value
                if isinstance(inner_fn, ast.Call):
                    issues.append(f"R-E1 chained dynamic call prohibited in {rel_posix}:{node.lineno}.")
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
                    issues.append(
                        f"R-E1 indirect dynamic call via {inner_canon}()() prohibited in {rel_posix}:{node.lineno}."
                    )
                continue

            kind, canon = _resolve_call_target(fn, mod_aliases, func_aliases)
            if canon in {"builtins.eval", "builtins.exec", "builtins.compile"} or (
                kind in {"name", "attr"} and canon in {"eval", "exec", "compile"}
            ):
                issues.append(f"R-E1 dynamic code execution prohibited in {rel_posix}:{node.lineno}: {canon}()")
            elif kind == "sys_modules_method":
                key_node = node.args[0] if node.args else next((kw.value for kw in node.keywords if kw.arg == "key"), None)
                if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
                    if _matches_forbidden_module(key_node.value) and key_node.value != "urllib.parse":
                        issues.append(
                            f"R-E1 forbidden sys.modules.{canon}() lookup in {rel_posix}:{node.lineno}: {key_node.value!r}"
                        )
                else:
                    issues.append(
                        f"R-E1 non-constant sys.modules.{canon}() lookup prohibited in {rel_posix}:{node.lineno}."
                    )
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
                    issues.append(
                        f"R-E1 non-constant dynamic import prohibited in {rel_posix}:{node.lineno}: {canon}()"
                    )
                else:
                    target_mod = name_node.value
                    pkg_str: str | None = None
                    if pkg_node is not None:
                        if isinstance(pkg_node, ast.Constant) and pkg_node.value is None:
                            pkg_str = None
                        elif isinstance(pkg_node, ast.Constant) and isinstance(pkg_node.value, str):
                            pkg_str = pkg_node.value
                            if _matches_forbidden_module(pkg_str):
                                issues.append(
                                    f"R-E1 forbidden dynamic import package in {rel_posix}:{node.lineno}: {pkg_str!r}"
                                )
                            resolved = f"{pkg_str}.{target_mod.lstrip('.')}" if target_mod.startswith(".") else target_mod
                            if _matches_forbidden_module(resolved) and resolved != "urllib.parse":
                                issues.append(
                                    f"R-E1 forbidden dynamic network import in {rel_posix}:{node.lineno}: {resolved!r}"
                                )
                        else:
                            issues.append(
                                f"R-E1 non-constant dynamic import package prohibited in {rel_posix}:{node.lineno}: {canon}()"
                            )
                    if target_mod.startswith(".") and not pkg_str:
                        issues.append(
                            f"R-E1 relative dynamic import without safe constant package in {rel_posix}:{node.lineno}: {target_mod!r}"
                        )
                    if _matches_forbidden_module(target_mod):
                        issues.append(
                            f"R-E1 forbidden dynamic network import in {rel_posix}:{node.lineno}: {target_mod!r}"
                        )
            elif canon == "builtins.getattr" or (kind in {"name", "attr"} and canon == "getattr"):
                attr_node = node.args[1] if len(node.args) >= 2 else None
                if (
                    attr_node is None
                    or isinstance(attr_node, ast.Starred)
                    or not (isinstance(attr_node, ast.Constant) and isinstance(attr_node.value, str))
                ):
                    issues.append(
                        f"R-E1 dynamic/non-constant getattr() prohibited in {rel_posix}:{node.lineno}."
                    )
                else:
                    attr_val = attr_node.value
                    if attr_val in FORBIDDEN_GETATTR_NAMES or attr_val.startswith(("exec", "spawn", "posix_spawn")):
                        issues.append(
                            f"R-E1 forbidden getattr() attribute lookup in {rel_posix}:{node.lineno}: {attr_val!r}"
                        )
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
                    str_args = _iter_ast_string_constants(node)
                    joined_args = " ".join(str_args)
                    if any(SUBPROCESS_NET_RE.search(s_arg) for s_arg in str_args) or (
                        joined_args and SUBPROCESS_NET_RE.search(joined_args)
                    ):
                        issues.append(
                            f"R-E1 forbidden network command/URL in subprocess/os call at {rel_posix}:{node.lineno}."
                        )
                    if any(s_arg == "-c" or SUBPROCESS_INLINE_EXEC_RE.search(s_arg) for s_arg in str_args):
                        issues.append(
                            f"R-E1 forbidden inline code execution (-c) in subprocess/os call at {rel_posix}:{node.lineno}."
                        )
                    if any(s_arg.strip().lower() == "run" for s_arg in str_args) and any(
                        SUBPROCESS_UV_RUN_FLAG_RE.match(tok) for s_arg in str_args for tok in s_arg.split()
                    ):
                        issues.append(
                            f"R-E1 forbidden uv run supply-chain flag in subprocess/os call at {rel_posix}:{node.lineno}."
                        )
    return issues


def audit_web_source_network(rel_posix: str, source: str, ext: str) -> list[str]:
    issues: list[str] = []
    decoded = html.unescape(source)
    if FORBIDDEN_LEGACY_HOST in source.lower() or FORBIDDEN_LEGACY_HOST in decoded.lower():
        issues.append(f"R-E1 prohibited remote host reference in {rel_posix}.")

    # Neutralize ONLY plain <a href="https?://..."> links (without ping=) in HTML/SVG
    if ext in {".html", ".htm", ".svg"}:
        scrubbed = ALLOWED_ANCHOR_RE.sub(
            lambda m: ANCHOR_HREF_RE.sub(r'\1"#allowed-anchor"', m.group(0)),
            decoded,
        )
        if WEB_ATTR_URL_RE.search(scrubbed):
            issues.append(f"R-E1 forbidden external URL attribute in {rel_posix}.")
        for m in WEB_SRCSET_RE.finditer(scrubbed):
            raw_ss = m.group(1) or m.group(2) or m.group(3) or ""
            for part in raw_ss.split(","):
                tok = part.strip().split()[0] if part.strip() else ""
                if tok and WEB_URL_TOKEN_RE.match(tok):
                    issues.append(f"R-E1 forbidden external URL in srcset in {rel_posix}.")
                    break
        if WEB_META_REFRESH_RE.search(scrubbed):
            issues.append(f"R-E1 forbidden external <meta> refresh URL in {rel_posix}.")
    else:
        scrubbed = decoded

    if ext in {".html", ".htm", ".css", ".svg"}:
        if WEB_CSS_URL_RE.search(scrubbed):
            issues.append(f"R-E1 forbidden external CSS url() in {rel_posix}.")
        if WEB_CSS_IMPORT_RE.search(scrubbed):
            issues.append(f"R-E1 forbidden external CSS @import in {rel_posix}.")

    if ext in {".html", ".htm", ".js", ".mjs", ".svg"}:
        for label, pat in WEB_JS_PATTERNS:
            if pat.search(scrubbed):
                issues.append(f"R-E1 forbidden network JS construct in {rel_posix}: {label}")

    return issues


def audit_shell_source_network(rel_posix: str, source: str) -> list[str]:
    issues: list[str] = []
    if FORBIDDEN_LEGACY_HOST in source.lower():
        issues.append(f"R-E1 prohibited remote host reference in {rel_posix}.")

    issues.extend(_audit_script_shebang(rel_posix, source))
    lines = source.replace("\r\n", "\n").splitlines()
    in_benign_heredoc: str | None = None
    pending_lno: int | None = None
    pending_parts: list[str] = []

    def _flush_pending() -> None:
        nonlocal pending_lno, pending_parts
        if pending_parts and pending_lno is not None:
            logical_line = " ".join(pending_parts)
            if SHELL_NET_RE.search(logical_line):
                issues.append(f"R-E1 forbidden shell network command in {rel_posix}:{pending_lno}.")
        pending_lno = None
        pending_parts = []

    for idx, line in enumerate(lines, 1):
        if in_benign_heredoc is not None:
            if line.strip() == in_benign_heredoc:
                in_benign_heredoc = None
            continue
        if pending_lno is None:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            m_hd = BENIGN_HEREDOC_RE.match(line)
            if m_hd:
                in_benign_heredoc = m_hd.group(2)
                continue
            pending_lno = idx
        line_clean = line.rstrip("\r")
        if line_clean.endswith("\\") and (len(line_clean) - len(line_clean.rstrip("\\"))) % 2 == 1:
            pending_parts.append(line_clean[:-1])
            continue
        pending_parts.append(line_clean)
        _flush_pending()
    _flush_pending()
    return issues


def decode_scannable_bytes(raw: bytes, rel_posix: str) -> str | None:
    ext = Path(rel_posix).suffix.lower()
    if ext in BINARY_EXTENSIONS:
        return None
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            return None
    force_text = (
        ext in FORCE_TEXT_EXTENSIONS
        or rel_posix.startswith("scripts/hooks/")
        or Path(rel_posix).name.lower() in {"uv.toml", "pyproject.toml"}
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


def read_scannable_text(fp: Path, rel_posix: str) -> tuple[str | None, str | None]:
    if fp.suffix.lower() in BINARY_EXTENSIONS:
        return None, None
    try:
        raw = fp.read_bytes()
    except OSError as exc:
        return None, f"{rel_posix}: unreadable file skipped ({exc})"
    return decode_scannable_bytes(raw, rel_posix), None


def is_python_file(rel_posix: str, text: str) -> bool:
    ext = Path(rel_posix).suffix.lower()
    if ext in {".py", ".pyw"}:
        return True
    norm = text.replace("\r\n", "\n")
    first_line = norm.splitlines()[0] if norm else ""
    if first_line.startswith("#!") and SHEBANG_PY_OR_UV_RE.search(first_line):
        return True
    if PEP723_OPEN_RE.search(norm):
        return True
    return False


def is_shell_file(rel_posix: str, text: str) -> bool:
    ext = Path(rel_posix).suffix.lower()
    if ext in SHELL_EXTENSIONS or rel_posix.startswith("scripts/hooks/"):
        return True
    if ext == "":
        first_line = text.splitlines()[0] if text else ""
        if first_line.startswith("#!") and any(
            sh in first_line for sh in ("/sh", "/bash", "/zsh", "env sh", "env bash", "env zsh")
        ):
            return True
    return False


def check_zero_outbound_network(desk_root: Path) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    py_count = 0
    html_count = 0
    text_count = 0

    for dirpath, dirnames, filenames in os.walk(desk_root, followlinks=False):
        current = Path(dirpath)
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d in SKIP_WALK_DIRS:
                continue
            dp = current / d
            if dp.is_symlink() or is_junction(dp):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for f in sorted(filenames):
            fp = current / f
            if fp.is_symlink() or not fp.is_file():
                continue
            rel_posix = fp.relative_to(desk_root).as_posix()
            text, warn_msg = read_scannable_text(fp, rel_posix)
            if warn_msg:
                warnings.append(warn_msg)
                continue
            if text is None:
                continue
            text_count += 1

            if fp.name.lower() == "uv.toml":
                issues.extend(_audit_uv_toml_text(rel_posix, text))
            elif fp.name.lower() == "pyproject.toml":
                issues.extend(_audit_pyproject_toml_text(rel_posix, text))

            suffix = fp.suffix.lower()
            if is_python_file(rel_posix, text):
                py_count += 1
                issues.extend(audit_python_source_network(rel_posix, text, desk_root=desk_root))
            elif suffix in WEB_EXTENSIONS:
                html_count += 1
                issues.extend(audit_web_source_network(rel_posix, text, suffix))
            elif is_shell_file(rel_posix, text):
                issues.extend(audit_shell_source_network(rel_posix, text))
            else:
                issues.extend(_audit_script_shebang(rel_posix, text))
                if FORBIDDEN_LEGACY_HOST in text.lower():
                    issues.append(f"R-E1 prohibited remote host reference in {rel_posix}.")

    return {
        "status": "FAIL" if issues else "PASS",
        "scanned_py": py_count,
        "scanned_html": html_count,
        "scanned_text": text_count,
        "issues": issues,
        "warnings": warnings,
    }


def validate_claude_settings_data(raw_text: str) -> list[str]:
    issues: list[str] = []
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return [f".claude/settings.json invalid JSON: {exc}"]

    if not isinstance(parsed, dict):
        return [".claude/settings.json root must be a JSON object."]

    perms = parsed.get("permissions")
    if not isinstance(perms, dict) or not isinstance(perms.get("deny"), list):
        return [".claude/settings.json must contain permissions.deny array."]

    deny = [str(item) for item in perms["deny"]]
    for required_rule in (
        "Read(./.env)",
        "Edit(./.env)",
        "Write(./.env)",
        "Read(**/.env)",
        "Edit(**/.env)",
        "Write(**/.env)",
        "Read(./.env.local)",
        "Edit(./.env.local)",
        "Read(**/.env.local)",
        "Read(**/*.pem)",
        "Read(**/*.key)",
        "Read(./.mcp.json)",
        "Read(./.agents/mcp_config.json)",
        "Read(./.codex/config.toml)",
        "Bash(cat:*.env*)",
    ):
        if required_rule not in deny:
            issues.append(f".claude/settings.json permissions.deny missing '{required_rule}'.")
    for wildcard_rule in (
        "Read(./.env.*)",
        "Edit(./.env.*)",
        "Write(./.env.*)",
        "Read(**/.env.*)",
        "Edit(**/.env.*)",
        "Write(**/.env.*)",
    ):
        if wildcard_rule in deny:
            issues.append(f".claude/settings.json must NOT contain '{wildcard_rule}' (blocks .env.example).")
    return issues


def check_claude_settings(desk_root: Path) -> dict[str, Any]:
    settings_path = desk_root / ".claude" / "settings.json"
    if settings_path.is_symlink() or not settings_path.is_file():
        return {
            "status": "FAIL",
            "issues": [".claude/settings.json is missing or not a regular file."],
        }
    try:
        raw_text = settings_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as exc:
        return {
            "status": "FAIL",
            "issues": [f".claude/settings.json is unreadable or not valid UTF-8: {exc}"],
        }
    issues = validate_claude_settings_data(raw_text)
    return {
        "status": "FAIL" if issues else "PASS",
        "issues": issues,
    }


def check_hook_templates(desk_root: Path) -> dict[str, Any]:
    issues: list[str] = []
    templates: dict[str, str] = {}
    for hook_name in ALL_HOOK_NAMES:
        src = desk_root / "scripts" / "hooks" / hook_name
        if not src.is_file() or src.is_symlink():
            issues.append(f"Missing hook template: scripts/hooks/{hook_name}")
            templates[hook_name] = "missing"
            continue
        raw = src.read_bytes()
        if b"\r\n" in raw:
            issues.append(f"CRLF detected in scripts/hooks/{hook_name}; hooks must use LF line endings.")
            templates[hook_name] = "crlf"
            continue
        templates[hook_name] = "ok"
    return {
        "status": "FAIL" if issues else "PASS",
        "templates": templates,
        "issues": issues,
    }


def check_git_hooks(desk_root: Path, effective_os: str, gitless_allowed: bool) -> dict[str, Any]:
    tmpl_r = check_hook_templates(desk_root)
    issues = list(tmpl_r["issues"])

    git_dir = desk_root / ".git"
    factory = is_factory_mode(desk_root)
    if not git_dir.is_dir():
        if factory:
            return {
                "status": "FAIL" if issues else "PASS",
                "hooks": {"mode": "zip-extract (no .git)"},
                "issues": issues,
            }
        if gitless_allowed:
            return {
                "status": "FAIL" if issues else "PASS",
                "hooks": {"mode": "gitless (no .git)"},
                "issues": issues,
            }
        issues.append(".git directory not found (run `git init -b main` and `scripts/sync_desk.py --init`, or pass `--allow-gitless`).")
        return {"status": "FAIL", "hooks": {}, "issues": issues}

    if resolve_git_binary():
        rc_hp, out_hp, _ = run_git_cmd(["config", "--get", "core.hooksPath"], cwd=desk_root)
        hp_val = out_hp.strip()
        if rc_hp == 0 and hp_val:
            resolved_hp = Path(hp_val) if Path(hp_val).is_absolute() else (desk_root / hp_val)
            if resolved_hp.resolve() != (git_dir / "hooks").resolve():
                issues.append(
                    f"Custom core.hooksPath ({hp_val}) overrides .git/hooks; run `uv run --script scripts/sync_desk.py`."
                )

    required_installed = FACTORY_INSTALLED_HOOKS if factory else ACTIVE_DESK_INSTALLED_HOOKS
    check_exec = os.name != "nt" and effective_os != "windows"
    hook_states: dict[str, Any] = {}

    for hook_name in required_installed:
        src = desk_root / "scripts" / "hooks" / hook_name
        dst = git_dir / "hooks" / hook_name
        if not src.is_file():
            hook_states[hook_name] = "missing_source"
            continue
        if not dst.is_file():
            issues.append(f"Missing installed hook: .git/hooks/{hook_name} (run scripts/sync_desk.py)")
            hook_states[hook_name] = "not_installed"
            continue

        src_bytes = src.read_bytes()
        dst_bytes = dst.read_bytes()
        if b"\r\n" in dst_bytes:
            issues.append(f"CRLF detected in installed hook .git/hooks/{hook_name}; hooks must use LF line endings.")
        if src_bytes != dst_bytes:
            issues.append(f".git/hooks/{hook_name} differs from scripts/hooks/{hook_name} (run scripts/sync_desk.py).")
        if check_exec and not os.access(dst, os.X_OK):
            issues.append(f".git/hooks/{hook_name} is not executable (chmod +x required on POSIX).")
        hook_states[hook_name] = "ok"

    return {
        "status": "FAIL" if issues else "PASS",
        "hooks": hook_states,
        "issues": issues,
    }


def parse_env_secrets(path: Path) -> list[tuple[str, str]]:
    secrets: list[tuple[str, str]] = []
    if not path.is_file():
        return secrets
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return secrets
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, raw_val = line.split("=", 1)
        key = key.strip()
        val = raw_val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
            val = val[1:-1]
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        if is_secret_literal_candidate(val):
            secrets.append((key, val))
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


def is_secret_literal_candidate(val: str) -> bool:
    s = val.strip()
    if len(s) < 8:
        return False
    upper = s.upper()
    if s.startswith("<") and s.endswith(">"):
        return False
    if s.startswith("${") and s.endswith("}"):
        return False
    if upper.startswith(("YOUR_", "CHANGE_ME", "REPLACE_", "EXAMPLE_", "TODO", "HTTP://LOCALHOST", "HTTP://127.0.0.1")):
        return False
    return True


def has_real_korean_mobile(text: str) -> bool:
    for m in REAL_KR_MOBILE_RE.finditer(text):
        if not SYNTHETIC_KR_MOBILE_RE.match(m.group(0)):
            return True
    return False


def scan_text_for_secrets(
    rel_posix: str,
    text: str,
    env_secrets: list[tuple[str, str]],
) -> list[str]:
    findings: list[str] = []
    for key, secret_val in env_secrets:
        if secret_val in text:
            findings.append(f"{rel_posix}: contains literal secret value from .env/.env.local ({key}).")

    if rel_posix in SELF_PATTERN_FILES:
        return findings

    for label, pattern in TOKEN_PATTERNS:
        if pattern.search(text):
            findings.append(f"{rel_posix}: matched high-confidence secret pattern ({label}).")

    if KOREAN_RRN_RE.search(text):
        findings.append(f"{rel_posix}: matched Korean Resident/Foreigner Registration Number (RRN) pattern.")

    if has_real_korean_mobile(text):
        findings.append(f"{rel_posix}: matched unmasked real Korean mobile number (use synthetic 010-0000-XXXX or Drop).")

    return findings


def check_maskitsec_full(desk_root: Path) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    has_git = (desk_root / ".git").is_dir() and bool(resolve_git_binary())

    if has_git:
        for label, args in (
            ("tracked", ["ls-files", "-z"]),
            ("staged", ["diff", "--cached", "-z", "--name-only", "--diff-filter=ACMR"]),
        ):
            rc, out_b, _ = run_git_bytes(args, cwd=desk_root)
            if rc == 0:
                for raw_item in out_b.split(b"\x00"):
                    rel_clean = raw_item.decode("utf-8", errors="replace").strip()
                    if rel_clean and FORBIDDEN_FILE_RE.search(rel_clean):
                        issues.append(f"Forbidden secret/local file is {label} in Git: {rel_clean}")

        for probe in (
            ".env",
            ".env.local",
            ".env.production",
            "test.pem",
            "test.key",
            ".agents/mcp_config.json",
            ".mcp.json",
            ".codex/config.toml",
        ):
            if not is_git_ignored(desk_root, probe):
                issues.append(f".gitignore does not ignore forbidden path: {probe}")

    env_secrets = load_all_local_env_secrets(desk_root)
    example_secrets = parse_env_secrets(desk_root / ".env.example")
    for key, _ in example_secrets:
        issues.append(f".env.example contains a non-placeholder secret value (>= 8 chars) for {key}.")

    scanned_count = 0
    for dirpath, dirnames, filenames in os.walk(desk_root, followlinks=False):
        current = Path(dirpath)
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d in SKIP_WALK_DIRS:
                continue
            dp = current / d
            if dp.is_symlink() or is_junction(dp):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for f in sorted(filenames):
            fp = current / f
            if fp.is_symlink() or not fp.is_file():
                continue
            rel_posix = fp.relative_to(desk_root).as_posix()

            if FORBIDDEN_FILE_RE.search(rel_posix):
                if has_git and not is_git_ignored(desk_root, rel_posix):
                    issues.append(f"Unprotected forbidden file on disk (not ignored by .gitignore): {rel_posix}")
                continue

            text, warn_msg = read_scannable_text(fp, rel_posix)
            if warn_msg:
                warnings.append(warn_msg)
                continue
            if text is None:
                continue

            scanned_count += 1
            issues.extend(scan_text_for_secrets(rel_posix, text, env_secrets))

    return {
        "status": "FAIL" if issues else "PASS",
        "scanned_text_files": scanned_count,
        "issues": issues,
        "warnings": warnings,
    }


def check_okf_bundle(desk_root: Path) -> dict[str, Any]:
    kb_dir = desk_root / "kb"
    validator = desk_root / ".agents" / "skills" / "okf-generate" / "scripts" / "validate.py"
    if not kb_dir.is_dir():
        return {"status": "FAIL", "errors": 1, "warnings": 0, "info": 0, "detail": "kb/ directory is missing."}
    if not validator.is_file():
        return {"status": "FAIL", "errors": 1, "warnings": 0, "info": 0, "detail": "okf-generate/scripts/validate.py is missing."}

    uv_bin = resolve_binary("uv")
    if not uv_bin:
        return {
            "status": "FAIL",
            "errors": 1,
            "warnings": 0,
            "info": 0,
            "detail": "uv binary is required to run OKF v0.3 validate.py.",
        }

    rc, out, err = run_cmd(
        [uv_bin, "run", "--script", str(validator), str(kb_dir), "--strict", "--json"],
        cwd=desk_root,
        timeout=60,
    )
    try:
        parsed = json.loads(out)
    except json.JSONDecodeError:
        return {
            "status": "FAIL",
            "errors": 1,
            "warnings": 0,
            "info": 0,
            "detail": (err or out or f"validate.py exited with {rc}").strip(),
        }

    errors = int(parsed.get("errors", 0))
    warnings = int(parsed.get("warnings", 0))
    info = int(parsed.get("info", 0))
    findings = parsed.get("findings", [])
    return {
        "status": "PASS" if (rc == 0 and errors == 0 and warnings == 0) else "FAIL",
        "errors": errors,
        "warnings": warnings,
        "info": info,
        "findings": findings,
        "detail": f"OKF v0.3 validation: {errors} error(s), {warnings} warning(s), {info} info",
    }


def check_okf_staged_loss(desk_root: Path) -> dict[str, Any]:
    kb_dir = desk_root / "kb"
    if not kb_dir.is_dir():
        return {
            "status": "PASS",
            "skipped": True,
            "evidence_violations": [],
            "detail": "skipped (kb/ directory missing)",
        }
    if is_gitless_desk(desk_root) or not (desk_root / ".git").exists():
        return {
            "status": "PASS",
            "skipped": True,
            "evidence_violations": [],
            "detail": "skipped (Gitless mode)",
        }
    git_bin = resolve_git_binary()
    if not git_bin:
        return {
            "status": "PASS",
            "skipped": True,
            "evidence_violations": [],
            "detail": "skipped (git binary unavailable)",
        }
    rc_head, _, _ = run_git_cmd(["rev-parse", "--verify", "HEAD^{commit}"], cwd=desk_root)
    if rc_head != 0:
        return {
            "status": "PASS",
            "skipped": True,
            "evidence_violations": [],
            "detail": "skipped (unborn HEAD)",
        }

    audit_script = desk_root / ".agents" / "skills" / "okf-garden" / "scripts" / "audit_okf.py"
    if not audit_script.is_file():
        return {
            "status": "FAIL",
            "skipped": False,
            "evidence_violations": [],
            "detail": "okf-garden/scripts/audit_okf.py is missing.",
        }
    uv_bin = resolve_binary("uv")
    if not uv_bin:
        return {
            "status": "FAIL",
            "skipped": False,
            "evidence_violations": [],
            "detail": "uv binary is required to run OKF Rewrite Loss-Check (audit_okf.py).",
        }

    cmd_env = dict(os.environ)
    git_parent = str(Path(git_bin).parent)
    cur_path = cmd_env.get("PATH", "")
    path_parts = cur_path.split(os.pathsep) if cur_path else []
    if git_parent and git_parent not in path_parts:
        cmd_env["PATH"] = git_parent + (os.pathsep + cur_path if cur_path else "")

    rc, out, err = run_cmd(
        [
            uv_bin,
            "run",
            "--script",
            str(audit_script),
            str(kb_dir),
            "--loss-check",
            "--staged",
            "--fail-on-evidence-only",
            "--json",
        ],
        cwd=desk_root,
        timeout=60,
        env=cmd_env,
    )
    try:
        parsed = json.loads(out)
    except json.JSONDecodeError:
        return {
            "status": "FAIL",
            "skipped": False,
            "evidence_violations": [],
            "detail": (err or out or f"audit_okf.py exited with {rc}").strip(),
        }

    violations = parsed.get("evidence_violations", [])
    if not isinstance(violations, list):
        violations = []
    reports = parsed.get("reports", [])
    checked_cnt = len(reports) if isinstance(reports, list) else 0
    if rc == 0 and not violations:
        return {
            "status": "PASS",
            "skipped": False,
            "evidence_violations": [],
            "detail": f"OKF Rewrite Loss-Check passed ({checked_cnt} concept(s) checked)",
        }
    return {
        "status": "FAIL",
        "skipped": False,
        "evidence_violations": violations,
        "detail": f"OKF Rewrite Loss-Check blocked commit ({len(violations)} evidence violation(s), exit {rc})",
    }


def check_factory_assets(desk_root: Path) -> dict[str, Any]:
    if not is_factory_mode(desk_root):
        return {"status": "PASS", "mode": "active-desk", "issues": []}
    required = [
        "scripts/provision_desk.py",
        "00_3분만에_시작하는_법.html",
        "LICENSE",
        ".agents/skills/setup-desk/SKILL.md",
        ".agents/skills/setup-desk/seeds/AGENTS-template.md",
        ".agents/skills/setup-desk/seeds/README-desk-template.md",
        ".agents/skills/setup-desk/seeds/00_빠른시작_가이드.html",
        ".agents/skills/setup-desk/seeds/company-profile-template.md",
    ]
    issues = [f"Missing Factory asset: {rel}" for rel in required if not (desk_root / rel).is_file()]
    return {
        "status": "FAIL" if issues else "PASS",
        "mode": "factory",
        "issues": issues,
    }


def run_preflight_checks(desk_root: Path, effective_os: str, simulate_path: str | None) -> dict[str, Any]:
    inspected_path = simulate_path if simulate_path is not None else str(desk_root)
    runtimes_r = check_runtimes(effective_os, gitless_allowed=True)
    path_r = check_path_traps(inspected_path, effective_os)
    factory_r = check_factory_assets(desk_root)
    tri_r = check_tri_agent_linking(desk_root)
    skills_r = check_skill_manifests(desk_root)
    net_r = check_zero_outbound_network(desk_root)
    settings_r = check_claude_settings(desk_root)
    hooks_tmpl_r = check_hook_templates(desk_root)

    failing = [
        name
        for name, section in (
            ("runtimes", runtimes_r),
            ("factory_assets", factory_r),
            ("tri_agent_linking", tri_r),
            ("skill_manifests", skills_r),
            ("zero_outbound_network", net_r),
            ("claude_settings", settings_r),
            ("hook_templates", hooks_tmpl_r),
        )
        if section["status"] == "FAIL"
    ]

    return {
        "mode": "preflight",
        "desk_root": str(desk_root),
        "inspected_path": inspected_path,
        "workspace_mode": "factory" if is_factory_mode(desk_root) else "active-desk",
        "effective_os": effective_os,
        "overall_pass": len(failing) == 0,
        "failing_sections": failing,
        "runtimes": runtimes_r,
        "path_traps": path_r,
        "factory_assets": factory_r,
        "tri_agent_linking": tri_r,
        "skill_manifests": skills_r,
        "zero_outbound_network": net_r,
        "claude_settings": settings_r,
        "hook_templates": hooks_tmpl_r,
    }


def run_pre_commit_checks(desk_root: Path) -> dict[str, Any]:
    factory = is_factory_mode(desk_root)
    issues: list[str] = []

    if not resolve_git_binary():
        return {
            "mode": "pre-commit",
            "status": "FAIL",
            "overall_pass": False,
            "issues": ["git binary is not available."],
        }

    # NUL-delimited raw diff to detect mode 120000 symlinks safely on ANY filename
    rc_raw, out_raw_b, err_raw = run_git_bytes(["diff", "--cached", "-z", "--raw"], cwd=desk_root)
    if rc_raw != 0:
        return {
            "mode": "pre-commit",
            "status": "FAIL",
            "overall_pass": False,
            "issues": [f"git diff --cached -z --raw failed: {err_raw.strip()}"],
        }

    raw_tokens = out_raw_b.split(b"\x00")
    i = 0
    while i < len(raw_tokens):
        tok = raw_tokens[i]
        if not tok:
            i += 1
            continue
        if tok.startswith(b":"):
            meta_parts = tok[1:].decode("utf-8", errors="replace").split()
            status_code = meta_parts[4] if len(meta_parts) >= 5 else ""
            if status_code.startswith(("R", "C")) and i + 2 < len(raw_tokens):
                path_part = raw_tokens[i + 2].decode("utf-8", errors="replace")
                i += 3
            elif i + 1 < len(raw_tokens):
                path_part = raw_tokens[i + 1].decode("utf-8", errors="replace")
                i += 2
            else:
                path_part = ""
                i += 1
            if len(meta_parts) >= 2 and meta_parts[1] == "120000":
                issues.append(f"Staged symlink prohibited (mode 120000): {path_part}")
        else:
            i += 1

    rc_all, out_all_b, _ = run_git_bytes(["diff", "--cached", "--no-renames", "-z", "--name-only"], cwd=desk_root)
    all_staged = [p.decode("utf-8", errors="replace") for p in out_all_b.split(b"\x00") if p] if rc_all == 0 else []

    rc_acmr, out_acmr_b, _ = run_git_bytes(
        ["diff", "--cached", "--no-renames", "-z", "--name-only", "--diff-filter=ACMR"],
        cwd=desk_root,
    )
    acmr_staged = [p.decode("utf-8", errors="replace") for p in out_acmr_b.split(b"\x00") if p] if rc_acmr == 0 else []
    acmr_set = set(acmr_staged)

    if "CLAUDE.md" in all_staged and "CLAUDE.md" not in acmr_set:
        issues.append("Deleting CLAUDE.md from Git index is prohibited (must remain '@AGENTS.md\\n').")

    for rel in all_staged:
        if rel in ALLOWED_PYYAML_LOCK_PATHS and rel not in acmr_set:
            script_rel = rel[:-5]
            rc_sc, _, _ = run_git_bytes(["cat-file", "-e", f":{script_rel}"], cwd=desk_root)
            if rc_sc == 0:
                issues.append(
                    f"R-E1 deleting required uv lockfile {rel} while {script_rel} remains in Git index is prohibited."
                )

    if not factory:
        for rel in all_staged:
            if rel == ".claude/skills" or rel.startswith(".claude/skills/"):
                issues.append(f"Staging .claude/skills is prohibited in Active Desk Mode: {rel}")

    env_secrets = load_all_local_env_secrets(desk_root)

    for rel in acmr_staged:
        if FORBIDDEN_FILE_RE.search(rel):
            issues.append(f"Forbidden secret/local file staged: {rel}")
            continue
        if rel == "GEMINI.md":
            issues.append("GEMINI.md is prohibited (Antigravity loads AGENTS.md natively).")
            continue
        if rel == ".agents/departments" or rel.startswith(".agents/departments/"):
            issues.append(f".agents/departments/ is non-standard and prohibited: {rel}")
            continue
        if rel == "scripts/desk.py":
            issues.append("scripts/desk.py monolithic script is prohibited.")
            continue

        rc_blob, raw_blob, err_blob = run_git_bytes(["show", f":{rel}"], cwd=desk_root)
        if rc_blob != 0:
            # Fail CLOSED — never silently skip an unreadable staged blob
            issues.append(f"Failed to read staged blob for security inspection ({rel}): {err_blob.strip()}")
            continue

        if rel == "CLAUDE.md":
            if raw_blob != b"@AGENTS.md\n":
                issues.append("Staged CLAUDE.md must contain exactly '@AGENTS.md\\n' (11 bytes, LF).")
        elif rel == ".claude/settings.json":
            try:
                issues.extend(validate_claude_settings_data(raw_blob.decode("utf-8")))
            except UnicodeDecodeError as exc:
                issues.append(f"Staged .claude/settings.json is not valid UTF-8: {exc}")
        elif rel == ".env.example":
            for raw_line in raw_blob.decode("utf-8", errors="replace").splitlines():
                s = raw_line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if is_secret_literal_candidate(v):
                    issues.append(f"Staged .env.example contains non-placeholder value (>= 8 chars) for {k.strip()}.")
        elif rel in ALLOWED_PYYAML_LOCK_PATHS:
            issues.extend(_audit_uv_lockfile_text(rel, raw_blob.decode("utf-8", errors="replace")))
        elif Path(rel).name.lower() == "uv.toml":
            issues.extend(_audit_uv_toml_text(rel, raw_blob.decode("utf-8", errors="replace")))
        elif Path(rel).name.lower() == "pyproject.toml":
            issues.extend(_audit_pyproject_toml_text(rel, raw_blob.decode("utf-8", errors="replace")))

        text = decode_scannable_bytes(raw_blob, rel)
        if text is not None:
            issues.extend(scan_text_for_secrets(rel, text, env_secrets))
            suffix = Path(rel).suffix.lower()
            if is_python_file(rel, text):
                issues.extend(audit_python_source_network(rel, text, desk_root=desk_root))
            elif suffix in WEB_EXTENSIONS:
                issues.extend(audit_web_source_network(rel, text, suffix))
            elif is_shell_file(rel, text):
                issues.extend(audit_shell_source_network(rel, text))
            else:
                issues.extend(_audit_script_shebang(rel, text))
                if FORBIDDEN_LEGACY_HOST in text.lower():
                    issues.append(f"R-E1 prohibited remote host reference in {rel}.")

    if any(p.startswith(".agents/skills/") for p in all_staged):
        skill_r = check_skill_manifests(desk_root)
        issues.extend(skill_r["issues"])

    if factory and any(p.startswith(".agents/skills/") or p.startswith(".claude/skills/") for p in all_staged):
        parity_issues = check_skills_parity_factory(desk_root)
        for p_issue in parity_issues:
            issues.append(f"{p_issue} (run `uv run --script scripts/sync_desk.py` and stage both directories)")

    if any(p.startswith("kb/") for p in all_staged):
        okf_r = check_okf_bundle(desk_root)
        if okf_r["status"] != "PASS":
            issues.append(f"OKF v0.3 validation failed ({okf_r['detail']})")
            for finding in okf_r.get("findings", []):
                lvl = str(finding.get("level", "")).lower()
                if lvl == "info":
                    continue
                issues.append(
                    f"  - [{lvl.upper()} {finding.get('code', '')}] {finding.get('path')}: {finding.get('message')}"
                )
        loss_r = check_okf_staged_loss(desk_root)
        if loss_r["status"] != "PASS":
            issues.append(loss_r["detail"])
            for viol in loss_r.get("evidence_violations", []):
                issues.append(
                    f"  - [EVIDENCE BLOCKED] {viol.get('path')} ({viol.get('status')}, "
                    f"-{viol.get('deleted_body_lines', 0)}L / -{viol.get('deleted_body_bytes', 0)}B, "
                    f"shingle={viol.get('union_shingle_conservation')}, "
                    f"lost_anchors={viol.get('unaccounted_anchor_count')}): {viol.get('reason')}"
                )

    return {
        "mode": "pre-commit",
        "workspace_mode": "factory" if factory else "active-desk",
        "staged_files_checked": len(acmr_staged),
        "overall_pass": len(issues) == 0,
        "status": "PASS" if not issues else "FAIL",
        "issues": issues,
    }


def print_preflight_report(report: dict[str, Any]) -> None:
    print(f"=== Executive Desk Pre-Flight Check ({report['workspace_mode']}) ===")
    rt = report["runtimes"]
    rt_summary = ", ".join(f"{k}:{'OK' if v['installed'] else 'MISSING'}" for k, v in rt["binaries"].items())
    print(f"[1] Lightweight Runtimes ({rt['effective_os']}) : {rt['status']} ({rt_summary})")
    for item in rt["missing"]:
        print(f"    - [FAIL] {item}")
    for w in rt["warnings"]:
        print(f"    - [WARN] {w}")

    pt = report["path_traps"]
    print(f"[2] Parent & Path Trap Check     : {pt['status']} ({pt['path']})")
    for w in pt["warnings"]:
        print(f"    - [WARN] {w}")

    fa = report["factory_assets"]
    print(f"[3] Factory Spawner Assets       : {fa['status']}")
    for issue in fa["issues"]:
        print(f"    - [FAIL] {issue}")

    tri = report["tri_agent_linking"]
    print(f"[4] Standard Harness & Linking   : {tri['status']} ({tri['mode']})")
    for issue in tri["issues"]:
        print(f"    - [FAIL] {issue}")
    for w in tri.get("warnings", []):
        print(f"    - [WARN] {w}")

    sk = report["skill_manifests"]
    print(f"[5] Agent Skills Frontmatter     : {sk['status']} ({len(sk['skills'])} skill(s))")
    for issue in sk["issues"]:
        print(f"    - [FAIL] {issue}")

    net = report["zero_outbound_network"]
    print(f"[6] Zero-Outbound-Network (R-E1) : {net['status']} (py={net['scanned_py']}, web={net['scanned_html']})")
    for issue in net["issues"]:
        print(f"    - [FAIL] {issue}")

    st = report["claude_settings"]
    print(f"[7] .claude/settings.json Lock   : {st['status']}")
    for issue in st["issues"]:
        print(f"    - [FAIL] {issue}")

    hk = report["hook_templates"]
    print(f"[8] Hook Templates (4 POSIX LF)  : {hk['status']}")
    for issue in hk["issues"]:
        print(f"    - [FAIL] {issue}")

    print("------------------------------------------------------------")
    print(f"PREFLIGHT RESULT                 : {'PASS (Exit Code 0)' if report['overall_pass'] else 'FAIL (Exit Code 1)'}")


def print_full_report(report: dict[str, Any]) -> None:
    print(f"=== Executive Desk Health, Security & No-Exfiltration Check ({report['workspace_mode']}) ===")
    rt = report["runtimes"]
    rt_summary = ", ".join(f"{k}:{'OK' if v['installed'] else 'MISSING'}" for k, v in rt["binaries"].items())
    print(f"[1] Lightweight Runtimes ({rt['effective_os']}) : {rt['status']} ({rt_summary})")
    for item in rt["missing"]:
        print(f"    - [FAIL] {item}")
    for w in rt["warnings"]:
        print(f"    - [WARN] {w}")

    pt = report["path_traps"]
    print(f"[2] Parent & Path Trap Check     : {pt['status']} ({pt['path']})")
    for w in pt["warnings"]:
        print(f"    - [WARN] {w}")

    tri = report["tri_agent_parity"]
    print(f"[3] Standard Harness & Linking   : {tri['status']} ({tri['mode']})")
    for issue in tri["issues"]:
        print(f"    - [FAIL] {issue}")
    for w in tri.get("warnings", []):
        print(f"    - [WARN] {w}")

    sk = report["skill_manifests"]
    print(f"[4] Agent Skills Frontmatter     : {sk['status']} ({len(sk['skills'])} skill(s))")
    for issue in sk["issues"]:
        print(f"    - [FAIL] {issue}")

    net = report["zero_outbound_network"]
    print(f"[5] Zero-Outbound-Network (R-E1) : {net['status']} (py={net['scanned_py']}, web={net['scanned_html']})")
    for issue in net["issues"]:
        print(f"    - [FAIL] {issue}")

    st = report["claude_settings"]
    print(f"[6] .claude/settings.json Lock   : {st['status']}")
    for issue in st["issues"]:
        print(f"    - [FAIL] {issue}")

    hk = report["git_hooks"]
    print(f"[7] Git Hooks (LF + Parity)      : {hk['status']}")
    for issue in hk["issues"]:
        print(f"    - [FAIL] {issue}")

    sec = report["maskitsec"]
    print(f"[8] MaskitSec Security Scan      : {sec['status']} (scanned {sec['scanned_text_files']} text files)")
    for issue in sec["issues"]:
        print(f"    - [FAIL] {issue}")

    okf = report["okf_bundle"]
    print(f"[9] OKF v0.3 Bundle (kb/)        : {okf['status']} ({okf['detail']})")
    for finding in okf.get("findings", []):
        lvl = str(finding.get("level", "")).lower()
        if lvl == "info":
            continue
        print(f"    - [{lvl.upper()} {finding.get('code', '')}] {finding.get('path')}: {finding.get('message')}")

    print("------------------------------------------------------------")
    print(f"OVERALL RESULT                   : {'PASS (Exit Code 0)' if report['overall_pass'] else 'FAIL (Exit Code 1)'}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description=(__doc__ or ""))
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report only.")
    parser.add_argument("--pre-commit", action="store_true", help="Run fast staged-only pre-commit verification.")
    parser.add_argument(
        "--preflight",
        action="store_true",
        help="Run read-only Act 1 preflight check (runtimes, path traps, Factory integrity, R-E1).",
    )
    parser.add_argument(
        "--allow-gitless",
        action="store_true",
        help="Allow missing git binary and missing .git/ directory (Gitless Mode).",
    )
    parser.add_argument(
        "--simulate-os",
        choices=["windows", "darwin"],
        default=None,
        help="Override detected OS for install guidance, path recommendations, and POSIX checks.",
    )
    parser.add_argument(
        "--simulate-path",
        default=None,
        help="Override path string for Parent & Path Trap Detection checks.",
    )
    parser.add_argument(
        "--desk-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Workspace root directory (defaults to parent of scripts/).",
    )
    args = parser.parse_args()

    desk_root = args.desk_root.expanduser().resolve()
    effective_os = detect_effective_os(args.simulate_os)

    if args.pre_commit:
        result = run_pre_commit_checks(desk_root)
        if args.as_json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            if result["overall_pass"]:
                print(
                    f"[PASS] pre-commit guard passed ({result['workspace_mode']}, "
                    f"{result['staged_files_checked']} staged file(s) checked)."
                )
            else:
                print("[FAIL] pre-commit guard blocked this commit:", file=sys.stderr)
                for issue in result["issues"]:
                    print(f"  - {issue}", file=sys.stderr)
        return 0 if result["overall_pass"] else 1

    if args.preflight:
        report = run_preflight_checks(desk_root, effective_os, args.simulate_path)
        if args.as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print_preflight_report(report)
        return 0 if report["overall_pass"] else 1

    gitless_allowed = args.allow_gitless or is_gitless_desk(desk_root) or (
        is_factory_mode(desk_root) and not (desk_root / ".git").is_dir()
    )
    inspected_path = args.simulate_path if args.simulate_path is not None else str(desk_root)

    runtimes_r = check_runtimes(effective_os, gitless_allowed=gitless_allowed)
    path_r = check_path_traps(inspected_path, effective_os)
    tri_r = check_tri_agent_linking(desk_root)
    skills_r = check_skill_manifests(desk_root)
    net_r = check_zero_outbound_network(desk_root)
    settings_r = check_claude_settings(desk_root)
    hooks_r = check_git_hooks(desk_root, effective_os, gitless_allowed=gitless_allowed)
    sec_r = check_maskitsec_full(desk_root)
    okf_r = check_okf_bundle(desk_root)

    failing = [
        name
        for name, section in (
            ("runtimes", runtimes_r),
            ("tri_agent_parity", tri_r),
            ("skill_manifests", skills_r),
            ("zero_outbound_network", net_r),
            ("claude_settings", settings_r),
            ("git_hooks", hooks_r),
            ("maskitsec", sec_r),
            ("okf_bundle", okf_r),
        )
        if section["status"] == "FAIL"
    ]

    report = {
        "desk_root": str(desk_root),
        "workspace_mode": "factory" if is_factory_mode(desk_root) else "active-desk",
        "gitless_mode": gitless_allowed and not (desk_root / ".git").is_dir(),
        "effective_os": effective_os,
        "overall_pass": len(failing) == 0,
        "failing_sections": failing,
        "runtimes": runtimes_r,
        "path_traps": path_r,
        "tri_agent_parity": tri_r,
        "skill_manifests": skills_r,
        "zero_outbound_network": net_r,
        "claude_settings": settings_r,
        "git_hooks": hooks_r,
        "maskitsec": sec_r,
        "okf_bundle": okf_r,
    }

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_full_report(report)

    return 0 if report["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
