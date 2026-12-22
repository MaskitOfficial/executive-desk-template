#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Scaffold a Standard Agent Skill (role-<slug>) and Sync OKF company-profile.md & log.md.

100% stdlib, zero outbound data exfiltration (hire-role, executive-desk-template v1.1.0).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROLE_SKILL_NAME_RE = re.compile(r"^role-[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_SKILL_NAME_LEN = 64
DATE_HEADING_RE = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})\s*$")


def normalize_single_line(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def escape_table_cell(text: str) -> str:
    return normalize_single_line(text).replace("|", "\\|")


def normalize_role_skill_name(raw_slug: str) -> str:
    cleaned = raw_slug.strip().lower()
    if cleaned.startswith("role-"):
        cleaned = cleaned[5:]
    skill_name = f"role-{cleaned}"
    if (
        not cleaned
        or len(skill_name) > MAX_SKILL_NAME_LEN
        or not ROLE_SKILL_NAME_RE.fullmatch(skill_name)
    ):
        raise ValueError(
            f"잘못된 --slug 형식입니다: {raw_slug!r} "
            "(영문 소문자·숫자·단일 하이픈만 허용, 연속 하이픈/끝 하이픈 금지, 전체 64자 이하. 예: advisory -> role-advisory)"
        )
    return skill_name


def detect_desk_root(cli_root: Path | None) -> Path:
    if cli_root is not None:
        return cli_root.expanduser().resolve()
    cwd = Path.cwd().resolve()
    if (cwd / ".agents" / "skills").is_dir():
        return cwd
    # Fallback: climb from .agents/skills/hire-role/scripts/scaffold_role_skill.py
    candidate = Path(__file__).resolve().parents[4]
    if (candidate / ".agents" / "skills").is_dir():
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


def _refresh_frontmatter_timestamps(text: str, iso_date: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text
    close_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close_idx = i
            break
    if close_idx == -1:
        return text

    rfc3339 = f"{iso_date}T00:00:00Z"
    fm = lines[1:close_idx]
    new_fm: list[str] = []
    seen_generated = False
    i = 0
    n = len(fm)
    while i < n:
        ln = fm[i]
        if re.match(r"^timestamp\s*:", ln):
            i += 1
        elif re.match(r"^generated\s*:\s*\{.*\}\s*$", ln):
            new_fm.append(f'generated: {{ by: "process:hire-role", at: "{rfc3339}" }}')
            seen_generated = True
            i += 1
        elif re.match(r"^generated\s*:\s*$", ln):
            new_fm.append(ln)
            seen_generated = True
            i += 1
            seen_by = False
            seen_at = False
            while i < n and (fm[i].startswith(" ") or fm[i].startswith("\t")):
                sub = fm[i]
                indent = sub[: len(sub) - len(sub.lstrip(" \t"))]
                if re.match(r"^\s+by\s*:", sub):
                    new_fm.append(f'{indent}by: "process:hire-role"')
                    seen_by = True
                elif re.match(r"^\s+at\s*:", sub):
                    new_fm.append(f'{indent}at: "{rfc3339}"')
                    seen_at = True
                else:
                    new_fm.append(sub)
                i += 1
            if not seen_by:
                new_fm.append('  by: "process:hire-role"')
            if not seen_at:
                new_fm.append(f'  at: "{rfc3339}"')
        else:
            new_fm.append(ln)
            i += 1

    if not seen_generated:
        new_fm.extend(["generated:", '  by: "process:hire-role"', f'  at: "{rfc3339}"'])

    rebuilt = ["---", *new_fm, "---", *lines[close_idx + 1 :]]
    return "\n".join(rebuilt).rstrip("\n") + "\n"


def sync_company_profile_roster(
    desk_root: Path,
    skill_name: str,
    title: str,
    summary: str,
    iso_date: str,
) -> bool:
    profile_path = desk_root / "kb" / "references" / "company-profile.md"
    if not profile_path.is_file():
        return False

    text = profile_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    new_row = (
        f"| `{skill_name}` | 동적 채용 | "
        f"{escape_table_cell(title)} — {escape_table_cell(summary)} | "
        f"`.agents/skills/{skill_name}/SKILL.md` |"
    )

    lines = text.splitlines()
    row_pattern = re.compile(rf"^\|\s*`{re.escape(skill_name)}`\s*\|")
    replaced = False
    for idx, line in enumerate(lines):
        if row_pattern.match(line):
            lines[idx] = new_row
            replaced = True
            break

    if not replaced:
        end_marker_idx = next(
            (idx for idx, line in enumerate(lines) if "<!-- ACTIVE_SKILL_ROSTER_END -->" in line),
            None,
        )
        if end_marker_idx is not None:
            lines.insert(end_marker_idx, new_row)
        else:
            lines.append(new_row)

    updated_text = "\n".join(lines).rstrip("\n") + "\n"
    updated_text = _refresh_frontmatter_timestamps(updated_text, iso_date)
    profile_path.write_text(updated_text, encoding="utf-8", newline="\n")
    return True


def append_okf_log(desk_root: Path, skill_name: str, title: str, iso_date: str, explicit_date: bool) -> bool:
    log_path = desk_root / "kb" / "log.md"
    if not log_path.is_file():
        return False

    lines = log_path.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    existing_dates: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = DATE_HEADING_RE.match(line.strip())
        if m:
            existing_dates.append((idx, m.group(1)))

    effective_date = iso_date
    if existing_dates and not explicit_date and existing_dates[0][1] > effective_date:
        effective_date = existing_dates[0][1]

    entry_line = (
        f"- **Update**: Registered dynamic role skill `{skill_name}` ({normalize_single_line(title)}) "
        f"in [회사 프로필](references/company-profile.md)."
    )

    # Insert under matching date heading if present
    for idx, dt_str in existing_dates:
        if dt_str == effective_date:
            insert_at = idx + 1
            if insert_at < len(lines) and lines[insert_at].strip() == "":
                insert_at += 1
            lines.insert(insert_at, entry_line)
            log_path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
            return True

    # Otherwise insert a new newest date heading before the first date heading (or at end)
    block = [f"## {effective_date}", "", entry_line, ""]
    if existing_dates:
        first_idx = existing_dates[0][0]
        lines[first_idx:first_idx] = block
    else:
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.extend(block)
    log_path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    return True


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Scaffold a Standard Agent Skill (role-<slug>) and sync OKF company-profile.md & log.md (100%% stdlib)."
    )
    parser.add_argument("--slug", required=True, help="Role slug (auto-prefixed with role-).")
    parser.add_argument("--title", required=True, help="Human-readable Korean role title.")
    parser.add_argument("--summary", required=True, help="Concise 1-line role description.")
    parser.add_argument("--inputs", required=True, help="Element 1: starting materials / inputs.")
    parser.add_argument("--steps", required=True, help="Element 2: processing rules & order.")
    parser.add_argument("--stop-conditions", required=True, help="Element 3: stop / escalation conditions (Andon).")
    parser.add_argument("--deliverables", required=True, help="Element 4: acceptance deliverables.")
    parser.add_argument("--learned-columns", default="", help="Optional comma-separated column names from folder scan.")
    parser.add_argument("--date", default=None, help="ISO date YYYY-MM-DD (defaults to today).")
    parser.add_argument("--desk-root", type=Path, default=None, help="Target workspace root directory.")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing role-<slug> skill directory.")
    args = parser.parse_args()

    try:
        skill_name = normalize_role_skill_name(args.slug)
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    if args.date is not None:
        try:
            iso_date = datetime.date.fromisoformat(args.date.strip()).isoformat()
        except ValueError:
            print(f"[FAIL] --date 형식이 올바르지 않습니다 (YYYY-MM-DD 필요): {args.date!r}", file=sys.stderr)
            return 1
    else:
        iso_date = datetime.date.today().isoformat()

    desk_root = detect_desk_root(args.desk_root)
    if (desk_root / "scripts" / "provision_desk.py").is_file():
        print(
            "[FAIL] 불변 템플릿 팩토리(executive-desk-template) 내부에서는 커스텀 직무(role-*)를 생성할 수 없습니다.\n"
            "       먼저 ../<slug>-desk 개인 비서실을 생성한 뒤 그 폴더 안에서 실행하세요.",
            file=sys.stderr,
        )
        return 1

    clean_title = normalize_single_line(args.title)
    clean_summary = normalize_single_line(args.summary)
    learned_cols = [c.strip() for c in args.learned_columns.split(",") if c.strip()]

    skill_dir = desk_root / ".agents" / "skills" / skill_name
    if skill_dir.exists() and not args.force:
        print(
            f"[FAIL] 직무 스킬 `{skill_name}` 이(가) 이미 존재합니다: {skill_dir}\n"
            "       기존 직무 매뉴얼을 덮어쓰려면 --force 옵션을 명시해 주세요.",
            file=sys.stderr,
        )
        return 1

    ref_dir = skill_dir / "references"
    ref_dir.mkdir(parents=True, exist_ok=True)

    fm_desc = json.dumps(f"{clean_title} 전담 AI 직무 스킬 — {clean_summary}", ensure_ascii=False)
    skill_md_content = "\n".join(
        [
            "---",
            f"name: {skill_name}",
            f"description: {fm_desc}",
            "---",
            "",
            f"# {clean_title} (`{skill_name}`)",
            "",
            f"> {clean_summary}",
            "",
            "이 직무는 `hire-role` 스킬로 채용된 표준 `Agent Skill`입니다. "
            "실무 수행 전 반드시 [`references/manual.md`](references/manual.md)의 4요소 업무매뉴얼과 "
            "`kb/references/company-profile.md` 회사 기준을 먼저 확인하십시오.",
            "",
            "## 핵심 수행 절차 요약",
            "",
            f"1. **시작 재료 확인**: {normalize_single_line(args.inputs)}",
            f"2. **처리 기준 · 순서**: {normalize_single_line(args.steps)}",
            f"3. **멈춤 · 보고 조건 (안돈)**: {normalize_single_line(args.stop_conditions)}",
            f"4. **합격 산출물 출고**: {normalize_single_line(args.deliverables)}",
            "",
            "## 공통 안전 불변식",
            "",
            "- 원본 자료(`inbox/` 및 지정 참조 폴더)는 읽기 전용으로 보존하며 직접 덮어쓰지 않습니다.",
            "- 불필요한 개인정보 열은 사전 삭제(`Drop`)하며, 외부 발송·결제·원본 삭제는 반드시 대표님 최종 승인을 받습니다.",
            "- 상세 직무기술서 및 학습 스키마는 [`references/manual.md`](references/manual.md)를 참조합니다.",
            "",
        ]
    )
    (skill_dir / "SKILL.md").write_text(skill_md_content, encoding="utf-8", newline="\n")

    learned_section = (
        "\n".join(
            [
                "## 3. 기존 폴더 스캔 학습 스키마 (`Learned Columns`)",
                "",
                ", ".join(f"`{c}`" for c in learned_cols),
                "",
            ]
        )
        if learned_cols
        else ""
    )

    manual_md_content = "\n".join(
        [
            f"# 직무기술서(JD) 및 4요소 업무매뉴얼 — {clean_title} (`{skill_name}`)",
            "",
            f"- **스킬 식별자**: `{skill_name}`",
            f"- **채용일**: `{iso_date}`",
            f"- **한 줄 미션**: {clean_summary}",
            "",
            "## 1. 4요소 업무매뉴얼",
            "",
            "### ① 시작 재료 (`Inputs`)",
            f"- {args.inputs.strip()}",
            "",
            "### ② 처리 기준과 순서 (`Processing Steps`)",
            f"- {args.steps.strip()}",
            "",
            "### ③ 멈춤 · 보고 조건 — 안돈 (`Stop & Escalation Conditions`)",
            f"- {args.stop_conditions.strip()}",
            "",
            "### ④ 합격 산출물 (`Acceptance Deliverables`)",
            f"- {args.deliverables.strip()}",
            "",
            "## 2. 보고 형식",
            "",
            "- 항상 **결론 3줄 우선**으로 요약하고, 의사결정이 필요한 예외 사항은 4요소 브리프로 보고합니다.",
            "",
            learned_section,
        ]
    ).rstrip("\n") + "\n"
    (ref_dir / "manual.md").write_text(manual_md_content, encoding="utf-8", newline="\n")

    # Active Desk live link visibility check (.claude/skills -> .agents/skills)
    claude_skill_dir = desk_root / ".claude" / "skills" / skill_name
    claude_visible = (claude_skill_dir / "SKILL.md").is_file()

    profile_updated = sync_company_profile_roster(desk_root, skill_name, clean_title, clean_summary, iso_date)
    log_updated = False
    okf_valid: bool | None = None
    if profile_updated:
        log_updated = append_okf_log(desk_root, skill_name, clean_title, iso_date, explicit_date=(args.date is not None))
        validator = desk_root / ".agents" / "skills" / "okf-generate" / "scripts" / "validate.py"
        if validator.is_file() and (desk_root / "kb").is_dir():
            uv_bin = resolve_uv_binary()
            if not uv_bin:
                print("[FAIL] uv 실행 파일을 찾을 수 없어 OKF v0.3 검증(validate.py)을 수행할 수 없습니다.", file=sys.stderr)
                return 1
            run_env = dict(os.environ)
            run_env["PYTHONDONTWRITEBYTECODE"] = "1"
            proc = subprocess.run(
                [uv_bin, "run", "--script", str(validator), str(desk_root / "kb"), "--strict", "--json"],
                cwd=str(desk_root),
                env=run_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            try:
                parsed = json.loads(proc.stdout)
                okf_valid = (
                    proc.returncode == 0
                    and int(parsed.get("errors", 0)) == 0
                    and int(parsed.get("warnings", 0)) == 0
                )
            except json.JSONDecodeError:
                okf_valid = False
            if not okf_valid:
                print(
                    f"[FAIL] validate.py kb --strict 검증 실패:\n{proc.stdout}\n{proc.stderr}",
                    file=sys.stderr,
                )
                return 1

    result = {
        "status": "ok",
        "skill_name": skill_name,
        "skill_md": str(skill_dir / "SKILL.md"),
        "manual_md": str(ref_dir / "manual.md"),
        "claude_skill_visible": claude_visible,
        "company_profile_updated": profile_updated,
        "log_updated": log_updated,
        "okf_valid": okf_valid,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if claude_visible else 1


if __name__ == "__main__":
    sys.exit(main())
