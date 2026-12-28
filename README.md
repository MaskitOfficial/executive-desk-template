# `MaskitOfficial/executive-desk-template` (`v1.2.0`)

**대표 · 임원 · 조직장을 위한 내 PC 전용 AI 비서실 입문 템플릿 (데이터 외부 전송 0%)**

`executive-desk-template` v1.2.0은 대표 · 임원 · 조직장이 별도의 서버를 구축하거나 복잡한 개발 지식을 배우지 않아도, 내 PC 폴더 하나에서 바로 업무를 맡기고 결과를 받아볼 수 있는 **경영진 전용 AI 비서실 시작 템플릿**입니다. **`Antigravity` · `Claude Code` · `OpenAI Codex`** 3대 AI 에이전트와 **`Windows 10/11` · `macOS`** 양대 운영체제를 모두 지원합니다. 통화 · 회의 녹음 정리, 계약서 독소조항과 외주·노무 리스크 사전 점검, 영업 현황 대시보드 제작, 우리 회사 맞춤 AI 직무 채용까지 내 PC 안에서 안전하게 처리하며, 추후 실무자 워크샵이나 전사 AX 도입 단계로 확장할 때도 그동안 쌓아 둔 경영 기록과 업무 매뉴얼을 **변환 없이 100% 그대로 승계**할 수 있습니다.

> 공개 AX 실무 웹 핸드북 『AI에게 일 맡기는 법』: **https://ax.maskit.co.kr/handbook/**  
> 실무자 장기 내재화 워크샵 템플릿: **https://github.com/MaskitOfficial/workshop-desk-template**  
> 기업 AX 컨설팅 · 임직원 교육 문의: **https://maskit.co.kr**

---

## 목차

1. [경영진 AI 비서실이 바로 해주는 5가지 일](#1-경영진-ai-비서실이-바로-해주는-5가지-일)
2. [**3분 시작하기**](#2-3분-시작하기) — 처음 시작하시는 분 (비개발 경영진 복붙 1번)
3. [**기존 비서실 업데이트**](#3-기존-비서실-업데이트) — 이미 비서실을 쓰고 계신 분 (복붙 1번)
4. [첫날 바로 써보는 지시문 5선](#4-첫날-바로-써보는-지시문-5선)
5. [왜 안심하고 쓸 수 있나요?](#5-왜-안심하고-쓸-수-있나요) — 데이터 외부 전송 0%, 보안, 개인정보, 법무 안전선
6. [내 비서실 폴더 이해하기와 3단계 성장 사다리](#6-내-비서실-폴더-이해하기와-3단계-성장-사다리)
7. [자주 묻는 질문 (FAQ)](#7-자주-묻는-질문-faq)
8. [IT 보안 담당자 참고 및 라이선스](#8-it-보안-담당자-참고-및-라이선스)

---

## 1. 경영진 AI 비서실이 바로 해주는 5가지 일

비서실을 만들면 대표 · 임원 업무에 바로 투입할 수 있는 **내장 5대 경영 참모**가 기본 장착됩니다.

| 내장 참모 (스킬명) | 비서실이 대신해 주는 일 | 만들어지는 결과물 |
| :--- | :--- | :--- |
| **통화 · 회의 녹음 정리**<br>(`voice-to-decision`) | 별도 유료 API 키 없이 **아이폰 음성메모(`.m4a`)와 회의 녹취록(`.txt`, `.md`, `.srt`, `.vtt`)을 내 PC에서 바로 분석**해 확정된 의사결정, 담당자 전달용 지시문, 대표가 직접 확인할 미결 항목으로 깔끔하게 나눠 정리합니다. | `kb/decisions/` (의사결정 기록)<br>`exports/memos/` (지시문 초안)<br>`kb/tracking/` (대표 확인 대기) |
| **계약서 독소조항 & 노무 점검**<br>(`contract-labor-guard`) | 미리 입력한 우리 회사 협상 레드라인(`kb/references/company-profile.md`) 기준으로 용역 · 공급 · 비밀유지계약서(NDA) **10대 독소조항**과 **프리랜서 3.3% 원천징수 · 근로자성 위험**을 사전 점검합니다. 거래처 수정 요청 메일 초안을 작성해 주고, 고액 계약 · 소송 · 해고 등 고위험 사안은 AI가 결론 내리지 않고 즉시 중단(`STOP_ESCALATE`)한 뒤 전문가 상담 브리프를 작성합니다. | `exports/briefs/` (변호사·노무사 상담 브리프)<br>`exports/memos/` (거래처 수정 요청 메일 초안) |
| **서류함 정리 & 영업 대시보드**<br>(`inbox-organizer`) | 서류 투입구(`inbox/`)에 쌓인 견적서 · 계약 내역 · 영업 표를 한글 엑셀 호환 기준 원장(`workspace/crm/*.csv`)에 **중복 없이 자동으로 병합 · 갱신**합니다. 계약이 확정된 매출과 아직 서명 전인 예상 파이프라인을 엄격히 분리하고 부가세 10%와 건수 합계까지 자동 검산한 뒤, 인터넷 없이 브라우저에서 바로 열리는 1장짜리 로컬 HTML 경영 대시보드를 만들어 줍니다. | `workspace/crm/*.csv` (기준 원장)<br>`exports/dashboards/*.html` (단일 로컬 HTML 대시보드) |
| **우리 회사 맞춤 AI 직무 채용**<br>(`hire-role`) | 회계 · 인사 · CS · 영업 등 기존 회사 자료가 들어 있는 폴더를 **원본 0바이트 수정 없는 100% 읽기 전용**으로 살펴본 뒤(`.csv`, `.xlsx`, `.docx`, `.hwpx` 양식 구조 파악), 대표님과 합의한 4요소 업무매뉴얼을 갖춘 새 맞춤 AI 직무(`.agents/skills/role-<직무명>/`)를 즉시 추가합니다. | `.agents/skills/role-*/SKILL.md`<br>`kb/references/company-profile.md` (참모 목록 자동 갱신) |
| **비서실 자체 교차 감사**<br>(`cross-audit`) | 시크릿 · 주민등록번호 같은 민감 정보 노출 여부, 부가세 10% 계산 오류, 법무·노무 고지 배너 누락, 폴더 설정 이상을 자동 점검하고, 별도의 독립 읽기 전용 검토 에이전트가 우리 회사 협상 기준 이탈 여부를 한 번 더 교차 확인합니다. | 독립 교차 감사 리포트 |

이 밖에도 비서실에는 두 가지 기본 토대가 함께 포함되어 총 9종의 활성 기능이 조화롭게 작동합니다.

- **내장 경영 기억장부 관리 3종 (`OKF v0.3`: `okf-consume` · `okf-generate` · `okf-garden`)**: 회사 프로필 · 협상 기준 · 의사결정 · 핵심 현안을 표준 지식함(`kb/`)에 체계적으로 저장 · 조회 · 검증하고, 끝난 작업물과 오래된 로그는 `archive/`로 분리 보관해 원문 유실 없이 기억장부를 건강하게 유지합니다.
- **전용 프로젝트 작업장 확장 (`build-harness`)**: 비서실 안에 두기 큰 별도 업무나 개발 프로젝트가 생기면 옆 폴더(`../<프로젝트명>`)에 같은 보안 · 3대 에이전트 호환 기준을 갖춘 전용 작업장을 만들어 연결해 줍니다.

---

## 2. 3분 시작하기

> **처음 3분 시작에는 터미널 명령을 외울 필요가 없습니다.** `git`이 설치되어 있지 않은 일반 사무용 노트북(`.zip` 다운로드)에서도 자동으로 **Gitless 로컬 모드**로 끝까지 진행됩니다.

### 1단계: 내 비서실 만들기

#### 방법 A: 비개발 경영진 원샷 시작 — 에이전트에게 전부 맡기기 (추천)

- **사전 준비**: `OneDrive` · `iCloud` · `Dropbox` 밖의 빈 로컬 폴더(예: `~/workspace` 또는 `C:\work`)를 만들어 에이전트(`Antigravity` · `Claude Code` · `OpenAI Codex`)에서 엽니다.
- **승인 안내**: `uv` 미설치 시 확인 팝업이나 폴더 접근 승인 요청이 뜨면 1회 확인/허용 클릭만 필요합니다 (`git` 설치나 GitHub 로그인 불필요).

아래 프롬프트를 그대로 복사해 에이전트 채팅창에 붙여넣으세요.

```text
나는 비개발 경영진이라 터미널 명령어가 낯설어. 현재 열려 있는 이 폴더 안에서 아래 순서대로 AI 비서실 초기 준비를 대신 진행해 줘.
1. 내 PC 운영체제(macOS/Windows)와 현재 폴더가 클라우드 동기화 폴더 밖의 안전한 로컬 경로인지 확인해 줘.
2. uv 설치 여부를 확인해 줘(없으면 관리자 권한이 필요 없는 공식 방법으로 설치하고 절대 경로로 확인해 줘). git은 없어도 괜찮으니 강제로 설치하지 마.
3. https://github.com/MaskitOfficial/executive-desk-template/archive/refs/heads/main.zip 파일을 내려받아 현재 폴더 아래 executive-desk-template/ 폴더에 압축을 풀어 줘(이중 껍데기 폴더가 생기지 않게 AGENTS.md가 바로 보이도록 정리하고 zip 파일은 지워 줘).
4. 준비된 executive-desk-template/.agents/skills/setup-desk/SKILL.md를 읽고 Act 1 읽기 전용 사전 진단(--preflight)을 실행해 줘. 단, 비서실 폴더를 임의로 생성하지 말고, 내 이름·회사 개요·핵심 업무를 쉬운 한국어로 물으면서 대화를 시작해 줘.
```

<details><summary><strong>방법 B: 직접 내려받아 시작하기 (.zip 수동 다운로드 / 개발자 git clone)</strong></summary>

#### B-1. 비개발자 직접 다운로드 (`.zip` · 터미널 명령 0줄)

1. 이 저장소 페이지 상단에서 **Code → Download ZIP**을 눌러 압축 파일을 내려받습니다.
2. 내 PC의 로컬 전용 폴더인 **`C:\workspace`**(Windows) 또는 **`~/workspace`**(macOS)에 **압축을 완전히 풉니다.**
   - *꼭 지켜 주세요*: `Downloads(다운로드)` 폴더, 압축 파일 미리보기 임시 폴더(`Temp`), 또는 `OneDrive` · `iCloud` · `Dropbox` · `Google Drive` 같은 클라우드 동기화 폴더 안에는 두지 마세요.
   - Windows에서 `[모두 압축 풀기]`를 누르면 2겹 폴더(`executive-desk-template-main\executive-desk-template-main`)가 생기는 경우가 있습니다. 이때는 **`AGENTS.md`와 `00_3분만에_시작하는_법.html`이 직접 보이는 안쪽 폴더**를 사용하세요.
3. 안쪽 폴더에 있는 **`00_3분만에_시작하는_법.html`**을 더블클릭해 웹 브라우저로 엽니다. (외부 인터넷 전송이 전혀 없는 안내 파일로, 현재 폴더 위치에 문제가 없는지 자동 진단해 주고 `[현재 폴더 정확한 경로 복사]` 버튼과 시작 가이드를 제공합니다.)
4. 사용 중인 AI 에이전트(`Antigravity` · `Claude Code` · `OpenAI Codex`)에서 **`File → Open Folder...` (파일 → 폴더 열기)** 메뉴로 안쪽 폴더를 연 뒤, 채팅창에 **`안녕`** 두 글자만 입력합니다.
5. AI가 묻는 짧은 질문 4가지(새 비서실 폴더 이름, 호칭과 회사 한 줄 소개, 계약 협상 레드라인, 1순위 현안과 체험 샘플 포함 여부)에 답하면, 원본 템플릿은 그대로 둔 채 상위 폴더에 대표님만의 독립 비서실 **`../<이름>-desk`**가 자동으로 만들어집니다.
6. 완료 안내가 나오면 현재 템플릿 창을 닫고, 새로 만들어진 **`../<이름>-desk`** 폴더로 창을 전환해 바로 업무를 시작하세요.

#### B-2. 개발자 · 파워유저 (`uv` 설치 & `git clone`)

**1단 필수 런타임 `uv` 1줄 설치(관리자 권한 불필요 · 3분 기동에 충분) & 2단 권장 표준 스택(`git · node · pnpm` · 추후 세이브포인트 · `build-harness` · 선택형 MCP 확장 시)**

```powershell
# Windows 10/11 (PowerShell — 비관리자 사용자 범위 지원)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# (2단 권장 · 추후 Git 세이브포인트 / build-harness / 선택형 MCP 확장 시)
# winget install --scope user --id Git.Git -e --source winget
# winget install --scope user --id OpenJS.NodeJS.LTS -e --source winget
# powershell -ExecutionPolicy ByPass -c "irm https://get.pnpm.io/install.ps1 | iex"
```

```bash
# macOS (Terminal)
curl -LsSf https://astral.sh/uv/install.sh | sh

# (2단 권장 · 추후 Git 세이브포인트 / build-harness / 선택형 MCP 확장 시)
# xcode-select --install   # 또는 brew install git
# brew install node pnpm   # 또는 curl -fsSL https://get.pnpm.io/install.sh | sh -
```

**로컬 전용 폴더에 복제 및 비서실 시작**

```bash
# Windows (PowerShell): mkdir C:\workspace -Force; cd C:\workspace
# macOS (Terminal):     mkdir -p ~/workspace && cd ~/workspace

git clone https://github.com/MaskitOfficial/executive-desk-template.git
cd executive-desk-template

# 선호하는 AI 에이전트 실행
# Antigravity : agy .
# Claude Code : claude
# Codex       : codex --add-dir ..   # 상위 폴더(../<이름>-desk) 생성을 위해 --add-dir .. 권장
```

에이전트 채팅창에 `"안녕"`을 입력하면 3단계 온보딩이 자동으로 시작됩니다.

</details>

### 2단계: 새 비서실(`../<이름>-desk`)로 창 전환

온보딩 질문에 답해 새 비서실 생성이 끝나면, 먼저 현재 열려 있는 원본 템플릿(`executive-desk-template`) 창을 닫으세요.  
사용 중인 AI 에이전트(`Antigravity` · `Claude Code` · `OpenAI Codex`)의 **`File -> Open Folder...` (`파일 -> 폴더 열기`)** 메뉴에서 새로 만들어진 **`../<이름>-desk`** 폴더를 열면 바로 업무를 시작할 수 있습니다.  
원본 템플릿은 그대로 보존되며, 앞으로의 모든 경영 기록과 문서는 새 비서실 폴더에만 안전하게 쌓입니다.

---

## 3. 기존 비서실 업데이트

이미 `../<이름>-desk` 비서실을 만들어 운영 중이라면, 그동안 쌓아 둔 경영 기록과 맞춤 직무를 100% 그대로 보존한 채 최신 버전을 반영할 수 있습니다.

### 비개발 경영진 원샷 업데이트 프롬프트 (복붙 1번 · 추천 — 팩토리 폴더가 없어도 가능)

현재 비서실 폴더나 상위 폴더 어디서든 에이전트 채팅창에 붙여넣어 실행하세요 (상위 폴더 접근 승인 팝업이 뜨면 1회 허용 클릭).

```text
내 비서실을 최신 버전으로 업데이트해 줘. 터미널 명령어는 네가 대신 실행해 줘.
1. 바로 옆 폴더(../executive-desk-template, 또는 현재 폴더 안 executive-desk-template)가 없거나 최신이 아니면 https://github.com/MaskitOfficial/executive-desk-template/archive/refs/heads/main.zip 을 내려받아 executive-desk-template/ 폴더에 압축을 풀어 줘(이중 껍데기 없이 AGENTS.md가 바로 보이도록 정리하고 zip 파일 삭제).
2. 최신화된 executive-desk-template/.agents/skills/update-desk/SKILL.md와 CHANGELOG.md를 읽고, 내 비서실 폴더를 찾아 사전 백업 -> 개선점 자동 반영 -> 안전 검증까지 중간에 묻지 말고 한 번에 끝내 줘.
3. 기존 kb/, archive/, inbox/, workspace/, exports/, .env, 내가 채용한 직무(role-*)와 결재 원칙은 절대 건드리지 말고, 끝나면 무엇이 바뀌었는지와 되돌리기 방법만 쉬운 한국어 3~5줄로 알려줘.
```

<details><summary><strong>팩토리 폴더를 직접 준비해 업데이트하기 (3단계)</strong></summary>

1. **새 버전 준비**: 새 버전 ZIP 파일을 기존 비서실(`../<이름>-desk`) 바로 옆 폴더에 압축 풉니다 *(Git 클론 사용자는 `executive-desk-template` 폴더에서 `git pull` 실행)*.
2. **새 팩토리 폴더 열기**: `AGENTS.md`가 보이는 새 팩토리 폴더를 AI 에이전트(`Antigravity` · `Claude Code` · `OpenAI Codex`)에서 엽니다.
3. **한 마디로 원샷 자동 업데이트**: 채팅창에 아래 문장을 입력하면 에이전트가 사전 백업·개선점 반영·안전 검증까지 한 번에 완료합니다.
   > `"내 비서실 폴더(../<이름>-desk)를 최신 버전으로 업데이트해 줘"`

</details>

- **회사 기록 · 맞춤 직무 100% 보호**: `kb/`, `archive/`, `inbox/`, `workspace/`, `exports/`, `.env`, 채용한 직무(`role-*`)는 1바이트도 수정하지 않으며, `AGENTS.md`의 대표 프로필 · 협상 레드라인 · 커스텀 규칙도 그대로 유지됩니다.
- **자동 사전 백업 & 언제든 되돌리기**: 수정 전 자동으로 사전 백업이 생성됩니다. Git 모드는 `pre-upgrade-YYYYMMDD-HHMMSS` 세이브포인트 태그가 자동 생성되고, Gitless 모드는 `.desk/backups/pre-upgrade-YYYYMMDD-HHMMSS/` 폴더에 원본이 보관되어 필요 시 언제든 이전 상태로 되돌릴 수 있습니다.

---

## 4. 첫날 바로 써보는 지시문 5선

새 비서실(`../<이름>-desk`)을 열었다면 아래 지시문을 그대로 복사해 채팅창에 붙여넣어 보세요. 온보딩 때 체험 샘플을 포함했다면 `inbox/체험샘플/` 파일로 첫날 바로 시험해 볼 수 있습니다.

1. **통화 녹음 · 회의록 → 결정 / 지시 / 미결 분리** (`voice-to-decision`)
   > `inbox/`(또는 `inbox/체험샘플/`)에 넣어 둔 통화 녹음(`.m4a`)이나 회의 녹취록(`.txt`)을 분석해서 1) 확정된 의사결정 기록, 2) 담당자 전달용 실행 지시문 초안, 3) 내가 직접 확인해야 할 미결 항목으로 분리 정리해 줘.

2. **용역계약서 독소조항 & 3.3% 외주·노무 사전 점검** (`contract-labor-guard`)
   > `kb/references/company-profile.md`에 기록된 우리 회사 협상 레드라인 기준으로 `inbox/`(또는 `inbox/체험샘플/`) 계약서의 독소조항과 프리랜서 3.3% 원천징수 · 근로자성 위험을 사전 점검해 줘. 위험 등급, 고위험 시 변호사 · 노무사 상담 브리프, 거래처에 보낼 수정 요청 메일 초안까지 만들어 줘.

3. **영업 · 계약 원장 정리 & 브라우저 경영 대시보드** (`inbox-organizer`)
   > `inbox/`(또는 `inbox/체험샘플/`)의 영업 · 계약 표를 `workspace/crm/` 기준 원장에 중복 없이 병합 · 갱신해 줘. 확정 계약액과 미서명 예상 파이프라인을 분리하고 부가세 10%까지 검산한 뒤, 인터넷 연결 없이 브라우저에서 바로 열리는 단일 HTML 경영 대시보드를 `exports/dashboards/`에 만들어 줘.

4. **기존 회사 자료 폴더로 우리 회사 맞춤 AI 직무 채용** (`hire-role`)
   > 우리 회사의 반복 경영 업무를 전담할 새 AI 직무를 채용하고 싶어. 내가 알려 주는 기존 회사 자료 폴더를 원본 수정 없이 100% 읽기 전용으로 먼저 살펴본 뒤, 4요소 업무매뉴얼이 담긴 맞춤 AI 직무(`role-*`)로 만들어 줘.

5. **비서실 자체 교차 감사 실행** (`cross-audit`)
   > 지금 내 비서실 전체를 대상으로 `cross-audit` 교차 감사를 실행해서 보안 · 개인정보 노출 위험, 원장 부가세 10% 수식 오류, 법무·노무 고지 배너 누락, 회사 협상 기준 이탈 여부가 없는지 확인해 줘.

---

## 5. 왜 안심하고 쓸 수 있나요?

1. **데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`)**
   - 내장된 모든 실행 스크립트와 HTML 대시보드 · 안내 파일에는 원격 텔레메트리(사용 기록 수집), 자동 버전 확인, 외부 백엔드 서버 호출, 외부 CDN · 웹폰트 로딩이 **단 한 줄도 없습니다.**
   - 모든 파일 분석과 대시보드 생성은 내 PC 안에서만 완결되며, 자동 점검 도구가 실수로 외부 전송 코드가 섞이지 않았는지 상시 검사합니다. *(채팅창에서 AI 모델과 주고받는 대화 자체는 사용자가 선택한 AI 도구 서비스의 보안 정책을 따릅니다.)*

2. **보안 이중 잠금 (`Credential Dual Lock`)**
   - `.claude/settings.json`의 **20개 차단 규칙(`20-rule permissions.deny`)**, `.gitignore`, 그리고 커밋 전 자동 검사(`pre-commit`)가 겹겹이 작동해 `.env`, `.env.local`, `.dev.vars`, 비밀키(`*.pem`, `*.key`, `*.p12`, `*.pfx`) 파일의 열람 · 편집 · 저장소 유출을 차단합니다(`.env.example` 빈칸 양식만 참조).
   - API 토큰이나 주민등록번호 패턴이 문서에 섞여 있으면 저장 전에 자동으로 감지해 차단합니다.

3. **개인정보보호법 제28조의8 (개인정보의 국외 이전) 대비**
   - 해외 상용 AI 모델에 문서를 입력할 때 불필요한 개인정보가 국외로 이전되지 않도록, **주민등록번호나 실연락처 · 주소 · 급여가 결합된 민감 열은 `inbox/` 투입 전에 미리 삭제(`Drop`)한 사본을 사용**하는 것을 제1원칙으로 안내합니다.

4. **변호사법 · 공인노무사법 · 세무사법 안전선**
   - 모든 계약 · 노무 · 세무 사전 점검 산출물에는 **`[AI 사전 점검 고지]`** 면책 배너가 필수 포함되며, 법률 · 노무 · 세무 최종 자문이 아닌 **경영진 사전 점검 체크리스트**로만 활용합니다. *(실제 점검 산출물에는 주의 표시와 함께 배너가 자동 부착되며 교차 감사가 누락 여부를 검증합니다.)*
   - 소송 · 내용증명 · 주주간계약(SHA) · 투자/M&A · 해고/징계/임금체불/근로자성 분쟁 · 회사 설정 기준액 초과 고액 계약 등 고위험 레드라인이 감지되면 AI는 자체 결론을 즉시 중단(**`STOP_ESCALATE`**)하고, 변호사 · 노무사 · 세무사에게 그대로 전달할 사실관계와 질문지 브리프(`exports/briefs/`)를 작성합니다.

---

## 6. 내 비서실 폴더 이해하기와 3단계 성장 사다리

온보딩을 마치면 작업 폴더 안에 **원본 템플릿**과 **내 비서실** 두 폴더가 나란히 놓입니다. `executive-desk-template`은 비서실을 찍어내는 **깨끗한 원본 틀(온보딩 전후 0바이트 불변)**이며, 실제로 매일 업무를 쌓는 곳은 바로 옆에 만들어지는 **`../<이름>-desk`**입니다.

```text
workspace/
├── executive-desk-template/      # [원본 틀] 읽기 전용 원본 템플릿 (온보딩 중 0바이트 변경)
└── ceo-desk/                     # [내 비서실] 매일 업무와 의사결정을 쌓는 독립 작업장
    ├── 00_빠른시작_가이드.html    # 내 비서실 맞춤 1클릭 프롬프트 치트시트 (더블클릭으로 열기)
    ├── inbox/                    # 통화녹음(.m4a) · 계약서 · 영업 CSV 투입구 (Git 자동 제외)
    ├── workspace/                # contracts/ · crm/ · operations/ 민감 실무 작업실 (Git 자동 제외)
    ├── kb/                       # 회사 기준 · 의사결정 · 현안 · 확인 대기가 쌓이는 경영 기억장부
    ├── archive/                  # 끝난 일회성 작업물(runs/) · 오래된 로그(logs/) 보관 서고
    └── exports/                  # 변호사·노무사·AX 브리프(briefs/) · 대시보드(dashboards/) · 지시문(memos/)
```

| 폴더 / 파일 | 쉽게 이해하는 용도 |
| :--- | :--- |
| **`00_빠른시작_가이드.html`** | 우리 회사 설정이 반영된 실전 지시문 1클릭 복사 가이드 (외부 전송 0% 단일 로컬 HTML) |
| **`inbox/`** | 검토할 계약서, 아이폰 통화 녹음(`.m4a`), 회의 녹취록, 영업 CSV를 끌어다 놓는 서류 투입구 |
| **`workspace/`** | 계약서 검토 작업본(`contracts/`), 영업 기준 원장(`crm/`), 운영 자료(`operations/`) 보관실 |
| **`kb/`** | 회사 프로필 · 협상 레드라인 정본(`kb/references/company-profile.md`), 의사결정(`decisions/`), 핵심 현안(`tracks/`), 확인 대기(`tracking/`) |
| **`archive/`** | 완료된 일회성 작업물(`runs/`)과 오래된 변경 이력(`logs/`)을 분리 보관하는 서고 |
| **`exports/`** | 전문가 상담 · 전사 AX 브리프(`briefs/`), 브라우저 경영 대시보드(`dashboards/`), 지시문 · 수정 협의 메일 초안(`memos/`) |

> **단일 경영 기억장부 자율 기록 원칙**: 확정된 결정·지시는 `kb/`에 바로 남기고 미확정 논의나 외부 발송 초안은 대표님 확인을 먼저 물으며, Claude Code의 별도 `MEMORY.md`로 기록이 흩어지지 않고 `kb/` 한곳에 통합 보관됩니다.

### 3단계 성장 사다리 & `STAGE 02 / STAGE 03` 100% 무변환 승계

1. **1단계 — 비서실 내부 반복 업무 확장 (`hire-role`)**: 자주 반복되는 사내 경영 업무가 생기면 기존 폴더를 읽기 전용으로 스캔해 맞춤 AI 직무(`.agents/skills/role-<직무명>/`)를 추가합니다.
2. **2단계 — 독립 프로젝트 작업장 분리 (`build-harness`)**: 비서실 안에 두기 큰 별도 제품 · 코드 · 문서 파이프라인이 생기면 옆 폴더(`../<프로젝트명>`)에 같은 보안 · 3대 에이전트 호환 기준의 전용 워크스페이스를 분리 구축합니다.
3. **3단계 — 로컬 경계를 넘는 전사 과업 전환 (`AX 전환 브리프`)**: 24시간 웹 · 결제 서비스, 전사 공용 DB · 권한 분리, ERP · 사내 메신저 실시간 자동화 등 로컬 개인 비서실 범위를 넘는 과업은 외부 전송 없이 로컬에 요구사항 정의서 초안(`exports/briefs/YYYY-MM-DD-ax-transition-brief.md`)을 정리합니다.

- **`STAGE 01 → STAGE 02 → STAGE 03` 100% 무변환 승계**: 이 비서실(`STAGE 01`)은 국제 표준 업무 스킬(`.agents/skills/`)과 공식 `OKF v0.3` 지식함(`kb/`)을 그대로 사용합니다. 추후 임직원 실무 워크샵(`STAGE 02`: [`MaskitOfficial/workshop-desk-template`](https://github.com/MaskitOfficial/workshop-desk-template) · 공개 교본 [『AI에게 일 맡기는 법』](https://ax.maskit.co.kr/handbook/))이나 전사 Multi-Workspace 본부 지휘 및 시스템 전환(`STAGE 03`: [마스킷(Maskit)](https://maskit.co.kr))으로 확장할 때 기존에 쌓아 둔 `kb/`와 `.agents/skills/`를 **변환 비용 0으로 100% 그대로 이어서** 쓸 수 있습니다.

---

## 7. 자주 묻는 질문 (FAQ)

**Q1. Windows에서 ZIP을 풀었더니 폴더 안에 같은 이름의 폴더가 또 생겼어요 (2겹 폴더). 어떻게 하나요?**  
`executive-desk-template-main\executive-desk-template-main`처럼 2겹으로 풀렸다면, **`AGENTS.md`와 `00_3분만에_시작하는_법.html`이 직접 보이는 안쪽 폴더**를 AI 에이전트에서 여시면 됩니다. 안쪽 폴더에서 `"안녕"`으로 온보딩을 진행하면 생성 스크립트가 2겹 래퍼를 자동 감지해 바깥 상위 경로에 새 비서실을 안전하게 만들어 줍니다.

**Q2. 내 PC에 Git이 설치되어 있지 않아도 쓸 수 있나요?**  
네, 문제없이 끝까지 쓸 수 있습니다. `git`이 없는 순정 노트북에서도 온보딩이 자동으로 **Gitless 로컬 모드(`.desk/mode.json`)**로 완주되어 모든 참모 기능과 지식함 관리를 바로 사용할 수 있습니다. 추후 변경 이력 세이브포인트가 필요해지면 `git`을 설치한 뒤 새 비서실 폴더에서 `git init -b main`과 `uv run --script scripts/sync_desk.py --init`을 실행해 Git 모드로 확장할 수 있습니다.

**Q3. 왜 `OneDrive`, `iCloud` 같은 클라우드 폴더나 `Downloads` 폴더에 두면 안 되나요?**  
`Downloads` 폴더는 실수로 정리 · 삭제되기 쉽고, 압축 파일 미리보기 임시 폴더(`Temp`)는 창을 닫으면 작업물이 사라질 수 있습니다. 또한 `OneDrive` · `iCloud` · `Dropbox` · `Google Drive` 동기화 폴더 안에 두면 민감한 로컬 원장이 의도치 않게 외부 클라우드로 동기화되거나 파일 잠금 · 링크 충돌 오류가 생길 수 있습니다. 반드시 `C:\workspace`(Windows) 또는 `~/workspace`(macOS) 같은 순수 로컬 폴더에 두세요.

**Q4. 노트북과 사무실 PC 등 다른 PC에서도 내 비서실을 이어서 쓰고 싶어요.**  
Git 모드로 생성한 경우 본인 또는 조직 전용 **Private(비공개) GitHub 저장소**를 연결해 여러 PC에서 이어 쓸 수 있습니다 *(Public 공개 저장소 절대 금지)*. `.env`, 비밀키, `inbox/` 원본, `workspace/` 민감 파일은 `.gitignore`와 `pre-commit` 검사가 자동으로 제외하므로 경영 기억장부(`kb/`)와 맞춤 스킬만 안전하게 동기화됩니다. 정확한 연결 명령어는 생성된 `../<이름>-desk/README.md` 안내를 참고하세요.

**Q5. 나중에 노션(Notion) · 슬랙(Slack) 같은 외부 도구(MCP)를 연결하고 싶을 때는 어떻게 하나요?**  
기본 상태에서는 데이터 외부 전송 0%를 지키기 위해 외부 연동이 모두 꺼져 있습니다. 추후 `STAGE 02` 확장 단계에서 선택형 MCP 연동이 필요해지면, AI 채팅창에 토큰을 절대 붙여넣지 말고 **사람이 직접 텍스트 편집기로 새 비서실의 `.env` 파일에 토큰을 입력**한 뒤 `uv run --script scripts/sync_desk.py`를 실행하세요. `.env` 파일은 AI 에이전트 열람과 Git 저장이 이중 차단됩니다.

---

## 8. IT 보안 담당자 참고 및 라이선스

### 핵심 기술 아키텍처 요약

- **R-E1 실수 유출 방지 (`Accidental Leak Guard`, 단일 SSoT `scripts/check_desk.py`)**: `cross-audit`에서도 동일 엔진을 재사용합니다. 모든 `.py`의 직접 네트워크 모듈(`urllib.request`, `http.client`, `http.cookiejar`, `urlopen`, `socket`, `requests`, `httpx`, `aiohttp` 등 — 순수 URL 문자열 파싱 `urllib.parse`만 예외), `subprocess`/`os` 및 셸의 `curl`/`wget` · 인라인 `node -e fetch`(일반 `npm`/`pnpm`/`npx`/`node` 실행 허용), PEP 723 `.py.lock` 무결성, `.html`/`.css`/`.js` 외부 CDN · `fetch` 요청을 정적 차단합니다 *(적대적 코드 격리는 OS · 에이전트 런타임 샌드박스 경계)*.
- **R-E5 2단 점진 런타임**: 1단 필수 `uv`(`uv run --script ...`로 관리자 권한 없이 즉시 실행, `OKF v0.3` · `build-harness`는 락파일 고정 `PyYAML` SHA-256 lockfile 사용) + 2단 권장 표준 스택(`git` · `node` · `pnpm`, 사전 진단 시 비차단 안내, `git` 부재 시 Gitless 모드 완주).
- **Factory vs. Active Desk 링크 구조**:
  - **Factory Mode (`executive-desk-template`, 11종 스킬)**: Windows 비관리자 `.zip` · `git clone` 호환을 위해 **심볼릭 링크 `0`건** 유지 (`CLAUDE.md` = `@AGENTS.md\n` 11바이트 일반 파일, `.claude/skills/` = `.agents/skills/` 바이트 동일 물리 미러).
  - **Active Desk Mode (`../<slug>-desk`, 활성 9종 + `role-*`)**: OS 네이티브 링크 자동 적용 (macOS 심볼릭 링크 / Windows NTFS Junction + Hardlink + SHA-256 롤백 보호 & Auto-Heal).

### 기술 점검 명령어 모음

```bash
# 1. Act 1 읽기 전용 사전 진단 (런타임 · 이중 압축/Downloads/클라우드 경로 · R-E1 점검)
uv run --script scripts/check_desk.py --preflight

# 2. 템플릿 전체 건강 · 표준 하네스 · 보안 · R-E1 · OKF v0.3 자가 진단
uv run --script scripts/check_desk.py

# 3. 템플릿 유지보수 시 스킬 물리 미러 동기화 및 검증 (Factory 모드 0 symlinks 확인)
uv run --script scripts/sync_desk.py
uv run --script scripts/sync_desk.py --check-only

# 4. 결정론 교차 감사 (보안 · 개인정보 · 면책 배너 · 부가세 10% 원장 · OKF v0.3)
uv run --script .agents/skills/cross-audit/scripts/audit_desk.py --check-samples

# 5. 지식함(kb/) OKF v0.3 엄격 검증 및 4축 건강 감사
uv run --script .agents/skills/okf-generate/scripts/validate.py kb --strict
uv run --script .agents/skills/okf-garden/scripts/audit_okf.py kb --strict --json

# 6. Tri-Agent × Cross-OS 표준 하네스 읽기 전용 진단
uv run --script .agents/skills/build-harness/scripts/verify_harness.py --diagnose .
```

### 라이선스 (`License`)

`executive-desk-template`은 [`Apache License 2.0`](./LICENSE) (`Copyright 2026 Maskit Inc.`) 라이선스 하에 배포됩니다. Apache License 2.0 제6조(`Section 6. Trademarks`)에 따라, 출처 표시에 필요한 통상적이고 합리적인 범위를 넘어 `Maskit` / `마스킷` 상호 · 상표 · 로고에 대한 사용 권한은 부여되지 않습니다.
