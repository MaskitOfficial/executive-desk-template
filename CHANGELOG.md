# Changelog — `executive-desk-template`

`executive-desk-template` 불변 팩토리에서 생성된 경영진 개인 AI 비서실(`../<slug>-desk`)의 버전별 변경 이력 및 무스크립트 자율 업데이트(`update-desk`) 기준 명세입니다.
본 문서는 **데이터 외부 전송 `0%` (`R-E1`)** 원칙에 따라 원격 URL을 일절 포함하지 않으며, 오프라인 환경에서도 에이전트가 미적용 개선 사항을 판별·이식할 수 있도록 구조화되어 있습니다.

---

## 절대 불변 보호 목록 (`0 B` 보존 · 자동 수정/덮어쓰기 금지)

기존 비서실(`../<slug>-desk`)을 업데이트할 때 아래 경로는 **단 1바이트도 수정·삭제·덮어쓰지 않고 100% 원형 보존**합니다.

- `kb/**` (회사 프로필·협상 레드라인·의사결정 ADR·경영 트랙·일자별 기록·로그 전체)
- `archive/**` (완료된 일회성 작업물 `archive/runs/` 및 아카이브 로그 `archive/logs/`)
- `.env`, `.env.*` (단, 빈칸 양식 `.env.example`만 제외)
- `inbox/**` (투입 서류·통화 녹음·체험 샘플 원본)
- `workspace/**` (`contracts/`, `crm/`, `operations/` 민감 실무 원장 및 작업 파일)
- `exports/**` (전문가 브리프·단일 로컬 HTML 대시보드·지시문 및 메일 초안)
- 채용한 맞춤 직무 스킬 (`.agents/skills/role-*/**`)

> **이식 원칙 요약**:
> - **바이트 복사 (`Byte-Copy`)**: 사용자가 수정하지 않은 표준 인프라(`scripts/check_desk.py`, `scripts/sync_desk.py`, `scripts/hooks/*`, 기본 활성 9종 스킬)는 LLM 재작성을 금지하고 OS 파일 복사(`shutil.copy2` / `cp -p`, `LF`·실행권한 보존)로 그대로 복제합니다. 커스텀 흔적이 있으면 기존 커스텀을 보존하며 시맨틱 병합합니다.
> - **시맨틱 병합 (`Semantic Merge`)**: 진화한 `AGENTS.md`, `.okf-garden.yaml`, `.gitignore`, `.env.example`, `.claude/settings.json`은 대표 프로필·회사 개요·협상 레드라인·고액 계약 기준·사용자 커스텀 규칙을 100% 보존하면서 신규 개선 문단·필수 키만 병합합니다.
> - **팩토리 전용 자산 미복사**: `setup-desk`, `update-desk`, `scripts/provision_desk.py`, `CHANGELOG.md`, `00_3분만에_시작하는_법.html`, `LICENSE`, `.github/`, `samples/`는 대상 비서실에 절대 복사하지 않습니다.

---

## v1.2.0 (2026-12-25)

실제 Git 이력 기준: `a911f69` (`2026-12-22`), `665bcb9` (`2026-12-22`), `dafbc31` (`2026-12-25`) 및 `v1.2.0` 무스크립트 자율 `update-desk` · `.agents/template-origin.json` 메타데이터 체계.

### 1. 경영진 `Act-First` 3단 반영 경계(`Auto` / `Suggest` / `Skip`) · 멀티턴 확정 전환 · `MEMORY.md` 이중 저장 방지 (`dafbc31`, 2026-12-25)

- **대상 파일**:
  - 대상 비서실: `<desk>/AGENTS.md` (§3 단일 경영 기억장부 운영 원칙)
  - 팩토리 시드: `.agents/skills/setup-desk/seeds/AGENTS-template.md` (§3)
- **미적용 판별 기준**:
  - `<desk>/AGENTS.md` §3에 `3단 반영 경계`, `Suggest`, `Skip`, `기록 무게 분리`, `MEMORY.md` 이중 저장 방지 문구 중 하나 이상이 부재함.
- **이식 원칙**:
  - **시맨틱 병합**: `<desk>/AGENTS.md`의 대표자·회사 개요·협상 레드라인·고액 기준액·1순위 경영 트랙·사용자 커스텀 규칙을 **100% 보존**하면서 §3의 `Act-First` 문단만 팩토리 시드의 3단 경계(`Auto` / `Suggest` / `Skip` · 멀티턴 확정 전환 · 기록 무게 분리 · Claude Code `MEMORY.md` 이중 저장 방지)로 병합. (`CLAUDE.md`는 직접 편집하지 않고 `scripts/sync_desk.py --heal-links`로 동기화.)

### 2. `kb/log.md` 2단 `pre-commit` 길이 가드 (`>120자` 경고 / `>200자` 차단) (`dafbc31`, 2026-12-25)

- **대상 파일**:
  - 대상 비서실: `<desk>/scripts/check_desk.py`
  - 팩토리 원본: `scripts/check_desk.py`
- **미적용 판별 기준**:
  - `<desk>/scripts/check_desk.py`에 `def check_okf_log_staged`, `def _visible_log_text`, `LOG_ENTRY_RE` 정의가 부재함.
- **이식 원칙**:
  - **바이트 복사**: 대상 `scripts/check_desk.py`에 로컬 커스텀 흔적이 없으면 팩토리 `scripts/check_desk.py`를 OS 파일 복사(`LF`·실행권한 `0755` 보존)로 복제. 커스텀 흔적이 있으면 커스텀을 살려 시맨틱 병합.

### 3. `company-profile.md` OKF v0.3 `x-exec:` 확장 네임스페이스 정돈 (`0/0/0 info`) (`665bcb9`, 2026-12-22)

- **대상 파일**:
  - 대상 비서실: `<desk>/kb/references/company-profile.md`
  - 팩토리 시드: `.agents/skills/setup-desk/seeds/company-profile-template.md`
- **미적용 판별 기준**:
  - `<desk>/kb/references/company-profile.md` YAML frontmatter에 `x-exec:` 중첩 블록이 없고 `desk_slug:`, `owner:`, `high_value_contract_krw:` 등이 최상위 키로 평탄 배치된 구 키 구조임.
- **이식 원칙**:
  - **절대 불변 보호 (`0 B` 보존 · 안내 전용)**: `kb/**`는 절대 불변 보호 대상이므로 `update-desk`가 자동 수정하거나 덮어쓰지 않고 **원본 0바이트를 그대로 보존**함. 구 키 구조가 탐지되면 최종 보고에 선택 정비 안내만 1줄 참고로 제시함(기존 `check_redlines.py`는 평탄 키와 `x-exec:` 중첩 키를 모두 호환하며 `validate.py kb --strict` 역시 오류·경고 없이 정상 통과함).

### 4. `PyYAML` 범위 완화(`>=6.0,<7`) 및 lockfile SHA-256 해시 검증 (`a911f69`, 2026-12-22)

- **대상 파일**:
  - 대상 비서실: `<desk>/.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness}/**`, `<desk>/scripts/check_desk.py`
  - 팩토리 원본: `.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness}/**`, `scripts/check_desk.py`
- **미적용 판별 기준**:
  - `<desk>/scripts/check_desk.py`에 `SHA256_HASH_RE` 또는 `ALLOWED_PYYAML_DEP_RE` 정의가 부재하거나, 코어 4종 스킬 스크립트 PEP 723 헤더에 구 고정 핀(`pyyaml==6.0.5`)이 잔존함.
- **이식 원칙**:
  - **바이트 복사**: 미수정 코어 4종 스킬(`.py`와 sibling `.py.lock` 쌍 및 `SKILL.md`·`UPSTREAM.json`·`references/`)과 `scripts/check_desk.py`를 팩토리 정본에서 OS 파일 복사(`LF`·실행권한 보존)로 일괄 복제. (`.claude/skills`는 직접 덮어쓰지 않고 `sync_desk.py --heal-links`로 연결 유지.)

### 5. `.agents/template-origin.json` 메타데이터 및 무스크립트 자율 `update-desk` 체계 (`2026-12-25`)

- **대상 파일**:
  - 대상 비서실: `<desk>/.agents/template-origin.json`
  - 팩토리 원본/생성기: `scripts/provision_desk.py` (신규 생성 시), `.agents/skills/update-desk/SKILL.md` (기존 비서실 업데이트 완료 시; 단 `update-desk` 스킬·`CHANGELOG.md`는 팩토리 전용이므로 대상 비서실에 미복사)
- **미적용 판별 기준**:
  - `<desk>/.agents/template-origin.json` 파일이 부재하거나 `schema_version != 1`, `template_id != "executive-desk-template"`, 또는 `template_version`이 `"1.2.0"` 미만임.
- **이식 원칙**:
  - **메타데이터 생성/갱신**: 기존 파일이 있으면 `created_at`을 보존하고(없으면 현재 UTC 시각 기록), `schema_version: 1`, `template_id: "executive-desk-template"`, `template_version: "1.2.0"`, `template_commit`(팩토리 `.git` 가용 시 `git rev-parse --short HEAD`, 아니면 `"zip-release"`), `updated_at`을 UTF-8 `LF` JSON으로 기록.

---

## v1.1.1 (2026-12-22)

실제 Git 이력 기준: `97bb4f0` (`tag: v1.1.1`, `feat(core-skills): sync Gate P1 zero-bias core skills and .okf-garden.yaml`).

### 1. `.okf-garden.yaml` 호스트 정책 설정 신설 (`97bb4f0`, 2026-12-22)

- **대상 파일**:
  - 대상 비서실: `<desk>/.okf-garden.yaml`
  - 팩토리 원본: `.okf-garden.yaml`
- **미적용 판별 기준**:
  - `<desk>/.okf-garden.yaml` 파일이 부재하거나 `backup_dir: ".desk/backups"`, `gitless_marker: ".desk/mode.json"`, `mutability_rules` 키가 누락됨.
- **이식 원칙**:
  - 파일이 없으면 팩토리 `.okf-garden.yaml`을 OS 바이트 복사(`LF`). 이미 존재하면 사용자 커스텀 규칙(`extra_id_patterns`, `mutability_rules` 등)을 100% 보존하며 누락된 기본 키만 시맨틱 병합.

### 2. `.gitignore` `.okf-backups/` 제외 규칙 추가 (`97bb4f0`, 2026-12-22)

- **대상 파일**:
  - 대상 비서실: `<desk>/.gitignore`
  - 팩토리 원본: `.gitignore`
- **미적용 판별 기준**:
  - `<desk>/.gitignore`에 `.okf-backups/` 줄이 부재함.
- **이식 원칙**:
  - **시맨틱 병합**: Active Desk 전용 제외 규칙(`.claude/skills`, `.claude/skills/`) 및 사용자 커스텀 무시 규칙을 100% 보존하면서 `.okf-backups/` 줄만 추가.

### 3. Gate P1 Zero-Bias 코어 4종 스킬 동기화 (`97bb4f0`, 2026-12-22)

- **대상 파일**:
  - 대상 비서실: `<desk>/.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness}/**`
  - 팩토리 원본: `.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness}/**`
- **미적용 판별 기준**:
  - `<desk>/.agents/skills/okf-garden/scripts/audit_okf.py` 또는 `move_okf.py`에 `.okf-garden.yaml` 설정 로더(`GARDEN_CONFIG_FILENAME`)가 부재하거나, `build-harness/scripts/verify_harness.py` · `okf-consume/UPSTREAM.json` · `okf-generate/UPSTREAM.json`이 팩토리 정본과 불일치함.
- **이식 원칙**:
  - **바이트 복사**: 미수정 코어 4종 스킬은 팩토리 정본을 OS 파일 복사(`LF`·실행권한 보존)로 복제. 로컬 커스텀 흔적이 있으면 커스텀을 살려 시맨틱 병합.

---

## v1.1.0 (2026-12-22)

실제 Git 이력 기준: `114eccc`..`2e463ec` (`tag: v1.1.0`, `v1.0.0` `c20cd62` 2026-12-15 기반 대규모 업그레이드).

- **OKF v0.3 3종 스킬 & `build-harness` · `archive/` Layer 2 도입 (`114eccc`)**: 공식 `okf-consume` · `okf-generate` · `okf-garden` 3종 스킬과 `build-harness` 탑재, 완료 작업물·오래된 로그 분리용 `archive/{runs,logs}/` 도입, `uv run --script` 표준화.
- **R-E1 데이터 외부 전송 `0%` 경량 실수 유출 방지(`Accidental Leak Guard`) 단일 SSoT 강화 (`fe6afd2`, `70a4b2a`, `ccb5c1c`, `07eba06`, `1049955`, `c454d74`)**: `scripts/check_desk.py`에서 Python AST, PEP 723 `.py.lock`, HTML/CSS/JS/SVG 외부 리소스, 셸 전송 명령, `pre-commit --no-renames`를 단일 SSoT로 정적 감사하고 `cross-audit`에서 재사용.
- **Gate K1 무손실 큐레이션 (`6c8bf60`, `fd621e6`)**: `Evidence vs. Synthesis` 분리, 선분리 후압축(`Extract-Before-Compress`), `pre-commit` 단계 `audit_okf.py kb --loss-check --staged --fail-on-evidence-only` 자동 차단, 백틱 금액 앵커 델타 및 한글 파일명 검증, Gitless `move_okf.py snapshot` 회전·심볼릭 링크 차단.
- **Gate S1 얇은 보안 코어 & R-E5 2단 점진 런타임 (`c454d74`)**: `.claude/settings.json` 20개 `permissions.deny` 규칙(공백 문법 `Bash(cat *.env*)`), `uv` 3분 기동 필수 + `git · node · pnpm` 권장 표준 스택 및 Gitless 로컬 모드 완주.
- **경영진 입문서 중심 `README.md` 개편 (`2e463ec`)**: 비개발자 경영진 3분 시작 · 5대 내장 참모 · 보안/법무 안전선 · 3단계 확장 사다리 중심으로 개편.
