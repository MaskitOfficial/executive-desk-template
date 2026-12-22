# `MaskitOfficial/executive-desk-template` (`v1.1.0`)

**경영진 세미나 · 단기 워크샵 전용 — 데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`) 로컬 AI 수석 참모(Executive Chief of Staff) 표준 템플릿**

`executive-desk-template` v1.1.0은 대표 · 임원 · 조직장이 별도 서버 구축이나 복잡한 초기 환경 설정 없이(`uv`만으로 3분 기동 · 추후 `git`/`node`/`pnpm` 점진 확장) 내 PC 폴더에서 바로 실무 효용을 체감할 수 있는 **로컬 불변 팩토리 스타터 템플릿(`Apache License 2.0`)**입니다. **`Antigravity` · `OpenAI Codex` · `Claude Code`** 3대 에이전트와 **`Windows 10/11` · `macOS`** 양대 OS의 100% 공식 표준 하네스를 따르며, 공식 **`OKF v0.3`** 지식함 3종(`okf-consume` · `okf-generate` · `okf-garden`)과 **`build-harness`**를 기본 내장해 추후 실무자 워크샵이나 전사 AX 도입 시 축적된 `kb/`와 `.agents/skills/`를 **변환 없이 100% 그대로 승계**할 수 있습니다.

> 공개 AX 실무 웹 핸드북 『AI에게 일 맡기는 법』: **https://ax.maskit.co.kr/handbook/**  
> 실무자 장기 내재화 워크샵 템플릿: **https://github.com/MaskitOfficial/workshop-desk-template**  
> 기업 AX 컨설팅 · 임직원 교육 문의: **https://maskit.co.kr**

---

## 1. 3분 Zero-CLI 퀵스타트 (`Windows 10/11` & `macOS`)

> **3분 기동에는 `uv` 1줄 설치만으로 충분합니다.** `git`이 없는 순정 노트북(`.zip` 다운로드)에서도 자동으로 **Gitless 로컬 모드**로 폴백하여 중단 없이 비서실을 생성하며, 추후 Git 세이브포인트·`build-harness` 형제 프로젝트·선택형 MCP로 확장할 때는 공용 4종 표준 스택(`git` · `uv` · `node` · `pnpm`)을 단계적으로 추가할 수 있습니다.

### 방법 A. 비개발자 권장 (`.zip` 다운로드 · 터미널 명령 0줄)

1. 이 저장소에서 **Code → Download ZIP**으로 내려받은 뒤, **`C:\workspace`**(Windows) 또는 **`~/workspace`**(macOS) 같은 로컬 전용 폴더에 **압축을 완전히 풉니다.**
   - *주의*: `Downloads` 폴더, 압축 미리보기 임시 폴더(`Temp`), 또는 `OneDrive` · `iCloud` · `Dropbox` · `Google Drive` 동기화 폴더 안에는 두지 마세요.
   - Windows `[모두 압축 풀기]`로 2겹 폴더(`executive-desk-template-main\executive-desk-template-main`)가 생겼다면 **`AGENTS.md`와 `00_3분만에_시작하는_법.html`이 보이는 진짜 안쪽 폴더**를 엽니다.
2. 폴더 안의 **`00_3분만에_시작하는_법.html`**을 더블클릭해 브라우저로 엽니다(외부 서버·CDN 전송 0% 단일 로컬 HTML — 현재 경로의 이중 압축 · `Downloads` · `OneDrive` 함정을 자동 진단하고 `[현재 폴더 정확한 경로 복사]` 버튼과 첫날 프롬프트를 제공합니다).
3. 선호하는 AI 에이전트(`Antigravity` · `Claude Code` · `Codex`)에서 **진짜 안쪽 폴더**를 연 뒤(`File → Open Folder...`), 채팅창에 **`안녕`** 두 글자만 입력합니다.
4. 4가지 짧은 질문(폴더 이름, 회사·조직 개요, 계약 협상 레드라인, 1순위 현안)에 답하면 상위 폴더에 나만의 독립 비서실 **`../<이름>-desk`**가 자동 생성됩니다.
5. 안내에 따라 현재 템플릿 창을 닫고, 새로 만들어진 **`../<이름>-desk`** 폴더를 새로 열어 바로 업무를 시작합니다.

### 방법 B. 터미널 `git clone` 시작 (개발자 · 파워유저)

**1단 필수 런타임 `uv` 1줄 설치 (3분 기동 · 관리자 권한 불필요) & 2단 권장 표준 스택 (`git · node · pnpm`)**
```powershell
# Windows 10/11 (PowerShell — 비관리자 사용자 범위 지원)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# (권장 · 세이브포인트/build-harness/MCP 확장 시)
# winget install --scope user --id Git.Git -e --source winget
# winget install --scope user --id OpenJS.NodeJS.LTS -e --source winget
# powershell -ExecutionPolicy ByPass -c "irm https://get.pnpm.io/install.ps1 | iex"
```
```bash
# macOS (Terminal)
curl -LsSf https://astral.sh/uv/install.sh | sh
# (권장 · 세이브포인트/build-harness/MCP 확장 시)
# xcode-select --install   # 또는 brew install git
# brew install node pnpm   # 또는 curl -fsSL https://get.pnpm.io/install.sh | sh -
```

**로컬 전용 폴더에 복제 및 비서실 기동**
```bash
# Windows (PowerShell): mkdir C:\workspace -Force; cd C:\workspace
# macOS (Terminal):     mkdir -p ~/workspace && cd ~/workspace

git clone https://github.com/MaskitOfficial/executive-desk-template.git
cd executive-desk-template

# 에이전트 실행 (셋 중 선호하는 도구 선택)
# Antigravity : agy .
# Claude Code : claude
# Codex       : codex --add-dir ..   # 상위 폴더(../<이름>-desk) 생성을 위해 --add-dir .. 권장
```
에이전트 채팅창에 `"안녕"`을 입력하면 3-Act 온보딩이 시작됩니다.

---

## 2. 2계층 아키텍처: 불변 팩토리 → 형제 비서실 (`../<slug>-desk`)

```text
workspace/
├── executive-desk-template/      # [불변 팩토리] 읽기 전용 원본 템플릿 (심볼릭 링크 0건, 온보딩 중 0바이트 변경)
└── ceo-desk/                     # [내 전용 비서실] setup-desk(provision_desk.py)가 생성한 독립 작업장
    ├── 00_빠른시작_가이드.html    # 내 비서실 맞춤 프롬프트 1클릭 치트시트 (외부 전송 0% 단일 로컬 HTML)
    ├── AGENTS.md ↔ CLAUDE.md     # 경영진 수석 참모 헌장 (OS 네이티브 링크 + Auto-Heal)
    ├── .agents/skills/ ↔ .claude/skills  # 내장 9종 스킬(OKF v0.3 3종 + build-harness + 5대 참모) + 동적 role-*
    ├── inbox/                    # 서류 · 통화녹음 드래그앤드롭 투입구 (Git 제외)
    ├── workspace/                # contracts/ · crm/ · operations/ 민감 실무 작업실 (Git 제외)
    ├── kb/                       # 정식 OKF v0.3 경영 기억장부 (references/company-profile.md 단일 정본)
    ├── archive/                  # Layer 2 아카이브 (runs/ 완료 작업물 · logs/ 순환 로그 보관)
    └── exports/                  # briefs/(변호사·노무사·AX전환) · dashboards/(로컬 HTML) · memos/(지시문·메일)
```

| 구분 | `executive-desk-template` (Factory Mode) | `../<slug>-desk` (Active Executive Desk) |
| :--- | :--- | :--- |
| **역할** | 비서실을 찍어내는 **불변 템플릿 원본** (온보딩 전후 변경 `0`건) | 매일 의사결정 · 계약 점검 · 원장 관리를 누적하는 **내 전용 비서실** |
| **Git · Gitless** | `.git` 있는 복제본과 `.zip` 압축 해제본 모두 지원 | `git` 보유 시 `git init -b main` + 4종 POSIX 훅 장착 / 미설치 시 **Gitless 모드(`.desk/mode.json`)** 자동 완주 |
| **`.claude/skills`** | `.agents/skills/`의 바이트 동일 **물리 미러** (`0` 심볼릭 링크 · 10종 스킬) | **OS 네이티브 라이브 링크** (macOS 심볼릭 링크 / Windows NTFS Junction · 9종 활성 + `role-*` 즉시 반영) |
| **`CLAUDE.md`** | 일반 파일 `@AGENTS.md\n` (정확히 `11`바이트, `0` 심볼릭 링크) | **OS 네이티브 라이브 링크** (macOS 심볼릭 링크 / Windows NTFS Hardlink + SHA-256 롤백 보호 & Auto-Heal) |

---

## 3. 내장 5대 경영 참모 + 정식 `OKF v0.3` 3종 코어 + `build-harness` (활성 9종)

모든 스킬은 국제 표준 `Agent Skills` (`.agents/skills/<name>/SKILL.md`, `name == 폴더명`)로 작성되었으며, 표준 `uv run --script` 런타임으로 실행되고 **데이터 외부 전송 `0%` (`R-E1`)** 안전선을 준수합니다.

| 스킬 (`name`) | 역할 및 핵심 실무 기능 | 주요 산출물 |
| :--- | :--- | :--- |
| **`voice-to-decision`** | 외부 API 키 없이 Apple 음성메모 `.m4a`(ISO BMFF `tsrp` 대본 아톰 직접 파싱) 및 녹취록 `.txt`/`.md`/`.srt`/`.vtt`를 분석해 확정 결정 · 지시문 · 미결 항목으로 분리 | `kb/decisions/` (ADR 초안)<br>`exports/memos/` (지시문)<br>`kb/tracking/` (확인 대기) |
| **`contract-labor-guard`** | `kb/references/company-profile.md` 협상 레드라인 기준으로 용역 · 공급 · NDA **10대 독소조항** 및 **노무 3.3% 원천징수 · 근로자성 징후** 사전 점검. 고위험 Red-Line 감지 시 `STOP_ESCALATE` | `exports/briefs/` (변호사·노무사 상담 브리프)<br>`exports/memos/` (수정 협의 메일 초안) |
| **`inbox-organizer`** | `inbox/` 투입 서류 정리, UTF-8 BOM `.csv` **Primary-Key Upsert**(중복 집계 `0`건 · 무손실 컬럼 확장 · Excel 잠금 안전 처리) 및 `[행 수 · 확정/미서명 분리 · 부가세 10%]` 검산 통과 단일 로컬 HTML 대시보드 생성 | `workspace/crm/*.csv`<br>`exports/dashboards/*.html` |
| **`hire-role`** | 기존 회사 자료 폴더를 **100% 읽기 전용**으로 스캔(`.csv`/`.xlsx`/`.docx`/`.hwpx` 구조 요약, 원본 `0`바이트 불변)하고 합의된 4요소 업무매뉴얼을 표준 `.agents/skills/role-<slug>/` 스킬로 즉시 채용 | `.agents/skills/role-*/SKILL.md`<br>`kb/references/company-profile.md` 로스터 갱신 |
| **`cross-audit`** | 결정론 감사(하네스 · 데이터 외부 전송 `0%` · 시크릿/주민번호 · 면책 배너 · 부가세 검산 · `OKF v0.3` 검증) + 3대 에이전트 **빌트인 읽기 전용 서브에이전트** 의미 교차 검증 | 독립 감사 리포트<br>(`MISSING_WORKLOG` 같은 독소 차단 없음) |
| **`okf-consume`**<br>**`okf-generate`**<br>**`okf-garden`** | 공식 **`OKF v0.3`** 지식함 3종: 신뢰 등급·최신성 조회(`scan.py`), 생성·개정·엄격 검증(`validate.py kb --strict`), 4축 건강 감사·역링크 추적·`archive/` 퇴역(`audit_okf.py`, `move_okf.py`) | `kb/{tracking,tracks,decisions,references}/`<br>`archive/{runs,logs}/` |
| **`build-harness`** | 비서실 내부 범위를 넘는 전용 실행 워크스페이스(`../<slug>`)를 **Tri-Agent × Cross-OS** 표준 하네스로 진단·배선·검증(`verify_harness.py`) | 형제 프로젝트 `../<slug>` 표준 하네스 |

---

## 4. 데이터 외부 전송 `0%` (`R-E1`) · 보안 · 개인정보 · 법무/노무 안전선

1. **데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`, `R-E1`) & 3단계 확장 사다리**:
   - 원격 텔레메트리, 자동 버전 체크, 원격 서버 API 호출, HTML 외부 CDN/웹폰트 로딩이 **단 한 줄도 없습니다.**
   - `scripts/check_desk.py` 단일 정본(`SSoT`, `cross-audit`에서 직접 재사용)이 실수 유출 방지(`Accidental Leak Guard`) 기준으로 모든 `.py`의 직접 네트워크 모듈(`urllib.request`, `http.client`, `http.cookiejar`, `urlopen`, `socket`, `requests`, `httpx`, `aiohttp` 등 — 순수 URL 문자열 파싱 `urllib.parse`만 정확 예외), `subprocess`/`os` 및 셸의 `curl`/`wget`·인라인 `node -e fetch` 호출(일반 `npm`/`pnpm`/`npx`/`node`는 허용), PEP 723 `.py.lock` 무결성, `.html`/`.css`/`.js` 외부 CDN·`fetch` 요청을 정적 차단합니다.
   - **3단계 확장 사다리**: ① 비서실 내부 반복 직무는 **`hire-role`**(`role-*`) → ② 전용 실행 폴더/프로젝트 분리는 **`build-harness`**(`../<slug>`) → ③ 24시간 웹·결제 서비스·전사 공용 DB·ERP 실시간 자동화 등 로컬 경계를 넘는 과업은 외부 전송 없이 로컬에 **`exports/briefs/YYYY-MM-DD-ax-transition-brief.md`** 요구사항 정의서 초안만 작성합니다.
2. **보안 이중 잠금 (`Credential Dual Lock`) & `개인정보보호법 제28조의8`**:
   - `.claude/settings.json`의 20-rule `permissions.deny`가 `.env` · `.env.local` · `.dev.vars` · `*.pem` · `*.key` · `*.p12` · `*.pfx` 열람·편집을 물리 차단하고(`.env.example`은 열람 가능), `pre-commit` 및 `check_desk.py`가 API 토큰 · `.env` 비밀값 · 주민등록번호를 전수 차단합니다.
   - 해외 상용 AI 모델 전송 시 `개인정보보호법 제28조의8(개인정보의 국외 이전)` 회피를 위해 불필요한 개인정보 열과 결합 재식별 열은 투입 전 **사전 열 삭제(`Drop`)**를 원칙으로 합니다.
3. **변호사법 · 공인노무사법 · 세무사법 준수 안전선**:
   - 모든 계약 · 노무 · 세무 사전 점검 산출물은 **`⚠️ [AI 사전 점검 고지]`** 면책 배너를 의무 포함하며, 법률·노무·세무 최종 자문이 아닌 **경영진 사전 점검 체크리스트**로만 활용합니다.
   - 소송 · 내용증명 · 주주간계약(`SHA`)/투자/M&A · 해고/징계/임금체불/근로자성 분쟁 · 회사 설정 기준액 초과 고액 계약 등 고위험 Red-Line 감지 시 AI가 자체 결론을 내리지 않고 즉시 **`STOP_ESCALATE`**로 전환해 전문가에게 전달할 사실관계·질문지 브리프(`exports/briefs/`)를 작성합니다.

---

## 5. `STAGE 02 / STAGE 03` 확장 로드맵 (100% 무변환 승계)

경영진 세미나에서 구축한 `../<slug>-desk`는 공식 `OKF v0.3` 지식 포맷과 `Agent Skills` 국제 표준을 그대로 사용하므로, 향후 조직 전체로 AX를 확장할 때 **기존 자산 변환 비용이 `0`**입니다.

- **`STAGE 01 · 경영진 개인 AI 비서실 자립`** *(현재 템플릿)*: 데이터 외부 전송 `0%` 로컬 환경에서 의사결정·계약 사전점검·영업 원장 대시보드·맞춤 직무 채용을 1인 경영진 수준에서 즉각 내재화합니다.
- **`STAGE 02 · 임직원 실무 워크샵 & 선택형 MCP 확장`**: 팀별 실무자 내재화가 필요해지면 [`MaskitOfficial/workshop-desk-template`](https://github.com/MaskitOfficial/workshop-desk-template)과 공개 교본 [『AI에게 일 맡기는 법』](https://ax.maskit.co.kr/handbook/) 기반으로 부서별 Agentic Workspace, 자동 검증 게이트, 선택형 사내 도구 MCP(`.env` 기반)를 확장합니다.
- **`STAGE 03 · Multi-Workspace 본부 지휘 및 전사 AX 시스템 전환`**: 경영진 비서실을 **본부(`HQ: What & Why`)**로 두고 `build-harness`로 부서·제품·데이터별 **전문 워크스페이스(`../<slug>`, `How`)**를 연결하거나, 로컬 경계를 넘는 전사 시스템 전환 시 `exports/briefs/`에 축적된 요구사항 브리프를 토대로 [마스킷(Maskit)](https://maskit.co.kr)과 전사 AX 구축을 연계할 수 있습니다.

---

## 6. 점검 명령어 치트시트 & 라이선스

```bash
# 1. Act 1 읽기 전용 사전 진단 (런타임 · 이중 압축/Downloads/클라우드 경로 · R-E1 점검)
uv run --script scripts/check_desk.py --preflight

# 2. 템플릿 전체 건강 · 표준 하네스 · 보안 · R-E1 · OKF v0.3 자가 진단
uv run --script scripts/check_desk.py

# 3. 템플릿 유지보수 시 스킬 물리 미러 동기화 및 검증
uv run --script scripts/sync_desk.py
uv run --script scripts/sync_desk.py --check-only

# 4. 지식함(kb/) OKF v0.3 엄격 검증 및 4축 건강 감사
uv run --script .agents/skills/okf-generate/scripts/validate.py kb --strict
uv run --script .agents/skills/okf-garden/scripts/audit_okf.py kb --strict --json
```

### 라이선스 (`License`)

`executive-desk-template`은 [`Apache License 2.0`](./LICENSE) (`Copyright 2026 Maskit Inc.`) 라이선스 하에 배포됩니다. Apache License 2.0 제6조(`Section 6. Trademarks`)에 따라, 출처 표시에 필요한 통상적이고 합리적인 범위를 넘어 `Maskit` / `마스킷` 상호·상표·로고에 대한 사용 권한은 부여되지 않습니다.
