---
name: update-desk
description: "팩토리 전용 무스크립트 원샷 자율 비서실 업데이트 스킬. 사용자가 기존 경영진 비서실의 '업데이트', '최신 버전', '/update-desk', 'update my desk' 등을 요청하면 오프라인-퍼스트(R-E1)로 사전 자동 백업 후 회사 기록·직무 100% 보존 하에 인프라·헌장을 일괄 이식·검증하고 평이 한국어 3~5줄 결과 보고만 출력합니다."
---

# Update Desk — 경영진 AI 비서실 무스크립트 원샷 자율 업데이트 (팩토리 전용)

이 스킬은 불변 템플릿 팩토리(`executive-desk-template`)에서 이미 운영 중인 형제 경영진 비서실(`../<slug>-desk`)을 **별도 업그레이드 스크립트 없이 한 번의 요청으로 끝까지 자율 업데이트**하는 공식 런북입니다.

---

## 핵심 운영 원칙 (`One-Shot Autonomous & Offline-First R-E1`)

1. **원샷 자율 완수 (`0`회 불필요한 중간 확인)**:
   - 실행 중 "이 항목도 적용할까요?" 같은 항목별 선택 질문을 **절대 던지지 마십시오.**
   - 아래 Step 1~5를 끝까지 스스로 완수한 뒤, 경영진에게 **평이 비즈니스 한국어 3~5줄 결과 보고**만 출력합니다.
   - 예외적으로 사용자 확인이 허용되는 경우는 딱 3가지뿐입니다:
     1. Step 1에서 업데이트 대상 후보 비서실이 2개 이상(또는 0개)일 때 **대상 폴더 1회 확인**
     2. Step 1에서 샌드박스 정책상 상위 폴더 쓰기가 차단되었을 때 **권한 승격 또는 재실행 1회 안내**
     3. Step 2(Git 모드)에서 대상 비서실에 저장되지 않은 미커밋 변경 사항이 남아 있을 때 **사전 세이브포인트 저장 여부 1회 확인**
2. **경영진 평이 한국어 (`0%` 불필요한 전산 용어)**:
   - 사용자가 먼저 기술 상세를 묻지 않는 한, 최종 보고와 안내 문구에 Git 해시, AST, JSON 스키마, 정규식, 심볼릭 링크, Junction 같은 전산 용어를 노출하지 마십시오.
3. **오프라인-퍼스트 (`R-E1`) & 원본 팩토리 `0 B` 불변**:
   - 외부 네트워크 요청·원격 다운로드·`git push`·원격 조작을 일절 수행하지 않습니다.
   - `executive-desk-template` 원본 팩토리 내부 파일은 **1바이트도 수정·추가하지 않습니다.**
   - 모든 Python 실행은 반드시 `PYTHONDONTWRITEBYTECODE=1 uv run`을 사용합니다.
4. **절대 불변 보호 목록 (`0 B` 수정·삭제·덮어쓰기 전면 금지)**:
   - `kb/**`
   - `archive/**`
   - `.env`, `.env.*` (단, `.env.example` 제외)
   - `inbox/**`
   - `workspace/**`
   - `exports/**`
   - 채용한 맞춤 직무 스킬(`.agents/skills/role-*/**`)
   - *(팩토리 전용 자산인 `setup-desk`, `update-desk`, `scripts/provision_desk.py`, `CHANGELOG.md`, `00_3분만에_시작하는_법.html`, `LICENSE`, `.github/`, `samples/`는 대상 비서실에 절대 복사하지 않습니다.)*

---

## Step 1. 자동 탐색 & 비서실 타입 검증

1. **대상 경로 결정**:
   - 사용자가 경로(예: `../ceo-desk`)를 명시했으면 해당 경로를 절대 경로로 해석해 검증합니다.
   - 경로가 미지정이면 현재 팩토리의 상위 폴더(`../`)에서 `.agents/skills/`와 `kb/`를 모두 보유한 형제 폴더를 자동 스캔합니다(`scripts/provision_desk.py`가 있는 팩토리 폴더는 제외).
2. **타 템플릿 오인 덮어쓰기 차단 (타입 검증)**:
   - 후보 폴더에 `.agents/template-origin.json`이 존재하면 `template_id == "executive-desk-template"`인 경우만 적격 대상으로 인정합니다(다른 `template_id` 예: `workshop-desk-template`은 즉시 제외·차단).
   - `.agents/template-origin.json`이 없는 레거시 비서실이면 `kb/references/company-profile.md` + `scripts/check_desk.py` + 경영진 기본 스킬(`voice-to-decision`, `contract-labor-guard`, `inbox-organizer`, `hire-role`, `cross-audit` 중 다수)이 모두 존재하는지 확인해 타 템플릿이나 일반 프로젝트 오인 덮어쓰기를 원천 차단합니다.
3. **진행 분기**:
   - 적격 비서실이 **1개**면 묻지 않고 즉시 Step 2로 진행합니다.
   - **2개 이상**이면 어떤 비서실을 업데이트할지 평이 한국어로 **1회만** 확인합니다.
   - **0개**면 업데이트할 비서실 폴더 경로를 평이 한국어로 **1회만** 여쭙습니다.
   - 대상이 타 템플릿 폴더로 판별되면 안전을 위해 업데이트를 중단하고 사유를 1줄로 안내합니다.
4. **외부 폴더 쓰기 권한 확인**:
   - 대상 비서실(`../<slug>-desk`)은 팩토리 바깥(상위 형제 폴더)에 위치합니다. 샌드박스 환경에서 상위 폴더 쓰기가 차단되면 권한 승격(`escalated permissions`)을 요청하거나, `codex --add-dir ..`로 다시 실행해 달라고 평이 한국어로 안내합니다.

---

## Step 2. 자동 사전 백업 (1바이트도 수정하기 전 필수)

타임스탬프 `TS`를 `YYYYMMDD-HHMMSS` 형식으로 생성하고, 대상 비서실의 동작 모드에 따라 **단 1바이트도 변경하기 전에** 안전 백업을 확보합니다.

### A. Git 모드 (`<target>/.git` 존재 및 `git` 실행 가능)

1. `git -C "<target>" status --short`로 작업 폴더 상태를 확인합니다.
2. **깨끗한 상태(출력 없음)**이면 즉시 아래 사전 세이브포인트 태그를 자동 생성하고 Step 3으로 진행합니다:
   ```bash
   git -C "<target>" tag "pre-upgrade-${TS}"
   ```
3. **저장되지 않은 변경 사항이 존재**하면 덮어쓰지 말고 대표님께 평이 한국어로 **딱 1회만** 확인합니다:
   > "현재 비서실에 아직 저장되지 않은 작업 내용이 있습니다. 먼저 현재 상태를 안전하게 저장(세이브포인트)한 뒤 업데이트를 진행할까요?"
   - 승인 시: 현재 사용자 작업 변경분만 커밋(`CLAUDE.md`·`.claude/skills` 제외)한 뒤 `git -C "<target>" tag "pre-upgrade-${TS}"`를 생성하고 진행합니다.
   - 거부 시: 1바이트도 수정하지 않고 안전하게 종료합니다.

### B. Gitless 모드 (`<target>/.desk/mode.json` 존재 또는 `<target>/.git` 부재)

1. 업데이트로 수정·교체될 가능성이 있는 대상 파일 원본 전체(`AGENTS.md`, `scripts/**`, 기본 활성 9종 스킬, `.okf-garden.yaml`, `.gitignore`, `.env.example`, `.claude/settings.json`, 기존 `.agents/template-origin.json` 등)를 디렉토리 구조를 유지한 채 `<target>/.desk/backups/pre-upgrade-${TS}/`에 통째로 복사합니다.
2. Step 5의 지식함 무손실 검증(`audit_okf.py kb --loss-check --snapshot`)을 위해, 팩토리의 `move_okf.py`로 대상 비서실 `kb/` 개념 파일들의 사전 스냅샷을 함께 남깁니다(레거시 비서실에서도 안정 동작):
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run --script .agents/skills/okf-garden/scripts/move_okf.py \
     snapshot "<target>/kb" <kb-concept-rel-paths...> \
     --config .okf-garden.yaml \
     --backup-dir "<target>/.desk/backups" \
     --gitless
   ```

---

## Step 3. 기준점 확인 & 구조화 `CHANGELOG.md` Delta 판별

1. `<target>/.agents/template-origin.json`을 읽습니다. 파일이 없으면 레거시(초기 `v1.1.0` 이전/당시) 비서실로 간주합니다.
2. 팩토리 루트의 `CHANGELOG.md`를 읽고, 각 버전(`v1.1.1`, `v1.2.0` 등)의 **`미적용 판별 기준`**을 `<target>`의 실제 파일과 하나씩 대조해 미적용 개선 항목을 빠짐없이 추출합니다.
   - 점검 대상 예시:
     - `AGENTS.md` §3의 `Act-First` 3단 반영 경계(`Auto`/`Suggest`/`Skip`) · 멀티턴 전환 · 기록 무게 분리 · `MEMORY.md` 이중 저장 방지 유무
     - `scripts/check_desk.py`의 `def check_okf_log_staged`, `SHA256_HASH_RE`, `ALLOWED_PYYAML_DEP_RE` 유무
     - `scripts/sync_desk.py`, `scripts/hooks/{pre-commit,pre-push,post-checkout,post-merge}` 바이트 일치 여부
     - 기본 활성 9종 스킬(`.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness,voice-to-decision,contract-labor-guard,inbox-organizer,hire-role,cross-audit}/**`)의 최신 정본 일치 및 `.py.lock` 포함 여부
     - `.okf-garden.yaml` 존재 및 필수 키 유무, `.gitignore`의 `.okf-backups/` 유무, `.claude/settings.json` 20개 필수 deny 규칙 충족 여부, `.env.example` 최신화 여부
     - `kb/references/company-profile.md` 구 평탄 키 구조 여부 *(탐지만 수행, `kb/**` 절대 불변 원칙에 따라 자동 수정 금지!)*
     - `.agents/template-origin.json` 존재 및 최신 버전 일치 여부
3. 팩토리에 `.git/`이 있고 `template_commit`이 유효한 커밋 해시(`"zip-release"`가 아님)이며 `git`이 가용하면, 보조적으로 `git diff <template_commit>..HEAD --stat`을 확인해 누락된 인프라 변경 파일이 없는지 교차 대조합니다. (`.zip` 배포본 등 `.git/`이 없는 환경에서도 `CHANGELOG.md`만으로 100% 판별 가능해야 합니다.)

---

## Step 4. 진화 존중 일괄 이식 & 자율 복구

### 4.1 절대 불변 보호 확인 (`0 B`)

이식 전후로 `kb/**`, `archive/**`, `.env`, `.env.*`(`.env.example` 제외), `inbox/**`, `workspace/**`, `exports/**`, `.agents/skills/role-*/**`는 단 1바이트도 수정·삭제하지 않습니다.

### 4.2 미수정 인프라 — 바이트 복사 강제 (`No LLM Retyping`)

- 대상 파일: `scripts/check_desk.py`, `scripts/sync_desk.py`, `scripts/hooks/{pre-commit,pre-push,post-checkout,post-merge}`, 기본 활성 9종 스킬(`.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness,voice-to-decision,contract-labor-guard,inbox-organizer,hire-role,cross-audit}/**`).
- **절대 LLM이 파일 본문을 다시 타이핑하거나 요약·재작성하지 마십시오.**
- 반드시 OS 파일 복사(`PYTHONDONTWRITEBYTECODE=1 uv run --no-project python`의 `shutil.copy2` 또는 `cp -p`)로 팩토리 정본을 그대로 복제하고, 텍스트 파일 `LF` 줄바꿈과 POSIX 실행 권한(`scripts/*.py`, `scripts/hooks/*`, `.agents/skills/*/scripts/*.py`는 `0o755`)을 보존합니다.
- **커스텀 흔적 감지 시**: 대상 파일이 이전 팩토리 버전과도 다르게 사용자가 직접 수정한 커스텀 파일로 판별되면 통째로 덮어쓰지 말고 기존 커스텀 로직을 보존하며 시맨틱 병합합니다.
- Active Desk에서는 `.claude/skills`가 `.agents/skills`를 가리키는 OS 링크이므로 **`.agents/skills/`만 갱신**하고 `.claude/skills`를 직접 덮어쓰지 않습니다.

### 4.3 진화·설정 파일 — 시맨틱 병합 (`Semantic Merge`)

- **`<target>/AGENTS.md`**:
  - 대표 호칭·회사 개요·협상 레드라인·고액 계약 기준액·1순위 경영 트랙·사용자가 추가한 커스텀 규칙을 **100% 원형 보존**합니다.
  - 팩토리 시드(`.agents/skills/setup-desk/seeds/AGENTS-template.md`)와 비교해 새로 추가되거나 정교화된 운영 원칙 문단(예: §3 `Act-First` 3단 `Auto`/`Suggest`/`Skip` 경계 · 멀티턴 확정 전환 · 기록 무게 분리 · `MEMORY.md` 이중 저장 방지)만 정확한 위치에 자연스럽게 병합합니다.
  - `CLAUDE.md`는 직접 수정하지 않고 Step 5의 `sync_desk.py --heal-links`로 자동 동기화합니다.
- **`<target>/.okf-garden.yaml`**:
  - 없으면 팩토리 `.okf-garden.yaml`을 바이트 복사합니다.
  - 이미 있으면 기존 커스텀 항목(`extra_id_patterns`, `mutability_rules` 등)을 보존하면서 누락된 기본 키(`backup_dir`, `gitless_marker`, `archive_dir`, `locale` 등)만 합집합 병합합니다.
- **`<target>/.gitignore`**:
  - Active Desk 필수 줄(`.claude/skills`, `.claude/skills/`) 및 사용자 커스텀 규칙을 100% 보존하면서 누락된 최신 규칙(예: `.okf-backups/`)만 추가합니다.
- **`<target>/.env.example`**:
  - 사용자가 추가한 예시 키·주석을 보존하면서 안내 문구를 최신화합니다(실제 `.env`는 절대 열람·수정 금지).
- **`<target>/.claude/settings.json`**:
  - 사용자의 기존 커스텀 권한 설정을 유지하면서 `permissions.deny`에 필수 20개 차단 규칙을 합집합으로 병합합니다. `.env.example`을 막는 와일드카드(`Read(./.env.*)` 등)나 구식 콜론 문법(`Bash(cat:*.env*)`)이 남아 있으면 안전하게 정리합니다.

### 4.4 자율 복구 루프 (`Self-Healing`, 최대 3회)

- 병합 충돌, 구버전 폴더 차이, 링크 깨짐, Step 5 검증기 오류가 발생해도 중간에 멈춰 사용자에게 해결을 미루지 말고 **스스로 원인을 분석·수정해 재검증**합니다(최대 3회 수습).
- 최대 3회 수습 후에도 해결 불가능한 OS 파일 잠금(예: Windows Excel 잠금)이나 파일시스템 권한 오류가 남을 때만:
  - **Git 모드**: `git -C "<target>" reset --hard "pre-upgrade-${TS}"` 및 이번 업데이트로 새로 생성된 미추적 파일만 정리해 완벽 원복.
  - **Gitless 모드**: `<target>/.desk/backups/pre-upgrade-${TS}/` 원본을 그대로 복원해 완벽 원복.
  - 원복 완료 후 경영진에게 평이 한국어 **1줄 안내**(원인 요약 + 기존 상태 100% 안전 복구 완료)만 출력하고 종료합니다.

---

## Step 5. 기존 검증기 전수 통과 · 메타 갱신 · 안전한 로컬 커밋

대상 비서실(`<target>`)을 작업 디렉토리로 하여 아래 검증을 **모두 통과(`Exit Code 0`)**할 때까지 실행합니다:

1. **OS 링크 · 훅 치유 및 동기화**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run --script scripts/sync_desk.py --heal-links
   ```
   *(Git 모드에서 `scripts/hooks/*`가 갱신되었다면 `PYTHONDONTWRITEBYTECODE=1 uv run --script scripts/sync_desk.py`를 추가 실행해 `.git/hooks/*`까지 바이트 일치시킵니다.)*
2. **전체 건강 · 보안 · R-E1 검증**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run --script scripts/check_desk.py
   PYTHONDONTWRITEBYTECODE=1 uv run --script scripts/check_desk.py --r-e1-only
   ```
   *(Gitless 모드에서 필요 시 `--allow-gitless` 부여.)*
3. **경영 기억장부(`kb/`) 엄격 검증 & 무손실 검증**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run --script .agents/skills/okf-generate/scripts/validate.py kb --strict
   ```
   - **Git 모드**:
     ```bash
     PYTHONDONTWRITEBYTECODE=1 uv run --script .agents/skills/okf-garden/scripts/audit_okf.py kb --loss-check --base HEAD
     ```
   - **Gitless 모드**:
     ```bash
     PYTHONDONTWRITEBYTECODE=1 uv run --script .agents/skills/okf-garden/scripts/audit_okf.py kb --loss-check --snapshot
     ```
   - 위 검증 모두 `0 error(s), 0 warning(s)` 및 무손실 통과 필수.
4. **`.agents/template-origin.json` 생성 · 갱신**:
   - `<target>/.agents/template-origin.json`을 UTF-8 `LF` JSON으로 기록합니다:
     - `schema_version`: `1`
     - `template_id`: `"executive-desk-template"`
     - `template_version`: 팩토리 최신 버전(예: `"1.2.0"`, `CHANGELOG.md` 최상단 버전과 일치)
     - `template_commit`: 팩토리 `.git` 존재 및 `git` 가용 시 `git -C "<factory>" rev-parse --short HEAD`, 아니면 `"zip-release"`
     - `created_at`: 기존 파일에 값이 있으면 **그대로 보존**, 없으면 현재 UTC ISO-8601 시각(`YYYY-MM-DDTHH:MM:SSZ`)
     - `updated_at`: 현재 UTC ISO-8601 시각(`YYYY-MM-DDTHH:MM:SSZ`)
5. **Git 모드 안전한 로컬 커밋 (`git add -A` 절대 금지 · `git push` 절대 금지)**:
   - **`git add -A`는 절대 사용하지 마십시오.**
   - 이번 업데이트로 실제 수정·추가한 경로만 명시적으로 `git -C "<target>" add -- <path1> <path2> ...`로 스테이징합니다(예: `AGENTS.md`, `scripts/check_desk.py`, `.agents/skills/...`, `.agents/template-origin.json`, `.okf-garden.yaml`, `.gitignore`, `.env.example`, `.claude/settings.json`).
   - **`CLAUDE.md`와 `.claude/skills`는 절대 스테이징 금지!** `git -C "<target>" diff --cached --name-only`로 두 경로가 포함되지 않았음을 확인합니다(만약 포함되었다면 즉시 `git -C "<target>" reset -q HEAD -- CLAUDE.md .claude/skills` 후 `sync_desk.py --heal-links` 재실행).
   - 변경된 스테이징 파일이 있으면 아래 형식의 로컬 커밋 1건만 생성합니다(**원격 `git push` 절대 금지**):
     ```bash
     git -C "<target>" -c commit.gpgsign=false commit -m "chore(upgrade): update desk harness from executive-desk-template <version>"
     ```
   - 커밋 직후 `git -C "<target>" status --short`가 깨끗한지 확인하고, 팩토리 원본(`executive-desk-template`)도 0바이트 불변인지 확인합니다.

---

## 최종 보고 형식 (경영진 평이 한국어 3~5줄)

모든 검증을 통과하면 기술 용어를 빼고 아래 3~5줄 분량의 간결한 평이 한국어 보고만 출력합니다:

- **업데이트 완료**: 비서실(`<이름>-desk`)을 최신 버전(`v1.2.0`)으로 안전하게 업데이트하고 모든 자동 안전 점검을 통과했습니다.
- **적용된 주요 개선**: (예: 기억장부 자동 반영 기준 정교화, 변경 이력 길이 사전 점검, 내부 검증 도구 최신화 등 핵심 1줄 요약)
- **100% 안전 보존**: 회사 기억장부(`kb/`), 보관 서고(`archive/`), 투입 서류·원장·결과물(`inbox/`, `workspace/`, `exports/`), 환경 설정(`.env`), 채용한 맞춤 직무 및 대표님 프로필·협상 기준은 단 1글자도 훼손 없이 그대로 유지되었습니다.
- **되돌리기 방법**: *(Git 모드)* 필요 시 사전 저장 시점(`pre-upgrade-YYYYMMDD-HHMMSS`)으로 언제든 되돌릴 수 있습니다. / *(Gitless 모드)* 수정 전 원본이 `.desk/backups/pre-upgrade-YYYYMMDD-HHMMSS/` 폴더에 자동 보관되어 있어 언제든 복구할 수 있습니다.
- *(선택 1줄 — `kb/references/company-profile.md` 구 키 구조가 탐지된 경우에만)*: 회사 프로필 문서(`kb/references/company-profile.md`)는 안전을 위해 건드리지 않았으며, 현재도 정상 동작하지만 원하시면 새 세션에서 최신 양식으로 깔끔히 정돈해 드릴 수 있습니다.
