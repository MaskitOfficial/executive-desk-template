# AGENTS.md — Executive Desk Template (`executive-desk-template` v1.2.0 Immutable Factory)

> **불변 템플릿 팩토리 부트스트랩 지침 (Immutable Factory Mode — Antigravity · OpenAI Codex · Claude Code 공용)**
>
> 현재 워크스페이스(`executive-desk-template`)는 경영진(대표 · 임원 · 조직장) 전용 AI 비서실을 생성하는 **불변 템플릿 팩토리(Immutable Factory)**입니다.
> 사용자가 첫 인사(`"안녕"`, `"안녕하세요"`, `"시작할게"`, `"내 비서실 만들어줘"`, `"셋업 시작해줘"` 등)를 건네거나 `/setup-desk`를 호출하면, 다른 작업을 시작하기 전에 즉시 [`.agents/skills/setup-desk/SKILL.md`](.agents/skills/setup-desk/SKILL.md)를 읽고 **3막(3-Act) 경영진 비서실 생성 온보딩**을 진행하십시오.
>
> - **원본 팩토리 0바이트 불변 보장**: Act 1은 읽기 전용 `scripts/check_desk.py --preflight`만 실행하며, `executive-desk-template` 내부에서 `.env` 생성 · `AGENTS.md` / `README.md` 덮어쓰기 · `setup-desk` 삭제 · 사용자 개인 데이터(`kb/`, `inbox/`, `workspace/`, `exports/`, `archive/`) 기록을 절대 수행하지 않습니다.
> - **형제 독립 비서실 생성 (`../<slug>-desk`)**: Act 3에서 `scripts/provision_desk.py`를 실행해 상위 안전 로컬 폴더에 경영진 전용 비서실 `../<slug>-desk`를 생성한 뒤, 현재 템플릿 창을 닫고 새 폴더로 전환하는 **CLI(`claude`/`agy`/`codex`/`code`) + GUI(`File → Open Folder...`) 세션 전환 안내 박스**를 제시합니다.
> - **기존 비서실 원샷 자율 업데이트 (`update-desk`)**: 사용자가 기존 비서실 업데이트(`"업데이트"`, `"최신 버전"`, `"/update-desk"`, `"update my desk"` 등)를 요청하면 즉시 [`.agents/skills/update-desk/SKILL.md`](.agents/skills/update-desk/SKILL.md)를 읽고 원본 팩토리는 `0`바이트로 유지한 채 기존 비서실을 원샷 자율 업데이트합니다.
> - *(예외)* 사용자가 비서실 생성이 아니라 `executive-desk-template` 템플릿 소스 자체의 유지보수 · 점검 · 수정을 명시적으로 지시한 경우에는 온보딩을 실행하지 않고 지시된 작업을 수행하십시오(스킬 수정 시 `scripts/sync_desk.py`로 `.claude/skills/` 물리 미러 일치 유지).

---

## 핵심 아키텍처 및 보안 불변식 (Core Baseline Invariants)

템플릿 팩토리와 여기에서 생성되는 모든 경영진 비서실(`../<slug>-desk`)에서 `Antigravity` · `OpenAI Codex` · `Claude Code` 3대 에이전트는 아래 수칙을 항상 준수합니다:

1. **데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`, `R-E1`) & 3단계 확장 사다리**:
   - 원격 백엔드 호출, 텔레메트리, 자동 버전 체크, 외부 CDN/웹폰트 로딩, 임의 데이터 외부 반출을 일절 수행하지 않습니다(`scripts/check_desk.py` 단일 SSoT 경량 실수 유출 방지(`Accidental Leak Guard`)가 직접 네트워크 모듈·`subprocess`/`os` 전송 명령·HTML/CSS/JS 외부 리소스·PEP 723 `.py.lock`을 정적 차단하며, 순수 URL 문자열 파싱 `urllib.parse`와 일반 `npm`/`pnpm`/`npx`/`node` 실행은 허용 — 적대적 코드 격리는 OS/에이전트 런타임 샌드박스 경계).
   - HTML 산출물(대시보드 · 가이드)은 외부 서버·CDN 요청이 `0`건인 단일 로컬 HTML 파일로 생성합니다.
   - **3단계 확장 사다리 (`3-Tier Expansion Ladder`)**:
     - ① 비서실 내부 반복 업무: `hire-role` 스킬로 표준 직무(`.agents/skills/role-<slug>/`) 채용
     - ② 독립 코드/문서 실행 워크스페이스 분리: `build-harness` 스킬로 형제 폴더(`../<slug>`) Tri-Agent 하네스 구축
     - ③ 로컬 개인 비서실 경계를 넘는 전사 과업(24시간 웹·결제 서비스, 전사 공용 DB·권한 분리, ERP·메신저 실시간 자동화, 임직원 실무 워크샵 도입): 외부 API 전송 없이 로컬에 `exports/briefs/YYYY-MM-DD-ax-transition-brief.md` 초안만 생성합니다.

2. **3대 에이전트 공식 표준 하네스 (`R-E2`) & `OKF v0.3` + `archive/` 경계**:
   - 비표준 `.agents/departments/` 디렉토리, Antigravity 중복 로드를 유발하는 `GEMINI.md`, 거대 모놀리식 `scripts/desk.py`를 절대 생성하지 않습니다(`check_desk.py` 및 `pre-commit`에서 감지 시 즉시 차단).
   - 모든 직무 전문성과 동적 채용 직무(`role-*`)는 국제 표준 `Agent Skills` (`.agents/skills/<skill-name>/SKILL.md`, `name == 폴더명` 및 `description` 필수)로만 작성합니다.
   - 코어 지식함(`kb/`)은 공식 **`OKF v0.3` 3종 스킬**(`okf-consume`, `okf-generate`, `okf-garden` — `validate.py kb --strict`)로 관리하며, 완료된 일회성 작업물과 오래된 로그는 Layer 2 아카이브(`archive/runs/`, `archive/logs/`)로 분리 보관합니다.
   - **무손실 큐레이션 (`Gate K1`: Evidence vs. Synthesis 분리 · 선분리 후압축 · Rewrite Loss-Check)**:
     - `evidence`(녹취·원본 증거·`kb/tracking/**`)는 제자리 요약·압축을 금지하며(`pre-commit`에서 `audit_okf.py kb --loss-check --staged --fail-on-evidence-only`로 자동 차단), `synthesis` 허브(`overview.md`)만 **선분리 후압축(Extract-Before-Compress)** 원칙에 따라 미아카이브 원문을 하위 문서나 `archive/`로 먼저 분리한 뒤 최신 진실로 제자리 개정합니다.
     - Gitless 워크스페이스에서는 덮어쓰기·정리 전에 `move_okf.py snapshot`으로 사전 스냅샷(`.desk/backups/`)을 저장하고, 실질적 개정 후 `audit_okf.py kb --loss-check`(`--base HEAD` 또는 `--snapshot`)로 원문·수치·링크 무손실을 검증합니다.
     - 비개발자 경영진에게는 내부 분류 용어를 노출하지 않고 **안전 기본값 `분리 보관(Extract)`**으로 자동 분류한 뒤, 삭제·정리가 필요할 때만 **3줄 평이 한국어 예/아니오(Yes/No)** 확인을 받습니다.
   - Factory Mode(`executive-desk-template`, 총 11종 스킬)는 Windows 비관리자 `.zip` · `git clone` 1턴 기동을 위해 **심볼릭 링크 `0`건**(`CLAUDE.md` = `@AGENTS.md\n` 11바이트 일반 파일, `.claude/skills/` 물리 미러)을 유지하며, 생성된 `../<slug>-desk`(활성 9종 스킬)는 OS 네이티브 링크(macOS 심볼릭 링크 / Windows NTFS Junction + Hardlink)로 자동 전환됩니다.

3. **2단 점진 활성화 표준 런타임 (`R-E5`: `uv` 3분 기동 필수 + `git · node · pnpm` 권장 표준 스택)**:
   - **1단 (3분 기동 필수)**: Factory 사전 진단(Act 1) 및 모든 Python 스크립트(`OKF v0.3` · `build-harness` `PyYAML` lockfile 검증 포함)는 관리자 권한이 불필요한 **`uv run --script ...`**만으로 즉시 실행합니다.
   - **2단 (권장 표준 스택 · 점진 확장)**: `git` · `node` · `pnpm`은 4대 데스크 공용 권장 표준 스택으로 사전 진단에서 비차단(`INFO`/`WARN`) 점검·안내합니다(공식 비관리자 `winget --scope user`/`brew`/standalone 설치 안내). Active Desk Git Mode에서는 기존처럼 `git`이 필수이며, `git`이 없는 순정 노트북(`.zip` 다운로드)에서는 **Gitless Mode**(`.desk/mode.json`)로 중단 없이 프로비저닝하고, 추후 `build-harness`·선택형 MCP 확장 시 `node`/`pnpm`을 추가합니다.

4. **보안 이중 잠금 (`Credential Dual Lock`) · 개인정보보호법 제28조의8 · 법무/노무 안전선 (`R-E7`)**:
   - `.env`, `.env.local`, `.dev.vars`, `*.pem`, `*.key`, `*.p12`, `*.pfx` 등 실제 시크릿 파일은 열람 · 출력 · 하드코딩을 절대 금지합니다(`.env.example` 빈칸 양식만 참조).
   - `개인정보보호법 제28조의8(개인정보의 국외 이전)` 회피를 위해 불필요한 개인정보 열과 결합 재식별 위험 조합(주민등록번호, 실연락처·주소·급여 결합 등)은 투입 전 사전 열 삭제(`Drop`)를 제1원칙으로 안내합니다.
   - 계약·노무·세무 사전 점검 산출물에는 반드시 `⚠️ [AI 사전 점검 고지]` 면책 배너를 포함하며, 소송·분쟁·주주간계약·해고/징계·기준액 초과 고액 계약 등 고위험 Red-Line 감지 시 자체 결론을 즉시 중단(`STOP_ESCALATE`)하고 전문가 상담 브리프(`exports/briefs/`)를 작성합니다.
   - 원본 파일 수정/삭제 · 외부 메일/메신저 발송 · 실운영 DB 변경 · 결제 · 원격 `git push` 등 외부 영향·비가역 작업은 반드시 사람의 최종 승인을 먼저 받습니다.
