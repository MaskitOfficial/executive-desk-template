---
name: setup-desk
description: "1-Time 3-Act Executive Onboarding for MaskitOfficial/executive-desk-template v1.1.0 (Immutable Factory). Activate immediately on the user's first greeting ('안녕', '시작할게', '내 비서실 만들어줘') or /setup-desk to run read-only preflight checks (Act 1), ask 4 concise Korean executive questions (Act 2), and spawn a brand-new sibling executive desk ../<slug>-desk via scripts/provision_desk.py while leaving executive-desk-template 0 bytes untouched (Act 3)."
---

# Setup Desk (`v1.1.0`) — 경영진 AI 비서실 3막(3-Act) 생성 온보딩

이 스킬은 불변 템플릿 팩토리(`executive-desk-template`)에서 **① 읽기 전용 환경 사전 진단(Act 1) → ② 경영진 4문항 핵심 인터뷰(Act 2) → ③ 형제 폴더 `../<slug>-desk` 독립 비서실 자동 생성 및 세션 전환 안내(Act 3)**를 한 번에 진행하는 공식 온보딩 런북입니다.

---

## 절대 불변 원칙 (`Immutable Factory Rules`)

- **원본 템플릿 `0`바이트 불변 보장**: `executive-desk-template` 내부에서 `.env` 생성, `AGENTS.md` / `README.md` 덮어쓰기, `setup-desk` 삭제, 사용자 개인 데이터(`kb/`, `inbox/`, `workspace/`, `exports/`) 기록을 **절대 수행하지 않습니다.**
- **형제 독립 비서실 생성 (`../<slug>-desk`)**: 실제 비서실은 상위 안전 로컬 폴더에 새 폴더 `../<slug>-desk`(예: `../ceo-desk`)로 생성되며, OS 네이티브 라이브 링크와 `kb/references/company-profile.md` 단일 정본이 장착됩니다.
- **2단 점진 런타임(`uv` 3분 기동 필수 + `git · node · pnpm` 권장) · 데이터 외부 전송 `0%`**: 첫 3분 셋업은 관리자 권한이 필요 없는 경량 `uv` 1줄 설치만으로 `OKF v0.3` 검증까지 즉시 완료합니다(`git`이 없는 순정 PC에서도 **Gitless 모드(`.desk/mode.json`)**로 중단 없이 완주). `git` · `node` · `pnpm`은 추후 세이브포인트 · `build-harness` 형제 프로젝트 · 선택형 MCP 확장을 위한 권장 표준 스택으로 사전 진단 시 비차단 안내만 제공합니다.
- **평이 비즈니스 한국어**: 개발 전문용어 대신 대표·임원이 즉시 이해할 수 있는 간결한 비즈니스 언어로 진행합니다.

---

## Act 1. 읽기 전용 환경 · 안전 경로 사전 진단 (Read-Only Pre-Flight)

사용자가 첫 인사를 건네거나 셋업을 요청하면, 템플릿 파일을 1바이트도 건드리지 않는 아래 **읽기 전용 사전 진단 1건**을 먼저 실행합니다:

```bash
uv run --script scripts/check_desk.py --preflight
```

### 사전 진단 결과별 대응 가이드

1. **`uv`가 설치되지 않은 경우**:
   - 관리자 권한이 필요 없는 **`uv` 1줄 설치 명령**을 먼저 안내합니다 (`uv`만으로 3분 온보딩과 `OKF v0.3` 검증이 완주되며, `git` · `node` · `pnpm`은 Act 1 사전 진단에서 미설치여도 차단하지 않고 추후 확장용 권장 표준 스택으로만 안내합니다):
     - **Windows (PowerShell)**: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
     - **macOS (Terminal)**: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - **Pure-Agent Fallback (사내 보안 정책으로 `uv` 설치 자체가 차단된 PC)**:
     - 대표님께 *"보안 PC 환경에서도 스크립트 실행 없이 에이전트 파일 도구만으로 비서실을 직접 생성할 수 있습니다"*라고 안내하고 Act 2 인터뷰를 정상 진행합니다.
     - Act 3에서 `scripts/provision_desk.py` 대신 에이전트의 기본 파일 읽기·쓰기 도구만으로 상위 안전 폴더(`../<slug>-desk` 또는 안전 `--parent-dir`)에 아래 항목을 순서대로 생성합니다(`executive-desk-template` 원본은 0바이트 유지):
       1) allowlist 런타임 파일: `.gitattributes`, `.gitignore`(+ `.claude/skills`, `.claude/skills/` 추가), **`.env.example` 원본 유지 + 동일 내용으로 `.env` 복제 생성**, `.claude/settings.json`, `.agents/mcp_config.json.example`, `.codex/config.toml.example`, `scripts/sync_desk.py`, `scripts/check_desk.py`, `scripts/hooks/*`
       2) Active Desk 9대 스킬(`.agents/skills/{okf-consume,okf-generate,okf-garden,build-harness,voice-to-decision,contract-labor-guard,inbox-organizer,hire-role,cross-audit}`) 및 `.claude/skills/` 물리 복사
       3) `CLAUDE.md` (`@AGENTS.md\n`) 및 `.desk/mode.json` (`{"gitless": true, "reason": "pure_agent_fallback", "initialized_date": "YYYY-MM-DD"}`)
       4) `.agents/skills/setup-desk/seeds/` 4종(`AGENTS.md`, `README.md`, `00_빠른시작_가이드.html`, `kb/references/company-profile.md`)의 모든 `<PLACEHOLDER>`를 치환해 기록
       5) **정확한 `OKF v0.3` `kb/` 구조**(※ `kb/` 안에는 `.gitkeep`를 두지 않음): `kb/index.md`(`okf_version: "0.3"`, `title`, `description`), `kb/log.md`, `kb/references/{index.md,company-profile.md}`, `kb/tracking/{index.md,YYYY-MM-DD-work-tracking.md}`, `kb/tracks/{index.md,<track-slug>/index.md,<track-slug>/overview.md}`, `kb/decisions/index.md` (각 개념 문서에 `generated: { by: "process:setup-desk", at: "YYYY-MM-DDT00:00:00Z" }` 기록, 미검증 `verified` 생성 금지)
       6) 빈 작업 및 아카이브 폴더 `.gitkeep`: `inbox/.gitkeep`, `workspace/{.gitkeep,contracts/.gitkeep,crm/.gitkeep,operations/.gitkeep}`, `exports/{.gitkeep,briefs/.gitkeep,dashboards/.gitkeep,memos/.gitkeep}`, `archive/{runs/.gitkeep,logs/.gitkeep}`
       7) 체험 샘플 포함 선택 시 텍스트 샘플 3종(`.md`, `.txt`, `.csv`)을 `inbox/체험샘플/`에 복사하고, 바이너리 파일인 `샘플_통화메모_아이폰녹음.m4a`는 파일 탐색기에서 직접 `inbox/체험샘플/`로 복사해 쓰시도록 안내합니다.
       8) 추후 PC에 `uv`가 설치되면 새 비서실 안에서 `uv run --script scripts/sync_desk.py --init`을 한 번 실행해 OS 네이티브 링크로 자동 전환할 수 있음을 함께 안내합니다.
2. **`git` 미설치 `[WARN]` 또는 `node`/`pnpm` 미설치 `[INFO]`인 경우**:
   - 셋업을 멈추지 마세요! `git`이 없어도 **Gitless 로컬 모드**로 모든 기능을 바로 쓸 수 있으며(`winget install --scope user --id Git.Git -e --source winget` 또는 `xcode-select --install`로 추후 추가 가능), `node` · `pnpm` 역시 추후 `build-harness` 형제 프로젝트나 선택형 MCP 확장 시 추가하는 권장 표준 스택(비차단)이므로 곧바로 Act 2로 넘어갑니다.
3. **경로 함정 경고(`double-zip-wrapper` · `temp-or-zip-preview` · `downloads-folder` · `cloud-sync-folder`) 발생 시**:
   - **`.zip` 임시 미리보기(`Temp`)**: 반드시 압축을 영구 로컬 폴더(`Windows: C:\workspace` / `macOS: ~/workspace`)에 먼저 푼 뒤 진행하거나, Act 3에서 `--parent-dir`로 영구 로컬 폴더를 지정하도록 안내합니다.
   - **Windows 2겹 압축 해제(`executive-desk-template-main/executive-desk-template-main`)**: `provision_desk.py`가 바깥 래퍼 폴더를 자동 탈출해 상위 경로에 생성함을 안내합니다.
   - **`Downloads` 또는 `OneDrive`/`iCloud`/`Dropbox`/`Google Drive`**: 로컬 전용 경로(`--parent-dir "C:\workspace"` 또는 `--parent-dir ~/workspace`) 사용을 권장합니다.

---

## Act 2. 경영진 4문항 핵심 인터뷰 (한 턴에 묻고 대기)

사전 진단을 마치면 *"원본 템플릿은 그대로 보존되고 상위 폴더에 대표님 전용 비서실(`../<이름>-desk`)을 새로 만들어 드립니다"*라고 짧게 안내한 뒤, 아래 **4가지만 한 번에 간결하게 여쭤보고 답변을 기다립니다**:

1. **새 비서실 폴더 이름 (`<slug>-desk`)**: 상위 폴더에 만들 영문 소문자 이름 (예: `ceo-desk`, `hanbit-desk` — `ceo`만 말씀하셔도 자동으로 `ceo-desk`로 생성)
2. **호칭 및 회사·조직 한 줄 소개**: 비서실이 불러드릴 호칭과 업종·인원 규모 (예: `박대표 / B2B SaaS · 임직원 25명`)
3. **계약·견적 협상 레드라인**: 절대 양보하기 어려운 조건과 변호사 필수 검토 고액 기준 (예: `선금 최소 30~50%, 검수 후 14~30일 내 현금 지급, 원천 지재권 당사 유보, 5,000만 원 이상 계약은 변호사 필수 검토`)
4. **지금 당장 참모에게 맡길 1순위 현안 & 체험 샘플 포함 여부**: 가장 급한 경영 과제 1건(예: `1분기 용역 계약서 검토 및 영업 파이프라인 정리`)과 첫날 연습용 가상 샘플(`samples/` 4종)을 `inbox/체험샘플/`에 함께 넣어드릴지 여부(`예/아니오`)

*(추가 확인 — Act 1에서 `path_traps`[`downloads-folder` · `cloud-sync-folder` · `temp-or-zip-preview`] 경고가 감지된 경우에만 함께 확인)*:
- "현재 폴더가 `Downloads` / 클라우드 동기화 / 임시 경로 안에 있습니다. 새 비서실을 안전 로컬 경로(`Windows: C:\workspace` / `macOS: ~/workspace`)에 생성해 드릴까요?"

*(여기서 턴을 마치고 사용자의 답변을 기다립니다.)*

---

## Act 3. `../<slug>-desk` 독립 비서실 생성 및 세션 전환 안내

사용자가 4문항에 답하면:

1. **파라미터 정리 및 `scripts/provision_desk.py` 실행**:
   - 3번 답변에서 고액 계약 기준액(`--high-value-krw`, 미언급 시 기본 `50000000`)과 핵심 협상 레드라인 문구(`--redlines`)를 정리합니다.
   - 4번 답변에서 영문 소문자 트랙 슬러그(`--track-slug`, 예: `q1-contracts-and-pipeline`), 제목(`--track-title`), 1줄 요약(`--track-summary`)을 도출하고, 체험 샘플을 원하면 `--with-samples`를 추가합니다.
   - Act 1에서 `Downloads`/클라우드/임시 폴더 경고가 있었고 사용자가 안전 경로에 동의했다면 `--parent-dir "<안전-로컬-경로>"`를 추가하고, `git`이 없는 환경이면 `--gitless`(또는 자동 감지)로 실행합니다.
   - **Codex / 샌드박스 외부 경로 승인 안내**: `../<slug>-desk`는 현재 `executive-desk-template` 폴더 바깥(상위 형제 경로)에 생성됩니다. `Codex CLI`(`workspace-write`) 등 샌드박스 에이전트에서는 워크스페이스 외부 쓰기 승격 승인(`escalated permissions`)을 요청해 실행하십시오. 끝내 샌드박스에 막히면 임의로 템플릿 내부에 만들지 말고 사용자에게 `codex --add-dir ..` 재실행 또는 아래 완성된 1줄 터미널 명령을 안내합니다:
     ```bash
     uv run --script scripts/provision_desk.py \
       --slug "<slug>-desk" \
       --owner "<호칭>" \
       --company "<회사·조직 한 줄 소개>" \
       --redlines "<계약·협상 레드라인>" \
       --high-value-krw 50000000 \
       --track-slug "<트랙-슬러그>" \
       --track-title "<1순위 현안 제목>" \
       --track-summary "<1순위 현안 한 줄 요약>" \
       --with-samples
     ```
2. **원본 팩토리 `0`바이트 불변 확인 (`.zip` 추출 환경 포함)**:
   - 아래 크로스플랫폼 명령으로 `executive-desk-template` 원본이 1바이트도 수정되지 않았는지 확인합니다(macOS 미설치 CLT 팝업 회피 포함):
     ```bash
     PYTHONDONTWRITEBYTECODE=1 uv run --no-project python -c "import pathlib, shutil, subprocess, sys; g=shutil.which('git'); clt=(sys.platform!='darwin' or g!='/usr/bin/git' or subprocess.run(['xcode-select','-p'], capture_output=True).returncode==0); print((subprocess.check_output([g,'status','--short'], text=True).strip() or 'CLEAN (git)') if (pathlib.Path('.git').is_dir() and g and clt) else ('CLEAN (zip-extract, no .env)' if not pathlib.Path('.env').exists() else 'DIRTY'))"
     ```
3. **세션 전환 안내 박스 (`CLI` + `GUI`) 및 맞춤 첫날 프롬프트 3선 제시**:
   - `provision_desk.py` 출력의 **`새 비서실 경로`**(`<생성된-비서실-실제-경로>`, `--parent-dir` 또는 2겹 압축 자동 탈출 반영)를 그대로 사용해 핵심 자산(`00_빠른시작_가이드.html`, `AGENTS.md`, `kb/references/company-profile.md`, 9종 활성 스킬, `archive/`, 선택 시 `inbox/체험샘플/`)을 요약합니다.
   - **현재 `executive-desk-template` 창을 닫고, 새로 만들어진 `<생성된-비서실-실제-경로>` 폴더로 세션을 전환**하도록 아래 CLI 및 GUI 안내를 명확히 제시합니다:
     - **Claude Code**: `cd "<생성된-비서실-실제-경로>" && claude` *(Windows PowerShell: `cd "<생성된-비서실-실제-경로>"; claude`)*
     - **Antigravity**: `agy "<생성된-비서실-실제-경로>"`
     - **Codex**: `cd "<생성된-비서실-실제-경로>" && codex`
     - **VS Code**: `code "<생성된-비서실-실제-경로>"`
     - **GUI 전환**: `Antigravity · VS Code는 상단 File → Open Folder... (파일 → 폴더 열기), Claude · Codex 데스크톱 앱은 폴더 열기/선택 버튼에서 <생성된-비서실-실제-경로> 선택`
   - 새 비서실을 연 직후 바로 붙여넣어 실행할 수 있는 **대표님 업종·1순위 현안 맞춤형 첫날 프롬프트 3가지**(① 통화·회의 녹음 정리, ② 계약서 레드라인 사전 점검, ③ 영업 원장 정리 & 단일 로컬 HTML 대시보드)와 함께 **3단계 확장 안내**(① 내부 반복 업무는 `hire-role` `role-*` 채용 → ② 독립 실행 프로젝트는 `build-harness` 형제 폴더 `../<slug>` 분리 → ③ 24시간 웹·전사 DB·ERP 자동화 등 로컬 경계를 넘는 과업은 `exports/briefs/YYYY-MM-DD-ax-transition-brief.md` 초안 작성)를 짧게 안내하며 온보딩을 마칩니다.
