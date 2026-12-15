#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Synchronize Executive Agentic Workspace (executive-desk-template v1.0.0).

Dual-mode, cross-platform (Windows 10/11 + macOS + Linux), 100% stdlib & offline synchronizer:
- Factory Mode: physical mirror .agents/skills/ -> .claude/skills/ (0 symlinks), verifies CLAUDE.md.
- Active Desk Mode (Git & Gitless): safely migrates any untracked skills from a real .claude/skills/
  dir into .agents/skills/ before creating OS-native links/junctions & hardlinks + 3-Way Auto-Heal,
  CLT-safe git resolution, core.hooksPath pinning, and non-destructive user hook backup.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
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

IGNORED_MIRROR_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__"}
VAR_PLACEHOLDER_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
VALID_STRATEGIES = {"auto", "symlink", "windows-fallback"}
FACTORY_HOOKS = ("pre-commit", "pre-push")
ACTIVE_DESK_HOOKS = ("pre-commit", "pre-push", "post-checkout", "post-merge")
TEMPLATE_ORIGIN_MARKERS = ("executive-desk-template", "workshop-desk-template")
WINDOWS_CMD_WRAPPED_BINS = {
    "npx",
    "npm",
    "pnpm",
    "yarn",
    "npx.cmd",
    "npm.cmd",
    "pnpm.cmd",
    "yarn.cmd",
}

_GIT_BIN_CACHE: str | None | bool = False


def is_factory_mode(desk_root: Path) -> bool:
    return (desk_root / "scripts" / "provision_desk.py").is_file()


def has_git_dir(desk_root: Path) -> bool:
    return (desk_root / ".git").is_dir()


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


def get_state_dir(desk_root: Path, create: bool = False) -> Path:
    git_dir = desk_root / ".git"
    if git_dir.is_dir():
        return git_dir
    desk_state = desk_root / ".desk"
    if create:
        desk_state.mkdir(parents=True, exist_ok=True)
    return desk_state


def is_ignored_mirror_path(rel_parts: tuple[str, ...]) -> bool:
    for part in rel_parts:
        if part in IGNORED_MIRROR_NAMES or part.endswith(".pyc") or part.endswith(".pyo"):
            return True
    return False


def chmod_posix(path: Path, mode: int) -> None:
    if os.name != "nt":
        os.chmod(path, mode)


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


def run_git(args: list[str], desk_root: Path) -> tuple[int, str, str]:
    git_bin = resolve_git_binary()
    if not git_bin:
        return 127, "", "git not available"
    try:
        proc = subprocess.run(
            [git_bin, *args],
            cwd=str(desk_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", "git not found"


def resolve_link_strategy(desk_root: Path, cli_strategy: str | None, persist: bool) -> str:
    git_strategy = desk_root / ".git" / "desk-link-strategy"
    desk_strategy = desk_root / ".desk" / "desk-link-strategy"

    if cli_strategy is not None:
        if persist:
            state_dir = get_state_dir(desk_root, create=True)
            target_file = state_dir / "desk-link-strategy"
            if cli_strategy in {"windows-fallback", "symlink"}:
                target_file.write_text(f"{cli_strategy}\n", encoding="utf-8", newline="\n")
            elif cli_strategy == "auto" and target_file.exists():
                target_file.unlink()
        return cli_strategy

    env_strategy = os.environ.get("DESK_LINK_STRATEGY", "").strip()
    if env_strategy in VALID_STRATEGIES:
        return env_strategy

    for candidate in (git_strategy, desk_strategy):
        if candidate.is_file():
            persisted = candidate.read_text(encoding="utf-8", errors="replace").strip()
            if persisted in VALID_STRATEGIES:
                return persisted

    return "auto"


def parse_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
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
            quote = val[0]
            val = val[1:-1]
            if quote == '"':
                val = val.replace('\\"', '"').replace("\\\\", "\\")
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        if key:
            out[key] = val
    return out


def is_satisfied_env_value(val: str) -> bool:
    s = val.strip()
    if not s:
        return False
    upper = s.upper()
    if s.startswith("<") and s.endswith(">"):
        return False
    if s.startswith("${") and s.endswith("}"):
        return False
    if upper.startswith(("YOUR_", "CHANGE_ME", "REPLACE_", "EXAMPLE_", "TODO")):
        return False
    return True


def init_env_file(desk_root: Path) -> str:
    env_path = desk_root / ".env"
    example_path = desk_root / ".env.example"
    if env_path.exists():
        chmod_posix(env_path, 0o600)
        return "existing"
    if example_path.is_file():
        content = example_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        env_path.write_text(content, encoding="utf-8", newline="\n")
        chmod_posix(env_path, 0o600)
        return "created_from_example"
    env_path.write_text("", encoding="utf-8", newline="\n")
    chmod_posix(env_path, 0o600)
    return "created_empty"


def detach_template_origin(desk_root: Path) -> str:
    if not has_git_dir(desk_root):
        return "gitless_skip"
    rc, out, _ = run_git(["remote", "get-url", "origin"], desk_root)
    if rc == 127:
        return "git_not_found"
    if rc != 0:
        return "no_origin"

    origin_url = out.strip()
    lowered = origin_url.lower()
    if any(marker in lowered for marker in TEMPLATE_ORIGIN_MARKERS):
        rm_rc, _, _ = run_git(["remote", "remove", "origin"], desk_root)
        if rm_rc == 0:
            print(
                "[INFO] 템플릿 원본 원격(origin) 연결을 안전하게 해제했습니다.\n"
                "       여러 PC 간 동기화가 필요하면 GitHub에서 본인 전용 Private 저장소를 만든 뒤\n"
                "       `git remote add origin <내-Private-저장소-URL>`로 연결하세요."
            )
            return "detached_template_origin"
        return "detach_failed"
    return "kept_custom_origin"


def verify_claude_md_factory(desk_root: Path) -> tuple[bool, str]:
    claude_md = desk_root / "CLAUDE.md"
    if claude_md.is_symlink():
        return False, "CLAUDE.md must be a regular file, not a symlink."
    if not claude_md.is_file():
        return False, "CLAUDE.md is missing."
    raw = claude_md.read_bytes()
    if b"\r\n" in raw:
        return False, "CLAUDE.md must use LF line endings."
    if raw != b"@AGENTS.md\n":
        return False, f"CLAUDE.md must contain exactly '@AGENTS.md\\n' (got {raw!r})."
    return True, "OK"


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
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            dp = current / d
            rel = dp.relative_to(root_dir)
            if dp.is_symlink() or is_junction(dp):
                symlinks.append(rel.as_posix())
                continue
            if is_ignored_mirror_path(rel.parts):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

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


def check_skills_parity_factory(desk_root: Path) -> tuple[bool, list[str]]:
    src_root = desk_root / ".agents" / "skills"
    dst_root = desk_root / ".claude" / "skills"
    issues: list[str] = []

    if not src_root.is_dir() or src_root.is_symlink() or is_junction(src_root):
        return False, [".agents/skills/ must exist as a regular directory (not a symlink)."]
    if dst_root.is_symlink() or is_junction(dst_root):
        return False, [".claude/skills/ must be a physical directory mirror in Factory Mode, not a symlink/junction."]
    if not dst_root.is_dir():
        return False, [".claude/skills/ directory is missing (run scripts/sync_desk.py)."]

    src_files, src_symlinks = collect_skill_files(src_root)
    dst_files, dst_symlinks = collect_skill_files(dst_root)

    for s in src_symlinks:
        issues.append(f"Symlink detected in .agents/skills/{s}")
    for s in dst_symlinks:
        issues.append(f"Symlink detected in .claude/skills/{s}")

    missing = sorted(set(src_files) - set(dst_files))
    extra = sorted(set(dst_files) - set(src_files))
    diff = sorted(k for k in (set(src_files) & set(dst_files)) if src_files[k] != dst_files[k])

    for rel in missing:
        issues.append(f"Missing in .claude/skills/: {rel}")
    for rel in extra:
        issues.append(f"Stale file in .claude/skills/: {rel}")
    for rel in diff:
        issues.append(f"Byte mismatch in .claude/skills/: {rel}")

    return len(issues) == 0, issues


def preserve_real_claude_skills_before_relink(desk_root: Path, claude_skills: Path, agents_skills: Path) -> None:
    """Migrate any untracked user skills from a real .claude/skills dir before relinking (M-16)."""
    if claude_skills.is_symlink() or is_junction(claude_skills) or not claude_skills.is_dir():
        return
    try:
        if agents_skills.exists() and os.path.samefile(claude_skills, agents_skills):
            return
    except OSError:
        pass

    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root: Path | None = None

    for entry in sorted(claude_skills.iterdir()):
        if entry.name in IGNORED_MIRROR_NAMES or entry.name.startswith("."):
            continue
        target_in_agents = agents_skills / entry.name
        if not target_in_agents.exists():
            if entry.is_dir():
                shutil.copytree(entry, target_in_agents, symlinks=False)
            elif entry.is_file():
                shutil.copy2(entry, target_in_agents)
            print(f"[HEAL] .claude/skills/{entry.name} 스킬을 .agents/skills/{entry.name} 정본으로 안전 이전했습니다.")
        else:
            # Check if identical; if diverged, back up into .desk/orphaned-claude-skills-<ts>/
            identical = False
            if entry.is_dir() and target_in_agents.is_dir():
                src_f, _ = collect_skill_files(entry)
                dst_f, _ = collect_skill_files(target_in_agents)
                identical = src_f == dst_f
            elif entry.is_file() and target_in_agents.is_file():
                identical = entry.read_bytes() == target_in_agents.read_bytes()
            if not identical:
                if backup_root is None:
                    backup_root = desk_root / ".desk" / f"orphaned-claude-skills-{ts}"
                    backup_root.mkdir(parents=True, exist_ok=True)
                dst_bak = backup_root / entry.name
                if entry.is_dir():
                    shutil.copytree(entry, dst_bak, symlinks=False)
                elif entry.is_file():
                    shutil.copy2(entry, dst_bak)
                print(
                    f"[WARN] .claude/skills/{entry.name}의 상이한 변경본을 유실 방지를 위해 "
                    f"{dst_bak.relative_to(desk_root).as_posix()}에 백업했습니다."
                )


def safely_remove_skills_dest(claude_skills: Path, agents_skills: Path) -> None:
    """Safely remove `.claude/skills` without EVER recursing into `.agents/skills`."""
    if claude_skills.is_symlink():
        if os.name == "nt":
            try:
                os.rmdir(claude_skills)
            except OSError:
                claude_skills.unlink()
        else:
            claude_skills.unlink()
        return

    if is_junction(claude_skills):
        os.rmdir(claude_skills)
        return

    if not claude_skills.exists():
        return

    if agents_skills.exists():
        try:
            if os.path.samefile(claude_skills, agents_skills):
                os.rmdir(claude_skills)
                return
        except OSError:
            pass

    if claude_skills.is_dir():
        shutil.rmtree(claude_skills)
    else:
        claude_skills.unlink()


def sync_skills_mirror_factory(desk_root: Path) -> tuple[bool, dict[str, int], list[str]]:
    src_root = desk_root / ".agents" / "skills"
    dst_root = desk_root / ".claude" / "skills"
    stats = {"copied": 0, "unchanged": 0, "deleted": 0}
    errors: list[str] = []

    if not src_root.is_dir() or src_root.is_symlink() or is_junction(src_root):
        return False, stats, [".agents/skills/ must exist as a regular directory (not a symlink)."]

    src_files, src_symlinks = collect_skill_files(src_root)
    if src_symlinks:
        return False, stats, [f"Symlink not allowed in .agents/skills/: {s}" for s in src_symlinks]

    if dst_root.is_symlink() or is_junction(dst_root):
        safely_remove_skills_dest(dst_root, src_root)
    elif dst_root.exists() and not dst_root.is_dir():
        dst_root.unlink()
    dst_root.mkdir(parents=True, exist_ok=True)

    for dirpath, dirnames, filenames in os.walk(dst_root, topdown=False, followlinks=False):
        current = Path(dirpath)
        for f in filenames:
            fp = current / f
            rel = fp.relative_to(dst_root)
            rel_posix = rel.as_posix()
            if fp.is_symlink() or is_ignored_mirror_path(rel.parts) or rel_posix not in src_files:
                fp.unlink()
                stats["deleted"] += 1
        for d in dirnames:
            dp = current / d
            rel = dp.relative_to(dst_root)
            if dp.is_symlink() or is_junction(dp):
                safely_remove_skills_dest(dp, src_root)
                stats["deleted"] += 1
            elif is_ignored_mirror_path(rel.parts):
                shutil.rmtree(dp)
                stats["deleted"] += 1
            else:
                src_dir = src_root / rel
                if not src_dir.is_dir():
                    shutil.rmtree(dp)
                    stats["deleted"] += 1

    for rel_posix, raw_bytes in sorted(src_files.items()):
        src_path = src_root / rel_posix
        dst_path = dst_root / rel_posix
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        if dst_path.is_symlink():
            dst_path.unlink()
        if dst_path.is_file() and dst_path.read_bytes() == raw_bytes:
            stats["unchanged"] += 1
        else:
            dst_path.write_bytes(raw_bytes)
            stats["copied"] += 1
        if os.name != "nt":
            os.chmod(dst_path, stat.S_IMODE(src_path.stat().st_mode))

    ok, verify_issues = check_skills_parity_factory(desk_root)
    if not ok:
        errors.extend(verify_issues)
    return ok, stats, errors


def create_windows_junction(src_dir: Path, dst_dir: Path) -> None:
    src_resolved = str(src_dir.resolve())
    if src_resolved.startswith("\\\\?\\") and not src_resolved.startswith("\\\\?\\UNC\\"):
        src_resolved = src_resolved[4:]
    dst_str = str(dst_dir)
    if dst_str.startswith("\\\\?\\") and not dst_str.startswith("\\\\?\\UNC\\"):
        dst_str = dst_str[4:]
    try:
        import _winapi  # type: ignore[import-not-found]

        _winapi.CreateJunction(src_resolved, dst_str)
        return
    except Exception:
        pass

    proc = subprocess.run(
        ["cmd", "/c", "mklink", "/J", dst_str, src_resolved],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise OSError(f"Failed to create NTFS Junction {dst_str} -> {src_resolved}: {detail}")


def is_valid_active_skills_link(desk_root: Path, strategy: str) -> tuple[bool, str]:
    agents_skills = desk_root / ".agents" / "skills"
    claude_skills = desk_root / ".claude" / "skills"

    if not agents_skills.is_dir() or agents_skills.is_symlink() or is_junction(agents_skills):
        return False, ".agents/skills/ must exist as a regular directory."

    linked = claude_skills.is_symlink() or is_junction(claude_skills)
    if not linked:
        if claude_skills.exists():
            return False, ".claude/skills is a regular file/directory instead of an OS-native link/junction."
        return False, ".claude/skills link is missing."

    if os.name == "nt":
        if strategy == "windows-fallback" and not is_junction(claude_skills):
            return False, ".claude/skills must be an NTFS Junction under windows-fallback."
        if strategy == "symlink" and not claude_skills.is_symlink():
            return False, ".claude/skills must be a symlink under symlink strategy."

    try:
        if not claude_skills.is_dir():
            return False, ".claude/skills link target does not exist (broken link/junction)."
        if not os.path.samefile(claude_skills, agents_skills):
            return False, ".claude/skills link points to a different directory (stale target)."
    except OSError as exc:
        return False, f".claude/skills link verification error: {exc}"

    kind = "junction" if is_junction(claude_skills) else "symlink"
    return True, kind


def sync_active_skills_link(desk_root: Path, strategy: str) -> tuple[bool, str]:
    agents_skills = desk_root / ".agents" / "skills"
    claude_skills = desk_root / ".claude" / "skills"

    if not agents_skills.is_dir() or agents_skills.is_symlink() or is_junction(agents_skills):
        return False, ".agents/skills/ must exist as a regular directory."

    ok, detail = is_valid_active_skills_link(desk_root, strategy)
    if ok:
        return True, f"{detail}(ok)"

    (desk_root / ".claude").mkdir(parents=True, exist_ok=True)
    preserve_real_claude_skills_before_relink(desk_root, claude_skills, agents_skills)
    safely_remove_skills_dest(claude_skills, agents_skills)

    rel_target = os.path.join("..", ".agents", "skills") if os.name == "nt" else "../.agents/skills"
    try:
        if strategy == "symlink":
            os.symlink(rel_target, claude_skills, target_is_directory=True)
            created_kind = "symlink"
        elif strategy == "windows-fallback":
            if os.name == "nt":
                create_windows_junction(agents_skills, claude_skills)
                created_kind = "junction"
            else:
                os.symlink(rel_target, claude_skills, target_is_directory=True)
                created_kind = "symlink(posix-sim)"
        else:  # auto
            try:
                os.symlink(rel_target, claude_skills, target_is_directory=True)
                created_kind = "symlink"
            except OSError:
                if os.name == "nt":
                    create_windows_junction(agents_skills, claude_skills)
                    created_kind = "junction"
                else:
                    raise
    except OSError as exc:
        return False, f"Failed to link .claude/skills -> .agents/skills: {exc}"

    verify_ok, verify_msg = is_valid_active_skills_link(desk_root, strategy)
    if not verify_ok:
        return False, verify_msg

    # If upgrading from pure_agent_fallback, update .desk/mode.json reason cleanly
    mode_file = desk_root / ".desk" / "mode.json"
    if mode_file.is_file():
        try:
            mode_data = json.loads(mode_file.read_text(encoding="utf-8"))
            if isinstance(mode_data, dict) and mode_data.get("reason") == "pure_agent_fallback":
                mode_data["reason"] = "gitless_upgraded"
                mode_file.write_text(json.dumps(mode_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        except (json.JSONDecodeError, OSError):
            pass

    return True, f"{created_kind}(linked)"


def git_has_head(desk_root: Path) -> bool:
    if not has_git_dir(desk_root):
        return False
    rc, _, _ = run_git(["rev-parse", "--verify", "HEAD"], desk_root)
    return rc == 0


def git_show_text(desk_root: Path, spec: str) -> str | None:
    if not git_has_head(desk_root):
        return None
    rc, out, _ = run_git(["show", spec], desk_root)
    if rc != 0:
        return None
    return out.replace("\r\n", "\n")


def git_staged_paths(desk_root: Path) -> set[str]:
    if not has_git_dir(desk_root):
        return set()
    rc, out, _ = run_git(["-c", "core.quotePath=false", "diff", "--cached", "--name-only"], desk_root)
    if rc != 0:
        return set()
    return {line.strip() for line in out.splitlines() if line.strip()}


def check_active_claude_md(desk_root: Path, strategy: str) -> tuple[bool, str]:
    agents_md = desk_root / "AGENTS.md"
    claude_md = desk_root / "CLAUDE.md"

    if agents_md.is_symlink() or not agents_md.is_file():
        return False, "AGENTS.md must exist as a regular file."
    if not claude_md.exists() and not claude_md.is_symlink():
        return False, "CLAUDE.md link is missing."

    if strategy == "windows-fallback":
        if claude_md.is_symlink():
            return False, "CLAUDE.md must be a hardlink under windows-fallback strategy."
        try:
            if not claude_md.is_file() or not os.path.samefile(agents_md, claude_md):
                return False, "CLAUDE.md is not hardlinked to AGENTS.md (needs auto-heal)."
        except OSError as exc:
            return False, f"CLAUDE.md hardlink check failed: {exc}"
        return True, "hardlink"

    if claude_md.is_symlink():
        try:
            if claude_md.is_file() and os.path.samefile(claude_md, agents_md):
                return True, "symlink"
        except OSError:
            pass
        return False, "CLAUDE.md symlink does not resolve to AGENTS.md."

    if strategy == "symlink":
        return False, "CLAUDE.md must be a symlink under symlink strategy."

    try:
        if claude_md.is_file() and os.path.samefile(agents_md, claude_md) and claude_md.read_bytes() == agents_md.read_bytes():
            return True, "hardlink"
    except OSError:
        pass
    return False, "CLAUDE.md diverged from AGENTS.md (needs scripts/sync_desk.py)."


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_agents_hash(desk_root: Path) -> str | None:
    for candidate in (desk_root / ".git" / "desk-agents-hash", desk_root / ".desk" / "desk-agents-hash"):
        if candidate.is_file():
            val = candidate.read_text(encoding="utf-8", errors="replace").strip()
            if val:
                return val
    return None


def write_agents_hash(desk_root: Path, digest: str) -> None:
    state_dir = get_state_dir(desk_root, create=True)
    (state_dir / "desk-agents-hash").write_text(f"{digest}\n", encoding="utf-8", newline="\n")


def is_effective_windows(simulate_os: str | None) -> bool:
    if simulate_os == "windows":
        return True
    if simulate_os == "darwin":
        return False
    return os.name == "nt"


def sync_active_claude_md(desk_root: Path, strategy: str) -> tuple[bool, str]:
    agents_md = desk_root / "AGENTS.md"
    claude_md = desk_root / "CLAUDE.md"

    if agents_md.is_symlink() or not agents_md.is_file():
        return False, "AGENTS.md must exist as a regular file."

    has_head = git_has_head(desk_root)
    staged_before = git_staged_paths(desk_root) if has_head else set()
    claude_was_staged = "CLAUDE.md" in staged_before
    healed_note = ""

    if claude_md.exists() and not claude_md.is_symlink():
        same_inode = False
        try:
            same_inode = os.path.samefile(agents_md, claude_md)
        except OSError:
            same_inode = False

        if not same_inode:
            agents_text = agents_md.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            claude_text = claude_md.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            agents_hash = sha256_text(agents_text)
            claude_hash = sha256_text(claude_text)
            last_hash = read_agents_hash(desk_root)

            conflict_msg = (
                "[CONFLICT] AGENTS.md와 CLAUDE.md가 서로 다르게 수정되어 자동 병합을 중단했습니다.\n"
                "           두 파일의 변경 사항을 AGENTS.md 하나로 합친 뒤 CLAUDE.md를 삭제하고\n"
                "           `UV_OFFLINE=1 uv run --no-cache --script scripts/sync_desk.py`를 실행하세요."
            )

            if claude_text.strip() in {"", "@AGENTS.md"} or claude_text == agents_text:
                pass
            elif last_hash is not None and claude_hash == last_hash and agents_hash != last_hash:
                print("[HEAL] AGENTS.md 최신 상태(또는 롤백 상태)에 맞춰 CLAUDE.md 링크를 재결합했습니다.")
                healed_note = "+healed-from-agents"
            elif last_hash is not None and agents_hash == last_hash and claude_hash != last_hash:
                agents_md.write_text(claude_text, encoding="utf-8", newline="\n")
                if claude_was_staged:
                    run_git(["add", "--", "AGENTS.md"], desk_root)
                print("[HEAL] CLAUDE.md 변경 사항을 AGENTS.md 정본에 반영하고 링크를 재결합했습니다.")
                healed_note = "+healed-from-claude"
            elif last_hash is None:
                head_agents = git_show_text(desk_root, "HEAD:AGENTS.md")
                if head_agents is not None and agents_text == head_agents and claude_text != head_agents:
                    agents_md.write_text(claude_text, encoding="utf-8", newline="\n")
                    if claude_was_staged:
                        run_git(["add", "--", "AGENTS.md"], desk_root)
                    print("[HEAL] CLAUDE.md 변경 사항을 AGENTS.md 정본에 반영하고 링크를 재결합했습니다.")
                    healed_note = "+healed-from-claude"
                elif head_agents is not None and claude_text == head_agents and agents_text != head_agents:
                    print("[HEAL] AGENTS.md 최신 상태(또는 롤백 상태)에 맞춰 CLAUDE.md 링크를 재결합했습니다.")
                    healed_note = "+healed-from-agents"
                else:
                    print(conflict_msg, file=sys.stderr)
                    return False, "conflict"
            else:
                print(conflict_msg, file=sys.stderr)
                return False, "conflict"

    link_kind = ""
    try:
        if strategy == "windows-fallback":
            already_hardlinked = (
                claude_md.exists()
                and not claude_md.is_symlink()
                and os.path.samefile(agents_md, claude_md)
            )
            if not already_hardlinked:
                if claude_md.is_symlink() or claude_md.exists():
                    claude_md.unlink()
                os.link(agents_md, claude_md)
            link_kind = "hardlink"
        else:
            already_symlinked = False
            if claude_md.is_symlink() and claude_md.is_file():
                try:
                    already_symlinked = os.path.samefile(claude_md, agents_md)
                except OSError:
                    already_symlinked = False

            if already_symlinked:
                link_kind = "symlink"
            else:
                if claude_md.is_symlink() or claude_md.exists():
                    claude_md.unlink()
                try:
                    os.symlink("AGENTS.md", claude_md)
                    link_kind = "symlink"
                except OSError:
                    if strategy == "auto":
                        os.link(agents_md, claude_md)
                        link_kind = "hardlink"
                    else:
                        raise
    except OSError as exc:
        return False, f"Failed to link CLAUDE.md -> AGENTS.md: {exc}"

    if has_head:
        staged_now = git_staged_paths(desk_root)
        head_claude = git_show_text(desk_root, "HEAD:CLAUDE.md")
        if "CLAUDE.md" in staged_now and head_claude is not None and head_claude.strip() == "@AGENTS.md":
            run_git(["update-index", "--no-skip-worktree", "CLAUDE.md"], desk_root)
            run_git(["reset", "-q", "HEAD", "--", "CLAUDE.md"], desk_root)

        tracked_rc, _, _ = run_git(["ls-files", "--error-unmatch", "CLAUDE.md"], desk_root)
        if tracked_rc == 0:
            run_git(["update-index", "--skip-worktree", "CLAUDE.md"], desk_root)

    final_agents_text = agents_md.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    write_agents_hash(desk_root, sha256_text(final_agents_text))

    return True, f"{link_kind}{healed_note}"


def collect_placeholders(obj: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(obj, str):
        found.update(VAR_PLACEHOLDER_RE.findall(obj))
    elif isinstance(obj, list):
        for item in obj:
            found.update(collect_placeholders(item))
    elif isinstance(obj, dict):
        for v in obj.values():
            found.update(collect_placeholders(v))
    return found


def substitute_placeholders(obj: Any, env: dict[str, str]) -> Any:
    if isinstance(obj, str):
        return VAR_PLACEHOLDER_RE.sub(lambda m: env[m.group(1)], obj)
    if isinstance(obj, list):
        return [substitute_placeholders(item, env) for item in obj]
    if isinstance(obj, dict):
        return {k: substitute_placeholders(v, env) for k, v in obj.items()}
    return obj


def to_claude_mcp_entry(entry: dict[str, Any]) -> dict[str, Any]:
    out = dict(entry)
    if "serverUrl" in out:
        url = out.pop("serverUrl")
        converted: dict[str, Any] = {"type": "http", "url": url}
        converted.update(out)
        return converted
    return out


def format_toml_value(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, str):
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, list):
        return "[" + ", ".join(format_toml_value(x) for x in val) + "]"
    if isinstance(val, dict):
        pairs = [f"{json.dumps(str(k), ensure_ascii=False)} = {format_toml_value(v)}" for k, v in val.items()]
        return "{ " + ", ".join(pairs) + " }"
    return json.dumps(str(val), ensure_ascii=False)


def render_codex_toml(active_servers: dict[str, dict[str, Any]]) -> str:
    lines = [
        "# OpenAI Codex CLI Project MCP Configuration (.codex/config.toml)",
        "# Auto-generated by scripts/sync_desk.py from .env and template configs.",
        "",
    ]
    for idx, (name, cfg) in enumerate(active_servers.items()):
        if idx > 0:
            lines.append("")
        key_name = name if re.match(r"^[A-Za-z0-9_-]+$", name) else json.dumps(name, ensure_ascii=False)
        lines.append(f"[mcp_servers.{key_name}]")
        if "command" in cfg:
            lines.append(f"command = {format_toml_value(cfg['command'])}")
            if "args" in cfg:
                lines.append(f"args = {format_toml_value(cfg['args'])}")
            if "env" in cfg and isinstance(cfg["env"], dict):
                lines.append(f"env = {format_toml_value(cfg['env'])}")
        else:
            url = cfg.get("url") or cfg.get("serverUrl")
            if url:
                lines.append(f"url = {format_toml_value(url)}")
            headers = cfg.get("http_headers") or cfg.get("headers")
            if headers and isinstance(headers, dict):
                lines.append(f"http_headers = {format_toml_value(headers)}")
    return "\n".join(lines) + "\n"


def normalize_mcp_command_for_os(cfg: dict[str, Any], is_windows: bool) -> dict[str, Any]:
    out = dict(cfg)
    if not is_windows:
        return out
    raw_cmd = out.get("command")
    if not isinstance(raw_cmd, str):
        return out
    cmd_stripped = raw_cmd.strip()
    basename = cmd_stripped.replace("\\", "/").rsplit("/", 1)[-1]
    lower_base = basename.lower()
    if lower_base not in WINDOWS_CMD_WRAPPED_BINS:
        return out
    has_sep = ("/" in cmd_stripped) or ("\\" in cmd_stripped)
    if has_sep:
        base_cmd = cmd_stripped[:-4] if cmd_stripped.lower().endswith(".cmd") else cmd_stripped
    else:
        base_cmd = lower_base[:-4] if lower_base.endswith(".cmd") else lower_base
    existing_args = out.get("args")
    if isinstance(existing_args, list):
        new_args = ["/c", base_cmd, *existing_args]
    elif existing_args is None:
        new_args = ["/c", base_cmd]
    else:
        new_args = ["/c", base_cmd, str(existing_args)]
    out["command"] = "cmd"
    out["args"] = new_args
    return out


def sync_optional_mcp(desk_root: Path, env: dict[str, str], is_windows: bool | None = None) -> tuple[bool, str]:
    effective_win = (os.name == "nt") if is_windows is None else is_windows
    json_example = desk_root / ".agents" / "mcp_config.json.example"
    toml_example = desk_root / ".codex" / "config.toml.example"

    candidate_servers: dict[str, dict[str, Any]] = {}

    if json_example.is_file():
        try:
            parsed_json = json.loads(json_example.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return False, f"Invalid JSON in .agents/mcp_config.json.example: {exc}"
        raw_servers = parsed_json.get("mcpServers", {}) if isinstance(parsed_json, dict) else {}
        if isinstance(raw_servers, dict):
            for name, cfg in raw_servers.items():
                if isinstance(cfg, dict) and cfg.get("disabled") is not True:
                    candidate_servers[name] = cfg

    if toml_example.is_file():
        try:
            parsed_toml = tomllib.loads(toml_example.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            return False, f"Invalid TOML in .codex/config.toml.example: {exc}"
        raw_toml_servers = parsed_toml.get("mcp_servers", {}) if isinstance(parsed_toml, dict) else {}
        if isinstance(raw_toml_servers, dict):
            for name, cfg in raw_toml_servers.items():
                if name not in candidate_servers and isinstance(cfg, dict) and cfg.get("disabled") is not True:
                    candidate_servers[name] = cfg

    active_servers: dict[str, dict[str, Any]] = {}
    for name, cfg in candidate_servers.items():
        placeholders = collect_placeholders(cfg)
        if all(is_satisfied_env_value(env.get(var, "")) for var in placeholders):
            rendered = substitute_placeholders(cfg, env)
            rendered.pop("disabled", None)
            rendered = normalize_mcp_command_for_os(rendered, effective_win)
            active_servers[name] = rendered

    if not active_servers:
        return True, "skipped (no active MCP keys in .env)"

    agy_servers: dict[str, dict[str, Any]] = {}
    for name, cfg in active_servers.items():
        entry = dict(cfg)
        if "url" in entry and "serverUrl" not in entry:
            entry["serverUrl"] = entry.pop("url")
        if "http_headers" in entry and "headers" not in entry:
            entry["headers"] = entry.pop("http_headers")
        agy_servers[name] = entry
    agy_text = json.dumps({"mcpServers": agy_servers}, indent=2, ensure_ascii=False) + "\n"
    json.loads(agy_text)
    agy_path = desk_root / ".agents" / "mcp_config.json"
    agy_path.parent.mkdir(parents=True, exist_ok=True)
    agy_path.write_text(agy_text, encoding="utf-8", newline="\n")
    chmod_posix(agy_path, 0o600)

    claude_servers = {name: to_claude_mcp_entry(cfg) for name, cfg in agy_servers.items()}
    claude_text = json.dumps({"mcpServers": claude_servers}, indent=2, ensure_ascii=False) + "\n"
    json.loads(claude_text)
    claude_path = desk_root / ".mcp.json"
    claude_path.write_text(claude_text, encoding="utf-8", newline="\n")
    chmod_posix(claude_path, 0o600)

    codex_text = render_codex_toml(active_servers)
    try:
        tomllib.loads(codex_text)
    except tomllib.TOMLDecodeError as exc:
        return False, f"Generated .codex/config.toml failed TOML validation: {exc}"
    codex_path = desk_root / ".codex" / "config.toml"
    codex_path.parent.mkdir(parents=True, exist_ok=True)
    codex_path.write_text(codex_text, encoding="utf-8", newline="\n")
    chmod_posix(codex_path, 0o600)

    return True, f"synced ({', '.join(sorted(active_servers))})"


def install_git_hooks(desk_root: Path, hook_names: tuple[str, ...]) -> tuple[bool, str]:
    git_dir = desk_root / ".git"
    if not git_dir.is_dir():
        return True, "skipped (gitless / no .git directory)"

    # Ensure global core.hooksPath does not silently disable MaskitSec hooks
    rc_hp, out_hp, _ = run_git(["config", "--get", "core.hooksPath"], desk_root)
    hp_val = out_hp.strip()
    if rc_hp == 0 and hp_val:
        resolved_hp = Path(hp_val) if Path(hp_val).is_absolute() else (desk_root / hp_val)
        if resolved_hp.resolve() != (git_dir / "hooks").resolve():
            run_git(["config", "--local", "core.hooksPath", ".git/hooks"], desk_root)
            print(f"[INFO] 전역 core.hooksPath({hp_val}) 대신 로컬 .git/hooks를 사용하도록 설정했습니다.")

    hooks_src = desk_root / "scripts" / "hooks"
    hooks_dst = git_dir / "hooks"
    hooks_dst.mkdir(parents=True, exist_ok=True)

    installed: list[str] = []
    for hook_name in hook_names:
        src = hooks_src / hook_name
        if not src.is_file():
            return False, f"Missing hook source: scripts/hooks/{hook_name}"
        content = src.read_text(encoding="utf-8").replace("\r\n", "\n")
        dst = hooks_dst / hook_name
        if dst.is_file():
            existing = dst.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            if existing != content and "scripts/check_desk.py" not in existing and "scripts/sync_desk.py" not in existing and "MaskitSec Push Guard" not in existing:
                bak = hooks_dst / f"{hook_name}.user-backup"
                bak.write_text(existing, encoding="utf-8", newline="\n")
                print(f"[INFO] 기존 사용자 훅을 {bak.name}에 백업한 뒤 보안 훅을 설치했습니다.")
        dst.write_text(content, encoding="utf-8", newline="\n")
        chmod_posix(dst, 0o755)
        installed.append(hook_name)

    return True, f"installed ({', '.join(installed)})"


def run_factory_mode(desk_root: Path, args: argparse.Namespace) -> int:
    if args.heal_links or args.quiet_hooks:
        return 0

    if args.check_only:
        claude_ok, claude_msg = verify_claude_md_factory(desk_root)
        mirror_ok, mirror_issues = check_skills_parity_factory(desk_root)
        if claude_ok and mirror_ok:
            print("[PASS] sync_desk --check-only (factory) | CLAUDE.md=OK | .agents/skills <-> .claude/skills=IN_SYNC")
            return 0
        print("[FAIL] sync_desk --check-only (factory) detected drift:", file=sys.stderr)
        if not claude_ok:
            print(f"  - CLAUDE.md: {claude_msg}", file=sys.stderr)
        for issue in mirror_issues:
            print(f"  - {issue}", file=sys.stderr)
        return 1

    env_status = "skipped_factory"
    origin_status = "skipped_factory"
    if args.init:
        print(
            "[INFO] 현재 폴더는 executive-desk-template(불변 템플릿 팩토리)입니다.\n"
            "       원본 템플릿을 보호하기 위해 .env 생성과 origin 해제를 건너뜁니다.\n"
            "       개인 비서실을 생성하려면 에이전트에서 \"안녕\"을 입력하거나\n"
            "       `UV_OFFLINE=1 uv run --no-cache --script scripts/provision_desk.py`를 실행하세요."
        )

    claude_ok, claude_msg = verify_claude_md_factory(desk_root)
    if not claude_ok:
        print(f"[FAIL] CLAUDE.md check failed: {claude_msg}", file=sys.stderr)
        return 1

    mirror_ok, mirror_stats, mirror_errors = sync_skills_mirror_factory(desk_root)
    if not mirror_ok:
        print("[FAIL] Skills mirror failed:", file=sys.stderr)
        for err in mirror_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    hooks_ok, hooks_status = install_git_hooks(desk_root, FACTORY_HOOKS)
    if not hooks_ok:
        print(f"[FAIL] Git hooks installation failed: {hooks_status}", file=sys.stderr)
        return 1

    print(
        f"[PASS] sync_desk (factory) complete | env={env_status} | origin={origin_status} | "
        f"skills(copied={mirror_stats['copied']}, unchanged={mirror_stats['unchanged']}, deleted={mirror_stats['deleted']}) | "
        f"hooks={hooks_status}"
    )
    return 0


def run_active_desk_mode(desk_root: Path, args: argparse.Namespace) -> int:
    strategy = resolve_link_strategy(desk_root, args.link_strategy, persist=(not args.check_only))
    git_label = "git" if has_git_dir(desk_root) else "gitless"

    if args.check_only:
        claude_ok, claude_msg = check_active_claude_md(desk_root, strategy)
        skills_ok, skills_msg = is_valid_active_skills_link(desk_root, strategy)
        if claude_ok and skills_ok:
            print(
                f"[PASS] sync_desk --check-only (active-desk/{git_label}, strategy={strategy}) | "
                f"CLAUDE.md={claude_msg} | .claude/skills={skills_msg}"
            )
            return 0
        print(
            f"[FAIL] sync_desk --check-only (active-desk/{git_label}, strategy={strategy}) detected drift:",
            file=sys.stderr,
        )
        if not claude_ok:
            print(f"  - CLAUDE.md: {claude_msg}", file=sys.stderr)
        if not skills_ok:
            print(f"  - .claude/skills: {skills_msg}", file=sys.stderr)
        return 1

    if args.heal_links:
        skills_ok, skills_status = sync_active_skills_link(desk_root, strategy)
        if not skills_ok:
            print(f"[FAIL] Skills link heal failed: {skills_status}", file=sys.stderr)
            return 1
        claude_ok, claude_status = sync_active_claude_md(desk_root, strategy)
        if not claude_ok:
            if claude_status != "conflict":
                print(f"[FAIL] CLAUDE.md link heal failed: {claude_status}", file=sys.stderr)
            return 1
        return 0

    env_status = "untouched"
    origin_status = "untouched"
    if args.init:
        env_status = init_env_file(desk_root)
        origin_status = detach_template_origin(desk_root)

    skills_ok, skills_status = sync_active_skills_link(desk_root, strategy)
    if not skills_ok:
        print(f"[FAIL] Skills link sync failed: {skills_status}", file=sys.stderr)
        return 1

    claude_ok, claude_status = sync_active_claude_md(desk_root, strategy)
    if not claude_ok:
        if claude_status != "conflict":
            print(f"[FAIL] CLAUDE.md link sync failed: {claude_status}", file=sys.stderr)
        return 1

    env = parse_env_file(desk_root / ".env")
    mcp_ok, mcp_status = sync_optional_mcp(desk_root, env, is_windows=is_effective_windows(args.simulate_os))
    if not mcp_ok:
        print(f"[FAIL] MCP sync failed: {mcp_status}", file=sys.stderr)
        return 1

    hooks_ok, hooks_status = install_git_hooks(desk_root, ACTIVE_DESK_HOOKS)
    if not hooks_ok:
        print(f"[FAIL] Git hooks installation failed: {hooks_status}", file=sys.stderr)
        return 1

    if not args.quiet_hooks:
        print(
            f"[PASS] sync_desk (active-desk/{git_label}, strategy={strategy}) complete | env={env_status} | "
            f"origin={origin_status} | skills={skills_status} | claude_md={claude_status} | "
            f"mcp={mcp_status} | hooks={hooks_status}"
        )
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description=(__doc__ or "").replace("%", "%%"))
    parser.add_argument(
        "--init",
        action="store_true",
        help="Initialize .env from .env.example if missing and detach template origin remote (Active Desk Mode).",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Verify skills mirror/links and CLAUDE.md without modifying files.",
    )
    parser.add_argument(
        "--heal-links",
        action="store_true",
        help="Reconcile and auto-heal OS-native links and Git --skip-worktree (pre-commit fast path).",
    )
    parser.add_argument(
        "--quiet-hooks",
        action="store_true",
        help="Refresh OS-native links, hooks, and --skip-worktree quietly (post-checkout/post-merge).",
    )
    parser.add_argument(
        "--link-strategy",
        choices=["auto", "symlink", "windows-fallback"],
        default=None,
        help="Linking strategy in Active Desk Mode (defaults to DESK_LINK_STRATEGY, persisted file, or auto).",
    )
    parser.add_argument(
        "--simulate-os",
        choices=["windows", "darwin"],
        default=None,
        help="Override detected OS for MCP command normalization (defaults to real OS).",
    )
    parser.add_argument(
        "--desk-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Workspace root directory (defaults to parent of scripts/).",
    )
    args = parser.parse_args()

    desk_root = args.desk_root.expanduser().resolve()
    if is_factory_mode(desk_root):
        return run_factory_mode(desk_root, args)
    return run_active_desk_mode(desk_root, args)


if __name__ == "__main__":
    sys.exit(main())
