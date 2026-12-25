#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Immutable Factory Spawner for Executive Agentic Workspace (executive-desk-template v1.2.0).

Spawns a brand-new sibling executive workspace (`../<slug>-desk`) from the immutable
`executive-desk-template` factory without modifying a single byte inside the template:

1. Safe Parent Resolution (R-E3):
   - Uses explicit `--parent-dir` when provided.
   - Otherwise auto-escapes Windows double-nested ZIP wrapper
     (`TEMPLATE_ROOT.parent.name.lower() == TEMPLATE_ROOT.name.lower()`) unless
     `--no-auto-escape-wrapper` is passed.
   - Blocks OS Temp / `.zip` preview paths with a clear Korean error showing the exact
     safe `--parent-dir` command.
   - Emits a loud `[WARN]` when spawning inside `Downloads` or Cloud-Sync folders while proceeding.
2. Copies allowlisted runtime files (including `archive/{runs,logs}/.gitkeep`) and all 9 Active Desk skills
   (excluding `setup-desk`, `update-desk`, `CHANGELOG.md`, `provision_desk.py`, `LICENSE`, `.github/`, root `samples/`, and
   `00_3분만에_시작하는_법.html`). Copies `samples/*` into `inbox/체험샘플/` when `--with-samples` is passed.
3. Appends `.claude/skills` and `.claude/skills/` to `<slug>-desk/.gitignore` while keeping
   `.claude/settings.json` tracked, and initializes `inbox/`, `workspace/{contracts,crm,operations}/`,
   `archive/{runs,logs}/`, and `exports/{briefs,dashboards,memos}/` `.gitkeep` structure.
4. Stamps personalized `AGENTS.md`, `README.md`, and `00_빠른시작_가이드.html` (`0` remaining
   `<PLACEHOLDER>` tokens), seeds strict `OKF v0.3` `kb/` including
   `kb/references/company-profile.md`, and writes `.agents/template-origin.json` metadata.
5. Supports BOTH Git Mode (`git init -b main` + initial commit + `sync_desk.py --init`) and
   Gitless Mode (`--gitless` or `git` absent -> `.desk/mode.json` + OS links + verification).
6. Prints a Korean Session Switch Handoff Box (CLI + GUI).
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
from pathlib import Path

TEMPLATE_ID = "executive-desk-template"
TEMPLATE_VERSION = "1.2.0"

DESK_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*-desk$")
TRACK_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PLACEHOLDER_RE = re.compile(r"<[A-Z][A-Z0-9_]+>")
COPY_SUFFIX_RE = re.compile(r"\s*\(\d+\)$")
IGNORED_COPY_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__"}

FORBIDDEN_SLUGS = {
    "executive-desk-template",
    "executive-desk-template-desk",
    "workshop-desk-template",
    "workshop-desk-template-desk",
}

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

BINARY_EXTENSIONS = {
    ".m4a", ".mp3", ".wav", ".mp4", ".mov", ".webm",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp",
    ".pdf", ".xlsx", ".xls", ".docx", ".pptx", ".hwp", ".hwpx",
    ".zip", ".tar", ".gz", ".7z", ".rar", ".woff", ".woff2",
}

COPY_FILE_ALLOWLIST = (
    ".gitattributes",
    ".gitignore",
    ".okf-garden.yaml",
    ".env.example",
    ".claude/settings.json",
    ".agents/mcp_config.json.example",
    ".codex/config.toml.example",
    "inbox/.gitkeep",
    "workspace/.gitkeep",
    "exports/.gitkeep",
    "archive/runs/.gitkeep",
    "archive/logs/.gitkeep",
    "kb/index.md",
    "kb/decisions/index.md",
    "kb/references/index.md",
    "scripts/sync_desk.py",
    "scripts/check_desk.py",
    "scripts/hooks/pre-commit",
    "scripts/hooks/pre-push",
    "scripts/hooks/post-checkout",
    "scripts/hooks/post-merge",
)

CORE_OKF_SKILLS = (
    "okf-consume",
    "okf-generate",
    "okf-garden",
)

CORE_HARNESS_SKILLS = (
    "build-harness",
)

EXECUTIVE_DOMAIN_SKILLS = (
    "voice-to-decision",
    "contract-labor-guard",
    "inbox-organizer",
    "hire-role",
    "cross-audit",
)

ALL_ACTIVE_DESK_SKILLS = CORE_OKF_SKILLS + CORE_HARNESS_SKILLS + EXECUTIVE_DOMAIN_SKILLS

SPAWNED_GITKEEP_DIRS = (
    "inbox",
    "workspace",
    "workspace/contracts",
    "workspace/crm",
    "workspace/operations",
    "exports",
    "exports/briefs",
    "exports/dashboards",
    "exports/memos",
)

DEFAULT_REDLINES = (
    "선금 30% 이상, 검수 완료 후 30일 이내 현금 지급, "
    "기존 원천 지식재산권 당사 유보, 지체상금 일 0.25% 이하"
)
DEFAULT_TRACK_SLUG = "executive-management"
DEFAULT_TRACK_TITLE = "경영 현안 및 계약·파이프라인 총괄"
DEFAULT_TRACK_SUMMARY = "주요 계약 리스크 사전 점검, 영업 파이프라인 원장 검산 및 핵심 의사결정 기록 트랙."


def normalize_single_line(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def escape_markdown_table_cell(text: str) -> str:
    return normalize_single_line(text).replace("|", "\\|")


def escape_markdown_link_label(text: str) -> str:
    return normalize_single_line(text).replace("[", "(").replace("]", ")")


def yaml_quote(text: str) -> str:
    return json.dumps(normalize_single_line(text), ensure_ascii=False)


def normalize_wrapper_name(name: str) -> str:
    return COPY_SUFFIX_RE.sub("", name.strip().lower())


def normalize_desk_slug(raw_slug: str) -> str:
    cleaned = raw_slug.strip().lower()
    if not cleaned:
        raise ValueError("--slug 값이 비어 있습니다.")
    normalized = cleaned if cleaned.endswith("-desk") else f"{cleaned}-desk"
    if cleaned in FORBIDDEN_SLUGS or normalized in FORBIDDEN_SLUGS:
        raise ValueError(f"{raw_slug!r} 이름은 새 비서실 슬러그로 사용할 수 없습니다.")
    if not DESK_SLUG_RE.match(normalized):
        raise ValueError(
            f"잘못된 --slug 형식입니다: {raw_slug!r} "
            "(영문 소문자, 숫자, 하이픈만 허용하며 '-desk'로 끝나야 합니다. 예: ceo-desk)"
        )
    return normalized


def normalize_track_slug(raw_track_slug: str) -> str:
    cleaned = raw_track_slug.strip().lower()
    if not TRACK_SLUG_RE.match(cleaned):
        raise ValueError(
            f"잘못된 --track-slug 형식입니다: {raw_track_slug!r} "
            "(영문 소문자, 숫자, 하이픈만 허용. 예: q1-contracts)"
        )
    return cleaned


def normalize_iso_date(raw_date: str | None) -> str:
    if raw_date is None:
        return datetime.date.today().isoformat()
    cleaned = raw_date.strip()
    try:
        parsed = datetime.date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"잘못된 --date 형식입니다: {raw_date!r} (YYYY-MM-DD 형식 필요)") from exc
    return parsed.isoformat()


def run_cmd(cmd: list[str], cwd: Path) -> tuple[int, str, str]:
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
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", f"Command not found: {cmd[0]}"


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


def resolve_git_binary(cwd: Path) -> str | None:
    if sys.platform == "darwin":
        for cand in ("/opt/homebrew/bin/git", "/usr/local/bin/git"):
            if Path(cand).is_file():
                rc, _, _ = run_cmd([cand, "--version"], cwd)
                if rc == 0:
                    return cand
    git_bin = shutil.which("git")
    if not git_bin:
        return None
    if sys.platform == "darwin" and git_bin == "/usr/bin/git":
        rc_clt, _, _ = run_cmd(["xcode-select", "-p"], cwd)
        if rc_clt != 0:
            return None
    rc, _, _ = run_cmd([git_bin, "--version"], cwd)
    return git_bin if rc == 0 else None


def is_temp_or_zip_path(path_obj: Path) -> bool:
    s = str(path_obj).replace("\\", "/").lower()
    segments = [seg for seg in s.split("/") if seg]
    if (
        "appdata/local/temp" in s
        or "windows/temp" in s
        or "/var/folders/" in s
        or "temp1_" in s
        or "temp2_" in s
    ):
        return True
    if ".zip/" in (s + "/"):
        return True
    return any(seg.endswith(".zip") or re.match(r"^temp\d+_", seg) for seg in segments)


def _unlink_reparse_point(path: Path) -> None:
    if not (path.exists() or path.is_symlink()):
        return
    is_junc = hasattr(os.path, "isjunction") and os.path.isjunction(path)
    if path.is_symlink():
        try:
            path.unlink()
        except OSError:
            try:
                os.rmdir(path)
            except OSError:
                pass
    elif is_junc:
        try:
            os.rmdir(path)
        except OSError:
            pass


def _handle_remove_readonly(func, path_str: str, _exc_info) -> None:
    try:
        os.chmod(path_str, stat.S_IWRITE | stat.S_IREAD)
        func(path_str)
    except OSError:
        pass


def safe_remove_tree(root: Path) -> None:
    if not (root.exists() or root.is_symlink()):
        return
    # Unlink OS-native links first so rmtree never traverses a Windows junction
    _unlink_reparse_point(root / ".claude" / "skills")
    _unlink_reparse_point(root / "CLAUDE.md")
    try:
        shutil.rmtree(root, onerror=_handle_remove_readonly)
    except OSError:
        pass


def should_chmod_executable(rel_posix: str) -> bool:
    if rel_posix.startswith("scripts/hooks/"):
        return True
    if rel_posix.startswith("scripts/") and rel_posix.endswith(".py"):
        return True
    if rel_posix.startswith(".agents/skills/") and "/scripts/" in rel_posix and rel_posix.endswith(".py"):
        return True
    return False


def copy_clean_file(src: Path, dst: Path, rel_posix: str) -> None:
    if src.is_symlink() or not src.is_file():
        raise FileNotFoundError(f"템플릿 필수 파일이 누락되었거나 심볼릭 링크입니다: {rel_posix}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    raw = src.read_bytes()

    if src.suffix.lower() in BINARY_EXTENSIONS:
        dst.write_bytes(raw)
    else:
        try:
            text = raw.decode("utf-8").replace("\r\n", "\n")
            dst.write_text(text, encoding="utf-8", newline="\n")
        except UnicodeDecodeError:
            dst.write_bytes(raw)

    if os.name != "nt":
        if should_chmod_executable(rel_posix):
            os.chmod(dst, 0o755)
        else:
            os.chmod(dst, stat.S_IMODE(src.stat().st_mode))


def copy_clean_dir(template_root: Path, target_root: Path, rel_dir: str) -> None:
    src_dir = template_root / rel_dir
    if src_dir.is_symlink() or not src_dir.is_dir():
        raise FileNotFoundError(f"템플릿 필수 디렉토리가 누락되었습니다: {rel_dir}")

    for dirpath, dirnames, filenames in os.walk(src_dir, followlinks=False):
        current = Path(dirpath)
        kept: list[str] = []
        for d in sorted(dirnames):
            dp = current / d
            if d in IGNORED_COPY_NAMES or dp.is_symlink():
                continue
            kept.append(d)
        dirnames[:] = kept

        for f in sorted(filenames):
            fp = current / f
            if f in IGNORED_COPY_NAMES or f.endswith((".pyc", ".pyo")) or fp.is_symlink():
                continue
            rel_posix = fp.relative_to(template_root).as_posix()
            copy_clean_file(fp, target_root / rel_posix, rel_posix)


def copy_samples_to_inbox(template_root: Path, target: Path, strict: bool) -> list[str]:
    samples_dir = template_root / "samples"
    if not samples_dir.is_dir():
        if strict:
            raise FileNotFoundError("템플릿 samples/ 디렉토리를 찾을 수 없습니다.")
        print("[WARN] samples/ 디렉토리가 아직 없어 체험 샘플 복사를 건너뛰었습니다.")
        return []

    dst_dir = target / "inbox" / "체험샘플"
    dst_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for item in sorted(samples_dir.iterdir()):
        if item.name in IGNORED_COPY_NAMES or item.is_symlink() or not item.is_file():
            continue
        dst_file = dst_dir / item.name
        raw = item.read_bytes()
        if item.suffix.lower() in BINARY_EXTENSIONS:
            dst_file.write_bytes(raw)
        elif raw.startswith(b"\xef\xbb\xbf"):
            # Preserve UTF-8 BOM for Korean Windows Excel CSV compatibility
            body = raw[3:].decode("utf-8").replace("\r\n", "\n")
            dst_file.write_bytes(b"\xef\xbb\xbf" + body.encode("utf-8"))
        else:
            try:
                text = raw.decode("utf-8").replace("\r\n", "\n")
                dst_file.write_text(text, encoding="utf-8", newline="\n")
            except UnicodeDecodeError:
                dst_file.write_bytes(raw)
        copied.append(item.name)
    return copied


def update_target_gitignore(target: Path) -> None:
    gitignore_path = target / ".gitignore"
    existing = gitignore_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = {line.strip() for line in existing.splitlines()}
    additions: list[str] = []
    if ".claude/skills" not in lines:
        additions.append(".claude/skills")
    if ".claude/skills/" not in lines:
        additions.append(".claude/skills/")
    if additions:
        sep = "" if existing.endswith("\n") else "\n"
        block = (
            f"{sep}\n"
            "# OS-native live link to .agents/skills (managed by scripts/sync_desk.py)\n"
            + "\n".join(additions)
            + "\n"
        )
        gitignore_path.write_text(existing + block, encoding="utf-8", newline="\n")


def ensure_spawned_gitkeep_dirs(target: Path) -> None:
    for rel_dir in SPAWNED_GITKEEP_DIRS:
        dir_path = target / rel_dir
        dir_path.mkdir(parents=True, exist_ok=True)
        gitkeep = dir_path / ".gitkeep"
        if not gitkeep.exists():
            gitkeep.write_bytes(b"")


def render_with_replacements(raw_text: str, dst_name: str, replacements: dict[str, str]) -> str:
    text = raw_text.replace("\r\n", "\n")
    template_tokens = sorted(set(PLACEHOLDER_RE.findall(text)))
    unmapped = [tok for tok in template_tokens if tok not in replacements]
    if unmapped:
        raise ValueError(f"{dst_name}에 미치환 플레이스홀더가 남아 있습니다: {unmapped}")
    return PLACEHOLDER_RE.sub(lambda m: replacements.get(m.group(0), m.group(0)), text)


def stamp_seed_or_fallback(
    seed_path: Path,
    dst_path: Path,
    replacements: dict[str, str],
    fallback_template: str | None,
    strict_seeds: bool,
) -> None:
    if seed_path.is_file():
        raw = seed_path.read_text(encoding="utf-8")
    elif not strict_seeds and fallback_template is not None:
        raw = fallback_template
    else:
        raise FileNotFoundError(f"시드 템플릿 파일을 찾을 수 없습니다: {seed_path}")
    rendered = render_with_replacements(raw, dst_path.name, replacements)
    dst_path.write_text(rendered, encoding="utf-8", newline="\n")


FALLBACK_AGENTS_TEMPLATE = """# AGENTS.md — `<DESK_SLUG>` Executive Chief of Staff Charter

이 워크스페이스는 **<OWNER_NAME>**의 개인 경영 AI 비서실(`<DESK_SLUG>`)입니다.
데이터 외부 전송 `0%` (`R-E1`) 로컬 원칙, 결론 3줄 우선 + 4요소 의사결정 브리프, `kb/references/company-profile.md` 협상 레드라인 및 법무/노무 안전선을 준수합니다.

| 항목 | 설정 값 |
| :--- | :--- |
| **비서실 식별자** | `<DESK_SLUG>` |
| **대표 / 사용자** | <OWNER_NAME> |
| **회사 · 조직 개요** | <COMPANY_OVERVIEW> |
| **협상 레드라인** | <NEGOTIATION_REDLINES> |
| **고액 계약 에스컬레이션 기준** | <HIGH_VALUE_KRW_FORMATTED> |
| **1순위 경영 트랙** | <PRIMARY_TRACK_TITLE> (`<PRIMARY_TRACK_SLUG>`) |
"""

FALLBACK_README_TEMPLATE = """# `<DESK_SLUG>` — <OWNER_NAME>의 경영진 개인 AI 비서실

- **회사 · 조직 개요**: <COMPANY_OVERVIEW>
- **핵심 협상 레드라인**: <NEGOTIATION_REDLINES> (고액 기준: <HIGH_VALUE_KRW_FORMATTED>)
- **1순위 현안 트랙**: <PRIMARY_TRACK_TITLE> (`kb/tracks/<PRIMARY_TRACK_SLUG>/overview.md`)
- **초기 생성일**: `<ISO_DATE>`
"""

FALLBACK_QUICKSTART_HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <title><DESK_SLUG> — 빠른 시작 가이드</title>
</head>
<body>
  <h1><OWNER_NAME_HTML>님의 경영진 AI 비서실 (<DESK_SLUG>)</h1>
  <p>회사 개요: <COMPANY_OVERVIEW_HTML></p>
  <p>협상 레드라인: <NEGOTIATION_REDLINES_HTML> (고액 기준: <HIGH_VALUE_KRW_FORMATTED>)</p>
  <p>1순위 트랙: <PRIMARY_TRACK_TITLE_HTML> — <PRIMARY_TRACK_SUMMARY_HTML></p>
</body>
</html>
"""


def seed_okf_kb(
    target: Path,
    seeds_dir: Path,
    strict_seeds: bool,
    desk_slug: str,
    owner: str,
    company: str,
    redlines: str,
    high_value_krw: int,
    track_slug: str,
    track_title: str,
    track_summary: str,
    iso_date: str,
    installed_skills: list[str],
) -> None:
    kb_root = target / "kb"
    tracking_dir = kb_root / "tracking"
    track_dir = kb_root / "tracks" / track_slug
    references_dir = kb_root / "references"
    decisions_dir = kb_root / "decisions"
    tracking_dir.mkdir(parents=True, exist_ok=True)
    track_dir.mkdir(parents=True, exist_ok=True)
    references_dir.mkdir(parents=True, exist_ok=True)
    decisions_dir.mkdir(parents=True, exist_ok=True)

    clean_owner = normalize_single_line(owner)
    clean_company = normalize_single_line(company)
    clean_redlines = normalize_single_line(redlines)
    clean_title = normalize_single_line(track_title)
    clean_summary = normalize_single_line(track_summary)
    clean_summary_sentence = clean_summary if clean_summary.endswith((".", "!", "?")) else f"{clean_summary}."

    skill_descriptions = {
        "okf-consume": "OKF v0.3 경영 기억장부(`kb/`) 읽기 · 신뢰 등급/최신성 조회(`scan.py`)",
        "okf-generate": "OKF v0.3 문서 생성 · 개정 · 색인/로그 동기화 · 엄격 검증(`validate.py`)",
        "okf-garden": "OKF v0.3 지식함 건강 감사(`audit_okf.py`) · 역링크 추적 · `archive/` 정리(`move_okf.py`)",
        "build-harness": "형제 실행 워크스페이스(`../<slug>`) Tri-Agent 하네스 구축 · 검증(`verify_harness.py`)",
        "voice-to-decision": "통화·회의 녹음(`.m4a tsrp` / `.txt`) → 의사결정 ADR · 실행 지시문",
        "contract-labor-guard": "계약 10대 독소조항 · 노무 3.3% 점검 · 고위험 `STOP_ESCALATE` 전문가 브리프",
        "inbox-organizer": "`inbox/` 분류 · UTF-8 BOM CSV Primary-Key Upsert · 단일 로컬 HTML 대시보드",
        "hire-role": "기존 폴더 읽기 전용 스캔 · 4요소 업무매뉴얼 기반 `role-*` 표준 스킬 채용",
        "cross-audit": "결정론 보안/수식/면책배너 감사 + 빌트인 읽기 전용 서브에이전트 교차 검증",
    }

    roster_rows = [
        f"| `{sk}` | 기본 내장 | {skill_descriptions.get(sk, '표준 Agent Skill')} | `.agents/skills/{sk}/SKILL.md` |"
        for sk in installed_skills
    ]

    # 1. kb/references/company-profile.md (Stamped from seeds/company-profile-template.md)
    profile_title = f"{clean_owner} 회사 프로필 · 협상 레드라인 · 활성 참모 로스터"
    profile_title_link = escape_markdown_link_label(profile_title)
    clean_title_link = escape_markdown_link_label(clean_title)
    profile_desc = f"{clean_owner}의 {desk_slug} 비서실이 참조하는 회사 개요, 계약·노무 협상 레드라인 수치 및 활성 AI 직무 스킬 단일 정본."
    profile_seed = seeds_dir / "company-profile-template.md"
    profile_replacements = {
        "<DESK_SLUG>": desk_slug,
        "<OWNER>": escape_markdown_table_cell(clean_owner),
        "<OWNER_NAME>": escape_markdown_table_cell(clean_owner),
        "<OWNER_NAME_YAML>": yaml_quote(clean_owner),
        "<COMPANY>": escape_markdown_table_cell(clean_company),
        "<COMPANY_OVERVIEW>": escape_markdown_table_cell(clean_company),
        "<COMPANY_OVERVIEW_YAML>": yaml_quote(clean_company),
        "<NEGOTIATION_REDLINES>": escape_markdown_table_cell(clean_redlines),
        "<HIGH_VALUE_KRW>": str(high_value_krw),
        "<HIGH_VALUE_KRW_FORMATTED>": f"{high_value_krw:,}원",
        "<PROFILE_TITLE>": profile_title,
        "<PROFILE_TITLE_YAML>": yaml_quote(profile_title),
        "<PROFILE_DESC_YAML>": yaml_quote(profile_desc),
        "<ISO_DATE>": iso_date,
        "<ACTIVE_SKILL_ROSTER_ROWS>": "\n".join(roster_rows),
    }
    if not profile_seed.is_file() and strict_seeds:
        raise FileNotFoundError(f"시드 템플릿 파일을 찾을 수 없습니다: {profile_seed}")
    if profile_seed.is_file():
        stamp_seed_or_fallback(
            profile_seed,
            references_dir / "company-profile.md",
            profile_replacements,
            None,
            strict_seeds=True,
        )
    else:
        raise FileNotFoundError(f"시드 템플릿 파일을 찾을 수 없습니다: {profile_seed}")

    # 2. kb/references/index.md (NO frontmatter)
    references_index_doc = "\n".join(
        [
            "# References Index",
            "",
            "회사 프로필·협상 레드라인·활성 참모 로스터(`company-profile.md`) 및 출처가 검증된 경영 기준·참고 자료(`type: Reference`)를 색인합니다.",
            "",
            "## Core References",
            "",
            f"- [{profile_title_link}](./company-profile.md) - {profile_desc}",
            "",
        ]
    )
    (references_dir / "index.md").write_text(references_index_doc, encoding="utf-8", newline="\n")

    # 3. kb/tracking/<date>-work-tracking.md (type: Tracking)
    tracking_filename = f"{iso_date}-work-tracking.md"
    tracking_title = f"{iso_date} Work Tracking — {desk_slug} 초기 셋업"
    tracking_desc = f"{clean_owner}의 {desk_slug} 경영진 AI 비서실 초기 셋업 및 1순위 경영 트랙 착수 스냅샷."
    tracking_doc = "\n".join(
        [
            "---",
            f"type: {yaml_quote('Tracking')}",
            f"title: {yaml_quote(tracking_title)}",
            f"description: {yaml_quote(tracking_desc)}",
            f"tags: [{yaml_quote('tracking')}, {yaml_quote('onboarding')}, {yaml_quote(track_slug)}]",
            "generated:",
            '  by: "process:provision-desk"',
            f"  at: {yaml_quote(f'{iso_date}T00:00:00Z')}",
            "---",
            "",
            f"# {iso_date} Work Tracking",
            "",
            "## Executive Desk Baseline",
            "",
            f"- **회사 프로필 · 협상 레드라인 정본**: [{profile_title_link}](../references/company-profile.md)",
            f"- **1순위 경영 트랙**: [{clean_title_link}](../tracks/{track_slug}/overview.md) - {clean_summary_sentence}",
            "",
            "## Pending Executive Decisions & Next Actions",
            "",
            "- `inbox/`(또는 `inbox/체험샘플/`)에 검토할 계약서·통화 녹음·영업 원장을 배치하고 첫 번째 경영 브리프를 생성합니다.",
            "- 계약·노무·세무 사전 점검 결과는 항상 `⚠️ [AI 사전 점검 고지]` 배너와 레드라인 기준을 대조해 확인합니다.",
            "- 주요 의사결정은 `kb/decisions/`에 ADR 형식으로 누적하고 `validate.py kb --strict` 정합성을 유지합니다.",
            "",
        ]
    )
    (tracking_dir / tracking_filename).write_text(tracking_doc, encoding="utf-8", newline="\n")

    # 4. kb/tracks/<track-slug>/overview.md (type: Track)
    overview_doc = "\n".join(
        [
            "---",
            f"type: {yaml_quote('Track')}",
            f"title: {yaml_quote(clean_title)}",
            f"description: {yaml_quote(clean_summary_sentence)}",
            f"tags: [{yaml_quote('track')}, {yaml_quote(track_slug)}]",
            "generated:",
            '  by: "process:provision-desk"',
            f"  at: {yaml_quote(f'{iso_date}T00:00:00Z')}",
            "---",
            "",
            f"# {clean_title}",
            "",
            "## Overview",
            "",
            clean_summary_sentence,
            "",
            f"- **회사 · 조직 개요**: {clean_company}",
            f"- **기준 레드라인**: [{profile_title_link}](../../references/company-profile.md)",
            f"- **초기 스냅샷**: [{iso_date} Work Tracking](../../tracking/{tracking_filename})",
            "",
            "## Verification & Safety Criteria",
            "",
            "- **수치 · 원장 검산**: `[원본 행 수 == 집계 행 수]`, `[확정 계약액 ≠ 미서명 파이프라인 분리]`, `[공급가 × 10% == 부가세]` 통과.",
            "- **법무 · 노무 · 개보법 안전선**: 불필요 개인정보 사전 열 삭제(`Drop`), 면책 배너 필수, 고위험 Red-Line 감지 시 즉시 `STOP_ESCALATE` 후 `exports/briefs/` 전문가 브리프 작성.",
            "- **지식함 정합성**: 문서 갱신 후 `validate.py kb --strict` (`0 error(s), 0 warning(s)`) 확인.",
            "",
        ]
    )
    (track_dir / "overview.md").write_text(overview_doc, encoding="utf-8", newline="\n")

    # 5. kb/tracks/<track-slug>/index.md (NO frontmatter)
    track_index_doc = "\n".join(
        [
            f"# {clean_title} Index",
            "",
            f"`{track_slug}` 경영 트랙의 상시 정본과 관련 문서를 색인합니다.",
            "",
            "## Documents",
            "",
            f"- [{clean_title_link} Overview](./overview.md) - {clean_summary_sentence}",
            "",
        ]
    )
    (track_dir / "index.md").write_text(track_index_doc, encoding="utf-8", newline="\n")

    # 6. kb/tracking/index.md (NO frontmatter)
    tracking_index_doc = "\n".join(
        [
            "# Work Tracking Index",
            "",
            "일자별 경영 현안, 대표 직접 확인·결정 대기 항목 및 주요 후속 조치를 불변 스냅샷(`YYYY-MM-DD-work-tracking.md`, `type: Tracking`)으로 최신순 색인합니다.",
            "",
            "## Snapshots",
            "",
            f"- [{iso_date} Work Tracking](./{tracking_filename}) - {tracking_desc}",
            "",
        ]
    )
    (tracking_dir / "index.md").write_text(tracking_index_doc, encoding="utf-8", newline="\n")

    # 7. kb/tracks/index.md (NO frontmatter)
    tracks_index_doc = "\n".join(
        [
            "# Tracks Index",
            "",
            "핵심 경영 현안 · 주요 고객사 · 전략 과제별 하위 폴더(`<slug>/index.md`)와 상시 정본(`overview.md`, `type: Track`)을 색인합니다.",
            "",
            "## Active Tracks",
            "",
            f"- [{clean_title_link}](./{track_slug}/index.md) - {clean_summary_sentence}",
            "",
        ]
    )
    (kb_root / "tracks" / "index.md").write_text(tracks_index_doc, encoding="utf-8", newline="\n")

    # 8. kb/decisions/index.md (NO frontmatter)
    decisions_index_doc = "\n".join(
        [
            "# Decisions Index",
            "",
            "경영 의사결정 기록(ADR) — 배경·선택지·트레이드오프·확정 결론과 근거(`type: Decision`)를 색인합니다.",
            "",
        ]
    )
    (decisions_dir / "index.md").write_text(decisions_index_doc, encoding="utf-8", newline="\n")

    # 9. kb/index.md (Root index with okf_version: "0.3" & SPEC §8.1 title/description)
    root_index_title = f"{desk_slug} Executive Knowledge Base"
    root_index_desc = f"{clean_owner}의 개인 경영 AI 비서실({desk_slug}) OKF v0.3 경영 기억장부 (회사 프로필 · 협상 레드라인 · 의사결정 · 트랙)."
    root_index_doc = "\n".join(
        [
            "---",
            'okf_version: "0.3"',
            f"title: {yaml_quote(root_index_title)}",
            f"description: {yaml_quote(root_index_desc)}",
            "---",
            "",
            f"# {desk_slug} Executive Knowledge Base Index",
            "",
            f"{clean_owner}의 개인 경영 AI 비서실(`{desk_slug}`) `OKF v0.3` 경영 기억장부 루트 목차입니다.",
            "",
            "## Knowledge Directories",
            "",
            "- [Work Tracking Index](./tracking/index.md) - 일자별 경영 현안 · 대표 직접 확인 대기 항목 · 후속 조치 스냅샷 색인 (`type: Tracking`).",
            "- [Tracks Index](./tracks/index.md) - 핵심 경영 과제 · 주요 거래처 · 프로젝트 트랙별 상시 정본 색인 (`type: Track`).",
            "- [Decisions Index](./decisions/index.md) - 확정된 경영 의사결정(ADR)과 배경·트레이드오프·근거 색인 (`type: Decision`).",
            "- [References Index](./references/index.md) - 회사 프로필 · 협상 레드라인 · 활성 AI 참모 로스터 및 검증된 참고 기준 색인 (`type: Reference`).",
            "",
        ]
    )
    (kb_root / "index.md").write_text(root_index_doc, encoding="utf-8", newline="\n")

    # 10. kb/log.md (NO frontmatter)
    log_doc = "\n".join(
        [
            "# Modification Log",
            "",
            f"## {iso_date}",
            "",
            f"- **Creation**: Created [{profile_title_link}](references/company-profile.md) capturing company overview, negotiation redlines, and active skill roster.",
            f"- **Creation**: Created [{clean_title_link}](tracks/{track_slug}/overview.md) and [{clean_title_link} Index](tracks/{track_slug}/index.md) for the initial executive track.",
            f"- **Creation**: Created [{iso_date} Work Tracking](tracking/{tracking_filename}) capturing the initial `{desk_slug}` setup.",
            "- **Creation**: Initialized `OKF v0.3` executive knowledge bundle ([Work Tracking Index](tracking/index.md), [Tracks Index](tracks/index.md), [Decisions Index](decisions/index.md), [References Index](references/index.md)).",
            "",
        ]
    )
    (kb_root / "log.md").write_text(log_doc, encoding="utf-8", newline="\n")


def init_git_repo_and_commit(target: Path, desk_slug: str, owner: str, git_bin: str) -> None:
    rc, _, err = run_cmd([git_bin, "init", "-b", "main"], target)
    if rc != 0:
        rc2, _, err2 = run_cmd([git_bin, "init"], target)
        if rc2 != 0:
            raise RuntimeError(f"git init 실패: {err.strip() or err2.strip()}")
        run_cmd([git_bin, "symbolic-ref", "HEAD", "refs/heads/main"], target)

    run_cmd([git_bin, "config", "core.autocrlf", "false"], target)

    rc_name, out_name, _ = run_cmd([git_bin, "config", "user.name"], target)
    if rc_name != 0 or not out_name.strip():
        run_cmd([git_bin, "config", "user.name", normalize_single_line(owner)], target)

    rc_email, out_email, _ = run_cmd([git_bin, "config", "user.email"], target)
    if rc_email != 0 or not out_email.strip():
        run_cmd([git_bin, "config", "user.email", f"{desk_slug}@local.desk"], target)

    rc_add, _, err_add = run_cmd([git_bin, "add", "-A"], target)
    if rc_add != 0:
        raise RuntimeError(f"git add -A 실패: {err_add.strip()}")

    commit_msg = f"chore(desk): initialize {desk_slug} executive workspace"
    rc_commit, out_commit, err_commit = run_cmd(
        [git_bin, "-c", "commit.gpgsign=false", "commit", "-m", commit_msg],
        target,
    )
    if rc_commit != 0:
        raise RuntimeError(f"git commit 실패: {(err_commit or out_commit).strip()}")


def resolve_template_commit(template_root: Path) -> str:
    if not (template_root / ".git").exists():
        return "zip-release"
    git_bin = resolve_git_binary(template_root)
    if not git_bin:
        return "zip-release"
    rc, out, _ = run_cmd([git_bin, "rev-parse", "--short", "HEAD"], template_root)
    commit = out.strip()
    return commit if rc == 0 and commit else "zip-release"


def write_template_origin(
    staging_dir: Path,
    template_root: Path,
    iso_date: str,
    explicit_date: bool,
) -> None:
    if explicit_date:
        ts = f"{iso_date}T00:00:00Z"
    else:
        ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "schema_version": 1,
        "template_id": TEMPLATE_ID,
        "template_version": TEMPLATE_VERSION,
        "template_commit": resolve_template_commit(template_root),
        "created_at": ts,
        "updated_at": ts,
    }
    agents_dir = staging_dir / ".agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    (agents_dir / "template-origin.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def init_gitless_mode(target: Path, iso_date: str, explicit_flag: bool) -> None:
    desk_state = target / ".desk"
    desk_state.mkdir(parents=True, exist_ok=True)
    payload = {
        "gitless": True,
        "reason": "explicit_flag" if explicit_flag else "git_not_installed",
        "initialized_date": iso_date,
    }
    (desk_state / "mode.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def print_handoff_box(
    target: Path,
    template_root: Path,
    desk_slug: str,
    iso_date: str,
    track_slug: str,
    gitless: bool,
    copied_samples: list[str],
) -> None:
    try:
        rel_display = os.path.relpath(target, template_root)
    except ValueError:
        rel_display = str(target)

    mode_text = "Gitless 로컬 모드 (.desk/mode.json 활성)" if gitless else "Git 세이브포인트 활성 (main + 4종 POSIX 훅)"

    print("")
    print("=" * 76)
    print(f"  [완료] 경영진 개인 AI 비서실 `{desk_slug}` 생성 및 검증 완료!")
    print("=" * 76)
    print(f"  - 새 비서실 경로  : {target}")
    print(f"  - 상대 이동 경로  : {rel_display}")
    print(f"  - 동작 모드       : {mode_text}")
    print(f"  - 템플릿 원본 보존: {template_root.name} 폴더는 0바이트 수정 없이 깨끗하게 유지됩니다.")
    print("  - 생성된 핵심 자산: 00_빠른시작_가이드.html, AGENTS.md, README.md,")
    print("                      CLAUDE.md(OS 링크), .claude/skills(OS 링크), .env(로컬 전용),")
    print("                      kb/references/company-profile.md,")
    print(f"                      kb/tracking/{iso_date}-work-tracking.md,")
    print(f"                      kb/tracks/{track_slug}/overview.md")
    if copied_samples:
        print(f"  - 체험 샘플 투입  : inbox/체험샘플/ ({len(copied_samples)}개 파일)")
    if gitless:
        hint = "winget install --id Git.Git -e --source winget" if os.name == "nt" else "xcode-select --install"
        print(f"  - [선택 안내] 추후 Git 세이브포인트가 필요하면 Git 설치({hint}) 후 `git init -b main`을 실행하세요.")
    print("-" * 76)
    print("  [다음 단계 — 세션 전환 안내 (Session Switch)]")
    print("  현재 `executive-desk-template` 세션을 닫고, 아래 명령 또는 GUI 메뉴로")
    print("  새 비서실 폴더를 열어 업무를 시작하세요:")
    print("")
    if os.name == "nt":
        print(f'    - Claude Code : cd "{target}"; claude')
        print(f'    - Antigravity : agy "{target}"')
        print(f'    - Codex       : cd "{target}"; codex')
        print(f'    - VS Code     : code "{target}"')
    else:
        print(f'    - Claude Code : cd "{target}" && claude')
        print(f'    - Antigravity : agy "{target}"')
        print(f'    - Codex       : cd "{target}" && codex')
        print(f'    - VS Code     : code "{target}"')
    print("    - GUI 전환    : VS Code / Antigravity 앱 상단 메뉴 File → Open Folder... (파일 → 폴더 열기)에서 새 폴더 선택")
    print("=" * 76)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description=(
            "Immutable Factory Spawner for Executive Agentic Workspace "
            "(executive-desk-template v1.2.0 — spawns sibling ../<slug>-desk atomically)."
        )
    )
    parser.add_argument("--slug", required=True, help="Target desk folder slug (auto-appends -desk if omitted).")
    parser.add_argument("--owner", required=True, help="Executive name or title (e.g. '박대표').")
    parser.add_argument("--company", required=True, help="Concise 1-line company/organization overview.")
    parser.add_argument("--redlines", default=DEFAULT_REDLINES, help="Contract/negotiation redlines summary.")
    parser.add_argument(
        "--high-value-krw",
        type=int,
        default=50_000_000,
        help="High-value contract specialist escalation threshold in KRW (default: 50000000).",
    )
    parser.add_argument("--track-slug", default=DEFAULT_TRACK_SLUG, help="Primary track lowercase slug.")
    parser.add_argument("--track-title", default=DEFAULT_TRACK_TITLE, help="Human-readable title of the first track.")
    parser.add_argument("--track-summary", default=DEFAULT_TRACK_SUMMARY, help="Concise 1-line summary of the first track.")
    parser.add_argument(
        "--parent-dir",
        type=Path,
        default=None,
        help="Explicit parent directory where <slug>-desk will be created.",
    )
    parser.add_argument(
        "--no-auto-escape-wrapper",
        action="store_true",
        help="Disable automatic escape from Windows double-nested ZIP wrapper folder.",
    )
    parser.add_argument(
        "--with-samples",
        action="store_true",
        help="Copy synthetic Korean executive samples into <slug>-desk/inbox/체험샘플/.",
    )
    parser.add_argument(
        "--link-strategy",
        choices=["auto", "symlink", "windows-fallback"],
        default="auto",
        help="OS linking strategy passed to scripts/sync_desk.py --init (default: auto).",
    )
    parser.add_argument(
        "--gitless",
        action="store_true",
        help="Force Gitless local mode (.desk/mode.json) even when git is installed.",
    )
    parser.add_argument("--date", default=None, help="ISO date YYYY-MM-DD (defaults to local today).")
    args = parser.parse_args()

    template_root = Path(__file__).resolve().parent.parent
    seeds_dir = template_root / ".agents" / "skills" / "setup-desk" / "seeds"
    strict_v1_bundle = (template_root / ".agents" / "skills" / "setup-desk" / "SKILL.md").is_file()

    try:
        desk_slug = normalize_desk_slug(args.slug)
        track_slug = normalize_track_slug(args.track_slug)
        iso_date = normalize_iso_date(args.date)
        owner = normalize_single_line(args.owner)
        company = normalize_single_line(args.company)
        redlines = normalize_single_line(args.redlines)
        track_title = normalize_single_line(args.track_title)
        track_summary = normalize_single_line(args.track_summary)
        if args.high_value_krw <= 0:
            raise ValueError("--high-value-krw 값은 0보다 큰 정수여야 합니다.")
        for field_name, val in (
            ("--owner", owner),
            ("--company", company),
            ("--redlines", redlines),
            ("--track-title", track_title),
            ("--track-summary", track_summary),
        ):
            if not val:
                raise ValueError(f"{field_name} 값이 비어 있습니다.")
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    # Step 1: Safe Parent Resolution (R-E3)
    template_resolved = template_root.resolve()
    if args.parent_dir is not None:
        parent_dir = args.parent_dir.expanduser().resolve()
    else:
        if (
            normalize_wrapper_name(template_resolved.parent.name) == normalize_wrapper_name(template_resolved.name)
            and template_resolved.parent.parent != template_resolved.parent
        ):
            if not args.no_auto_escape_wrapper:
                parent_dir = template_resolved.parent.parent.resolve()
                print(
                    f"[INFO] Windows 2겹 압축 해제 폴더({template_resolved.parent.name}/{template_resolved.name})가 감지되어\n"
                    f"       바깥 래퍼 폴더의 상위 경로({parent_dir})에 새 비서실을 안전하게 생성합니다."
                )
            else:
                parent_dir = template_resolved.parent.resolve()
                print(
                    f"[WARN] 2겹 압축 해제 래퍼 폴더 내부({parent_dir})에 생성됩니다 (--no-auto-escape-wrapper 활성)."
                )
        else:
            parent_dir = template_resolved.parent.resolve()

    safe_parent_hint = r"C:\workspace" if os.name == "nt" else "~/workspace"

    # Block OS Temp / .zip preview paths
    if is_temp_or_zip_path(parent_dir):
        print(
            f"[FAIL] OS 임시 폴더 또는 .zip 압축 미리보기 경로({parent_dir}) 안에는 비서실을 생성할 수 없습니다.\n"
            f"       임시 폴더가 정리되면 작업 파일이 영구 유실됩니다.\n"
            f"       아래처럼 안전한 영구 로컬 경로(--parent-dir)를 지정해 다시 실행하세요:\n"
            f'       uv run --script scripts/provision_desk.py --slug {desk_slug} --owner "{owner}" '
            f'--company "{company}" --parent-dir "{safe_parent_hint}"',
            file=sys.stderr,
        )
        return 1

    target = (parent_dir / desk_slug).resolve()

    if target == template_resolved or template_resolved in target.parents or target in template_resolved.parents:
        print(
            f"[FAIL] 생성 대상 경로({target})가 템플릿 팩토리({template_resolved})와 겹칩니다. "
            "상위 형제 폴더 또는 별도 --parent-dir 경로에 생성해야 합니다.",
            file=sys.stderr,
        )
        return 1

    target_preexisted_empty = False
    if target.exists() or target.is_symlink():
        if target.is_symlink() or not target.is_dir():
            print(f"[FAIL] 대상 경로에 이미 파일 또는 링크가 존재합니다: {target}", file=sys.stderr)
            return 1
        if any(target.iterdir()):
            print(f"[FAIL] 대상 폴더가 이미 존재하며 비어 있지 않습니다: {target}", file=sys.stderr)
            return 1
        target_preexisted_empty = True

    # Loud non-fatal warnings for Downloads and Cloud-Sync paths
    lowered_target = str(target).replace("\\", "/").lower()
    target_segments = [seg for seg in lowered_target.split("/") if seg]
    if any(seg in {"downloads", "다운로드"} for seg in target_segments):
        print(
            f"[WARN] 다운로드(Downloads) 폴더 내부에 비서실이 생성됩니다: {target}\n"
            f"       실수로 정리·삭제되는 사고를 막기 위해 --parent-dir {safe_parent_hint} 사용을 강력히 권장합니다."
        )

    matched_cloud = [m for m in CLOUD_SYNC_MARKERS if m in lowered_target]
    if matched_cloud:
        print(
            f"[WARN] 클라우드 동기화 폴더({', '.join(matched_cloud)}) 내부에 비서실이 생성됩니다: {target}\n"
            f"       Git 잠금 충돌 및 로컬 파일 자동 업로드 방지를 위해 --parent-dir {safe_parent_hint} 사용을 강력히 권장합니다."
        )

    git_bin = None if args.gitless else resolve_git_binary(template_root)
    use_git = git_bin is not None
    gitless = not use_git
    if gitless and not args.gitless:
        print("[INFO] git 실행 파일이 감지되지 않아 Gitless 로컬 모드(.desk/mode.json)로 자동 진행합니다.")

    parent_dir.mkdir(parents=True, exist_ok=True)
    staging_dir = (parent_dir / f".{desk_slug}.partial-{uuid.uuid4().hex[:8]}").resolve()
    promoted = False

    try:
        # Phase A: Build entire desk inside hidden sibling staging directory (atomic rollback on failure)
        staging_dir.mkdir(parents=True, exist_ok=False)
        for rel_file in COPY_FILE_ALLOWLIST:
            copy_clean_file(template_root / rel_file, staging_dir / rel_file, rel_file)

        # Copy Active Desk skills (all 9 asserted in v1.1.0: 3 OKF v0.3 + build-harness + 5 domain skills)
        installed_skills: list[str] = []
        for skill_name in CORE_OKF_SKILLS + CORE_HARNESS_SKILLS:
            copy_clean_dir(template_root, staging_dir, f".agents/skills/{skill_name}")
            installed_skills.append(skill_name)
        for skill_name in EXECUTIVE_DOMAIN_SKILLS:
            skill_rel = f".agents/skills/{skill_name}"
            if (template_root / skill_rel / "SKILL.md").is_file():
                copy_clean_dir(template_root, staging_dir, skill_rel)
                installed_skills.append(skill_name)
            elif strict_v1_bundle:
                raise FileNotFoundError(f"필수 경영 참모 스킬이 누락되었습니다: {skill_rel}")
            else:
                print(f"[WARN] 아직 생성되지 않은 스킬을 건너뛰었습니다: {skill_rel}")

        # Optional synthetic samples
        copied_samples: list[str] = []
        if args.with_samples:
            copied_samples = copy_samples_to_inbox(template_root, staging_dir, strict=strict_v1_bundle)

        # Update .gitignore & create .gitkeep directories
        update_target_gitignore(staging_dir)
        ensure_spawned_gitkeep_dirs(staging_dir)

        # Stamp personalized AGENTS.md, README.md, 00_빠른시작_가이드.html
        replacements = {
            "<DESK_SLUG>": desk_slug,
            "<OWNER>": escape_markdown_table_cell(owner),
            "<OWNER_HTML>": html.escape(owner),
            "<OWNER_NAME>": escape_markdown_table_cell(owner),
            "<OWNER_NAME_HTML>": html.escape(owner),
            "<COMPANY>": escape_markdown_table_cell(company),
            "<COMPANY_HTML>": html.escape(company),
            "<COMPANY_OVERVIEW>": escape_markdown_table_cell(company),
            "<COMPANY_OVERVIEW_HTML>": html.escape(company),
            "<NEGOTIATION_REDLINES>": escape_markdown_table_cell(redlines),
            "<NEGOTIATION_REDLINES_HTML>": html.escape(redlines),
            "<HIGH_VALUE_KRW>": str(args.high_value_krw),
            "<HIGH_VALUE_KRW_FORMATTED>": f"{args.high_value_krw:,}원",
            "<PRIMARY_TRACK_SLUG>": track_slug,
            "<PRIMARY_TRACK_TITLE>": escape_markdown_table_cell(track_title),
            "<PRIMARY_TRACK_TITLE_HTML>": html.escape(track_title),
            "<PRIMARY_TRACK_SUMMARY>": escape_markdown_table_cell(track_summary),
            "<PRIMARY_TRACK_SUMMARY_HTML>": html.escape(track_summary),
            "<ISO_DATE>": iso_date,
        }
        stamp_seed_or_fallback(
            seeds_dir / "AGENTS-template.md",
            staging_dir / "AGENTS.md",
            replacements,
            FALLBACK_AGENTS_TEMPLATE,
            strict_seeds=strict_v1_bundle,
        )
        stamp_seed_or_fallback(
            seeds_dir / "README-desk-template.md",
            staging_dir / "README.md",
            replacements,
            FALLBACK_README_TEMPLATE,
            strict_seeds=strict_v1_bundle,
        )
        stamp_seed_or_fallback(
            seeds_dir / "00_빠른시작_가이드.html",
            staging_dir / "00_빠른시작_가이드.html",
            replacements,
            FALLBACK_QUICKSTART_HTML,
            strict_seeds=strict_v1_bundle,
        )

        # Write CLAUDE.md ("@AGENTS.md\n")
        (staging_dir / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8", newline="\n")

        # Seed strict OKF v0.3 kb/
        seed_okf_kb(
            target=staging_dir,
            seeds_dir=seeds_dir,
            strict_seeds=strict_v1_bundle,
            desk_slug=desk_slug,
            owner=owner,
            company=company,
            redlines=redlines,
            high_value_krw=args.high_value_krw,
            track_slug=track_slug,
            track_title=track_title,
            track_summary=track_summary,
            iso_date=iso_date,
            installed_skills=installed_skills,
        )

        # Validate OKF v0.3 kb/ BEFORE promoting staging directory
        uv_bin = resolve_uv_binary()
        if not uv_bin:
            raise RuntimeError("uv 실행 파일을 찾을 수 없어 OKF v0.3 검증(validate.py)을 수행할 수 없습니다.")
        okf_rc, okf_out, okf_err = run_cmd(
            [
                uv_bin,
                "run",
                "--script",
                str(staging_dir / ".agents" / "skills" / "okf-generate" / "scripts" / "validate.py"),
                "kb",
                "--strict",
                "--json",
            ],
            staging_dir,
        )
        proxy_hint = (
            "\n[안내] 최초 1회 OKF v0.3 검증(PyYAML 캐싱)에는 인터넷 연결이 필요합니다.\n"
            "       사내 보안 프록시/SSL 인증서 환경이라면 `UV_NATIVE_TLS=1` 또는 "
            "`SSL_CERT_FILE=<사내-CA-경로>`를 설정한 뒤 다시 실행하세요."
        )
        try:
            okf_parsed = json.loads(okf_out)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"validate.py kb --strict --json 출력 파싱 실패 (exit {okf_rc}): "
                f"{(okf_err or okf_out).strip()}{proxy_hint}"
            ) from exc
        okf_errors = int(okf_parsed.get("errors", 0))
        okf_warnings = int(okf_parsed.get("warnings", 0))
        okf_info = int(okf_parsed.get("info", 0))
        print(
            f"[OKF v0.3] {okf_parsed.get('files_checked', 0)} files checked: "
            f"{okf_errors} errors, {okf_warnings} warnings, {okf_info} info"
        )
        if okf_rc != 0 or okf_errors != 0 or okf_warnings != 0:
            err_detail = (okf_err or okf_out).strip()
            extra_hint = (
                proxy_hint
                if okf_rc == 2
                or any(tok in err_detail.lower() for tok in ("tls", "ssl", "proxy", "certificate", "connect", "download", "pypi"))
                else ""
            )
            raise RuntimeError(
                f"validate.py kb --strict 검증 실패 (exit {okf_rc}, errors={okf_errors}, warnings={okf_warnings}): "
                f"{err_detail}{extra_hint}"
            )

        # Write .agents/template-origin.json metadata (both Git Mode and Gitless Mode)
        write_template_origin(
            staging_dir=staging_dir,
            template_root=template_root,
            iso_date=iso_date,
            explicit_date=(args.date is not None),
        )

        # Initialize Git Mode OR Gitless Mode inside staging directory
        if use_git and git_bin is not None:
            init_git_repo_and_commit(staging_dir, desk_slug, owner, git_bin)
        else:
            init_gitless_mode(staging_dir, iso_date, explicit_flag=args.gitless)

        # Atomic promote: replace staging_dir -> final target BEFORE creating OS-native NTFS junctions
        if target_preexisted_empty and target.is_dir() and not any(target.iterdir()):
            target.rmdir()
        os.replace(staging_dir, target)
        promoted = True

        # Phase B: Create OS-native links (with final target absolute path) and run check_desk.py
        sync_rc, sync_out, sync_err = run_cmd(
            [
                sys.executable,
                str(target / "scripts" / "sync_desk.py"),
                "--init",
                "--link-strategy",
                args.link_strategy,
            ],
            target,
        )
        if sync_out.strip():
            print(sync_out.strip())
        if sync_rc != 0:
            raise RuntimeError(f"sync_desk.py --init 실패 (exit {sync_rc}): {sync_err.strip()}")

        check_cmd = [sys.executable, str(target / "scripts" / "check_desk.py")]
        if gitless:
            check_cmd.append("--allow-gitless")
        chk_rc, chk_out, chk_err = run_cmd(check_cmd, target)
        if chk_out.strip():
            print(chk_out.strip())
        if chk_rc != 0:
            raise RuntimeError(f"check_desk.py 검증 실패 (exit {chk_rc}): {(chk_err or chk_out).strip()}")

    except Exception as exc:
        if staging_dir.exists() or staging_dir.is_symlink():
            safe_remove_tree(staging_dir)
        if promoted and (target.exists() or target.is_symlink()):
            safe_remove_tree(target)
        print(
            f"[FAIL] 비서실 프로비저닝 중 오류가 발생하여 임시 폴더를 롤백했습니다: {exc}",
            file=sys.stderr,
        )
        return 1

    # Step 10: Print Korean Session Switch Handoff Box
    print_handoff_box(
        target=target,
        template_root=template_root,
        desk_slug=desk_slug,
        iso_date=iso_date,
        track_slug=track_slug,
        gitless=gitless,
        copied_samples=copied_samples,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
