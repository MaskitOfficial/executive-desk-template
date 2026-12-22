# `<DESK_SLUG>` — <OWNER_NAME>의 경영진 개인 AI 비서실

**데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`) 로컬 환경에서 대표·임원의 의사결정, 계약·노무 사전점검, 영업 원장 대시보드, 맞춤 AI 직무 채용을 수행하는 개인 비서실 (`STAGE 01`)**

> 공개 AX 실무 웹 핸드북 『AI에게 일 맡기는 법』: **https://ax.maskit.co.kr/handbook/**  
> 실무자 장기 워크샵 템플릿 (`STAGE 02`): **https://github.com/MaskitOfficial/workshop-desk-template**  
> 기업 AX 전환 · 임직원 교육 문의: **https://maskit.co.kr**

---

## 1. 내 비서실 프로필 (`Executive Desk Profile`)

| 항목 | 설정 값 |
| :--- | :--- |
| **비서실 식별자** | `<DESK_SLUG>` |
| **대표 / 사용자** | <OWNER_NAME> |
| **회사 · 조직 개요** | <COMPANY_OVERVIEW> |
| **핵심 협상 레드라인** | <NEGOTIATION_REDLINES> |
| **고액 계약 전문가 기준** | <HIGH_VALUE_KRW_FORMATTED> 이상 |
| **1순위 경영 트랙** | <PRIMARY_TRACK_TITLE> (`kb/tracks/<PRIMARY_TRACK_SLUG>/overview.md`) |
| **초기 생성일** | `<ISO_DATE>` |

---

## 2. 폴더 구조 및 영구 자산 안내

| 폴더 / 파일 | 역할 | Git 추적 여부 |
| :--- | :--- | :---: |
| **`00_빠른시작_가이드.html`** | 내 비서실 맞춤 6대 실전 프롬프트 1클릭 복사 치트시트 (외부 전송 0% 단일 로컬 HTML) | 추적 |
| **`AGENTS.md` ↔ `CLAUDE.md`** | 경영진 수석 참모 헌장 · 의사결정 원칙 · 법무/보안 안전선 (OS 네이티브 링크) | `AGENTS.md` 추적 |
| **`.agents/skills/` ↔ `.claude/skills`** | 내장 9종 표준 스킬(`OKF v0.3` 3종 + `build-harness` + 5대 참모) + `hire-role` `role-*` 직무 (OS 라이브 링크) | `.agents/skills/` 추적 |
| **`kb/` (`OKF v0.3`)** | 회사 프로필·레드라인 정본(`kb/references/company-profile.md`), 의사결정(`decisions/`), 현안 트랙(`tracks/`), 확인 대기(`tracking/`) | 추적 |
| **`archive/`** | Layer 2 아카이브 — `runs/`(완료 작업물) · `logs/`(순환 로그) | 추적 |
| **`inbox/`** | 검토할 계약서 · 통화녹음(`.m4a`) · 녹취록 · 원장 CSV 드래그앤드롭 투입구 | **제외** (`.gitkeep`만 추적) |
| **`workspace/`** | `contracts/`, `crm/`, `operations/` 민감 실무 원장 및 작업 파일 | **제외** (`.gitkeep`만 추적) |
| **`exports/`** | `briefs/`(변호사·노무사·AX전환 브리프), `dashboards/`(단일 로컬 HTML 대시보드), `memos/`(지시문·메일 초안) | 추적 (필요 시 정리) |
| **`.env` · `.claude/settings.json`** | 로컬 전용 환경 파일(`.env` 물리 차단 Dual Lock, 기본 외부 연동 0개) | `.env` **제외** / `settings.json` 추적 |

---

## 3. 내장 5대 경영 참모 스킬 사용법

1. **`voice-to-decision`**: 아이폰 통화 녹음(`.m4a`)이나 회의 녹취록(`.txt`/`.srt`)을 `inbox/`에 넣고 *"의사결정·지시문·내가 직접 확인할 미결 항목으로 분리해 줘"*라고 지시합니다.
2. **`contract-labor-guard`**: 계약서나 외주·노무 사안을 `kb/references/company-profile.md` 레드라인 기준으로 10대 독소조항·3.3% 원천징수·근로자성 사전 점검합니다(고위험 Red-Line 감지 시 즉시 `STOP_ESCALATE` 후 `exports/briefs/` 전문가 상담 브리프 작성).
3. **`inbox-organizer`**: 영업·계약 원장을 UTF-8 BOM `.csv` 단일 정본에 Primary-Key Upsert로 무중복 관리하고, 확정 매출과 미서명 파이프라인이 분리 검산된 단일 로컬 HTML 대시보드(`exports/dashboards/`)를 생성합니다.
4. **`hire-role`**: 기존 회사 자료 폴더를 100% 읽기 전용으로 분석하고, 4요소 업무매뉴얼이 담긴 새 AI 직무(`.agents/skills/role-<slug>/SKILL.md`)를 즉시 채용합니다.
5. **`cross-audit`**: 보안·개인정보·부가세 10% 수식·면책 배너·`OKF v0.3` 정합성을 결정론 감사하고, 읽기 전용 독립 서브에이전트로 레드라인 이탈을 교차 검증합니다.
6. **`build-harness` & `OKF v0.3` 3종(`okf-consume`/`okf-generate`/`okf-garden`)**: 지식함 조회·검증·정리(`archive/`) 및 전용 형제 실행 워크스페이스(`../<slug>`) 하네스 구축을 지원합니다.

---

## 4. 다른 PC (노트북 ↔ 사무실 PC) Private GitHub 동기화 가이드

Git 모드로 생성된 경우, 본인 또는 조직 전용 **Private(비공개) GitHub 저장소**를 연결해 여러 PC에서 이어 쓸 수 있습니다 *(Public 공개 저장소 절대 금지)*.

```bash
# 1번째 PC (<DESK_SLUG> 내부)
git remote add origin https://github.com/<내-계정>/<DESK_SLUG>.git
git push -u origin main

# 2번째 PC (OneDrive/iCloud 밖 로컬 폴더에 복제 후 1회 초기화)
git clone https://github.com/<내-계정>/<DESK_SLUG>.git
cd <DESK_SLUG>
uv run --script scripts/sync_desk.py --init
uv run --script scripts/check_desk.py
```

> `.env`, 비밀키(`*.pem`, `*.key`), `inbox/` 원본, `workspace/` 민감 실무 파일, `.claude/skills` 링크는 `.gitignore`와 `pre-commit` 훅으로 자동 제외됩니다.

---

## 5. 확장 로드맵: `STAGE 02` (실무자 워크샵 · Software Factory) → `STAGE 03` (Multi-Workspace)

`<DESK_SLUG>`에 축적된 `kb/`(`OKF v0.3`)와 `.agents/skills/`(`Agent Skills` 표준)는 추후 조직 확장 시 **100% 변환 없이 그대로 승계**됩니다.

- **`STAGE 02 · 임직원 실무자 내재화 & Software Factory`**:
  - 팀원들이 실무 워크샵에 참여할 때는 [`MaskitOfficial/workshop-desk-template`](https://github.com/MaskitOfficial/workshop-desk-template)과 공개 교본 [『AI에게 일 맡기는 법』](https://ax.maskit.co.kr/handbook/)을 기반으로 역질문 명세 → 자동 검증 게이트 → 선택형 사내 MCP(`.env` 기반) 공정을 정착시킵니다.
- **`STAGE 03 · Multi-Workspace 본부 지휘 & 전사 AX 전환`**:
  - 이 `<DESK_SLUG>`을 경영 본부(`HQ: What & Why`)로 유지하면서 `build-harness` 스킬로 제품·운영·재무별 전문 실행 워크스페이스(`../<slug>`, `How`)를 분리 지휘합니다.
  - 24시간 웹·결제 서비스, 전사 공용 DB·권한 분리, ERP 실시간 자동화 등 로컬 경계를 넘는 과업은 `exports/briefs/YYYY-MM-DD-ax-transition-brief.md` 초안을 정리해 [마스킷(Maskit)](https://maskit.co.kr)과 전사 AX 구축을 연계할 수 있습니다.

---

## 6. 상시 점검 명령어

```bash
# 1. 비서실 전체 건강 · OS 링크 · 데이터 외부 전송 0%(R-E1) · 보안 · OKF v0.3 점검
uv run --script scripts/check_desk.py

# 2. 결정론 교차 감사 (보안 · 개인정보 · 면책 배너 · 원장 수식 · OKF v0.3)
uv run --script .agents/skills/cross-audit/scripts/audit_desk.py

# 3. 폴더 이동·복제 후 OS 링크 및 훅 복구
uv run --script scripts/sync_desk.py

# 4. 경영 기억장부(kb/) 조회 · 엄격 검증 · 4축 건강 감사
uv run --script .agents/skills/okf-consume/scripts/scan.py kb
uv run --script .agents/skills/okf-generate/scripts/validate.py kb --strict
uv run --script .agents/skills/okf-garden/scripts/audit_okf.py kb --strict --json
```
