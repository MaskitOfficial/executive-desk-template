# `<DESK_SLUG>` — <OWNER_NAME>의 경영진 개인 AI 비서실

**데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`) 로컬 환경에서 대표 · 임원의 의사결정, 계약 · 노무 사전 점검, 영업 현황 대시보드, 맞춤 AI 직무 채용을 수행하는 개인 비서실 (`STAGE 01`)**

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
| **`00_빠른시작_가이드.html`** | 내 비서실 맞춤 실전 지시문 1클릭 복사 치트시트 (외부 전송 0% 단일 로컬 HTML) | 추적 |
| **`AGENTS.md` ↔ `CLAUDE.md`** | 경영진 수석 참모 헌장 · 의사결정 원칙 · 법무/보안 안전선 (자동 연동 링크) | `AGENTS.md` 추적 |
| **`.agents/skills/` ↔ `.claude/skills`** | 내장 9종 표준 스킬(`OKF v0.3` 3종 + `build-harness` + 5대 참모) + `hire-role` 맞춤 직무 (자동 연동 링크) | `.agents/skills/` 추적 |
| **`kb/` (`OKF v0.3`)** | 회사 프로필 · 협상 레드라인 정본(`kb/references/company-profile.md`), 의사결정(`decisions/`), 현안 트랙(`tracks/`), 대표 확인 대기(`tracking/`) | 추적 |
| **`archive/`** | 완료된 일회성 작업물(`runs/`) · 오래된 변경 로그(`logs/`) 보관 서고 | 추적 |
| **`inbox/`** | 검토할 계약서 · 통화녹음(`.m4a`) · 녹취록 · 영업 표(`.csv`) 드래그앤드롭 투입구 | **제외** (`.gitkeep`만 추적) |
| **`workspace/`** | `contracts/`, `crm/`, `operations/` 민감 실무 원장 및 작업 파일 보관실 | **제외** (`.gitkeep`만 추적) |
| **`exports/`** | `briefs/`(변호사·노무사·AX전환 브리프), `dashboards/`(단일 로컬 HTML 대시보드), `memos/`(지시문·수정 요청 메일 초안) | 추적 (필요 시 정리) |
| **`.env` · `.claude/settings.json`** | 로컬 전용 환경 파일(`.env` 이중 잠금 차단, 기본 외부 연동 0개) | `.env` **제외** / `settings.json` 추적 |

---

## 3. 첫날 바로 써보는 지시문 5선

아래 지시문을 그대로 복사해 AI 에이전트 채팅창에 붙여넣어 바로 업무를 시작해 보세요. 체험 샘플을 포함했다면 `inbox/체험샘플/` 파일로 먼저 시험해 볼 수 있습니다.

1. **통화 녹음 · 회의록 → 결정 / 지시 / 미결 분리** (`voice-to-decision`)
   > `inbox/`(또는 `inbox/체험샘플/`)에 넣어 둔 통화 녹음(`.m4a`)이나 회의 녹취록(`.txt`)을 분석해서 <OWNER_NAME> 결재용 1) 확정 의사결정 기록, 2) 담당자 전달용 실행 지시문 초안, 3) 내가 직접 확인해야 할 미결 항목으로 분리 정리해 줘.

2. **계약서 독소조항 & 3.3% 외주·노무 사전 점검** (`contract-labor-guard`)
   > `kb/references/company-profile.md`에 기록된 우리 회사(<COMPANY_OVERVIEW>) 협상 레드라인(<HIGH_VALUE_KRW_FORMATTED> 고액 기준 포함)으로 `inbox/`(또는 `inbox/체험샘플/`) 계약서의 독소조항과 프리랜서 3.3% 원천징수 · 근로자성 위험을 사전 점검해 줘. 위험 등급, 고위험 시 전문가 상담 브리프, 거래처 수정 요청 메일 초안까지 정리해 줘.

3. **영업 · 계약 원장 정리 & 브라우저 경영 대시보드** (`inbox-organizer`)
   > `inbox/`(또는 `inbox/체험샘플/`)의 영업 · 계약 표를 `workspace/crm/` 기준 원장에 중복 없이 자동 병합 · 갱신해 줘. 확정 계약액과 미서명 예상 파이프라인을 분리하고 부가세 10%까지 검산한 뒤, 인터넷 없이 브라우저에서 바로 열리는 단일 HTML 경영 대시보드를 `exports/dashboards/`에 만들어 줘.

4. **기존 회사 자료 폴더로 맞춤 AI 직무 채용** (`hire-role`)
   > 우리 회사(<COMPANY_OVERVIEW>)의 반복 경영 업무를 맡길 새 AI 직무를 채용하고 싶어. 내가 알려 주는 기존 회사 자료 폴더를 원본 수정 없이 100% 읽기 전용으로 먼저 살펴본 뒤, 4요소 업무매뉴얼이 담긴 맞춤 AI 직무(`role-*`)로 만들어 줘.

5. **비서실 자체 교차 감사 실행** (`cross-audit`)
   > '<PRIMARY_TRACK_TITLE>' 현안을 포함한 내 비서실 전체를 대상으로 `cross-audit` 교차 감사를 실행해서 보안 · 개인정보 노출 위험, 원장 부가세 10% 수식 오류, 법무·노무 고지 배너 누락, 회사 협상 기준 이탈 여부가 없는지 점검해 줘.

---

## 4. 내장 5대 경영 참모 및 확장 기능 안내

1. **`voice-to-decision`**: 외부 API 키 없이 아이폰 통화 녹음(`.m4a`)이나 회의 녹취록(`.txt`, `.md`, `.srt`, `.vtt`)을 내 PC에서 바로 분석해 확정 의사결정 · 실행 지시문 · 대표 확인 대기 항목으로 분리 정리합니다.
2. **`contract-labor-guard`**: `kb/references/company-profile.md` 협상 레드라인 기준으로 용역 · 공급 · 비밀유지계약서(NDA) 10대 독소조항과 프리랜서 3.3% 원천징수 · 근로자성 위험을 사전 점검합니다. 고위험 레드라인이 감지되면 자체 결론을 즉시 중단(`STOP_ESCALATE`)하고 변호사 · 노무사 상담 브리프(`exports/briefs/`)를 작성합니다.
3. **`inbox-organizer`**: 영업 · 계약 내역을 한글 엑셀 호환 기준 원장(`workspace/crm/*.csv`)에 중복 없이 자동 병합 · 갱신하고, 확정 매출과 미서명 파이프라인이 분리 검산된 단일 로컬 HTML 대시보드(`exports/dashboards/`)를 생성합니다.
4. **`hire-role`**: 기존 회사 자료 폴더를 원본 수정 없는 100% 읽기 전용으로 살펴보고, 4요소 업무매뉴얼이 담긴 새 맞춤 AI 직무(`.agents/skills/role-<직무명>/SKILL.md`)를 즉시 추가합니다.
5. **`cross-audit`**: 보안 · 개인정보 · 부가세 10% 수식 · 법무/노무 고지 배너 · `OKF v0.3` 정합성을 자동 점검하고, 별도의 독립 검토 에이전트로 회사 협상 기준 이탈 여부를 교차 확인합니다.
6. **`build-harness` & 경영 기억장부 관리 3종(`okf-consume` · `okf-generate` · `okf-garden`)**: 경영 기억장부(`kb/`) 조회 · 검증 · 서고 정리(`archive/`) 및 전용 형제 프로젝트 작업장(`../<slug>`) 구축을 지원합니다.

---

## 5. 다른 PC (노트북 ↔ 사무실 PC) Private GitHub 동기화 가이드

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

> `.env`, 비밀키(`*.pem`, `*.key`), `inbox/` 원본, `workspace/` 민감 실무 파일, `.claude/skills` 링크는 `.gitignore`와 `pre-commit` 검사로 자동 제외됩니다.

---

## 6. 확장 로드맵: `STAGE 02` (실무자 워크샵 · Software Factory) → `STAGE 03` (Multi-Workspace)

`<DESK_SLUG>`에 축적된 `kb/`(`OKF v0.3`)와 `.agents/skills/`(표준 업무 스킬)는 추후 조직 확장 시 **100% 변환 없이 그대로 승계**됩니다.

- **`STAGE 02 · 임직원 실무자 내재화 & Software Factory`**:
  - 팀원들이 실무 워크샵에 참여할 때는 [`MaskitOfficial/workshop-desk-template`](https://github.com/MaskitOfficial/workshop-desk-template)과 공개 교본 [『AI에게 일 맡기는 법』](https://ax.maskit.co.kr/handbook/)을 기반으로 역질문 명세 → 자동 검증 게이트 → 선택형 사내 MCP(`.env` 기반) 공정을 정착시킵니다.
- **`STAGE 03 · Multi-Workspace 본부 지휘 & 전사 AX 전환`**:
  - 이 `<DESK_SLUG>`을 경영 본부(`HQ: What & Why`)로 유지하면서 `build-harness` 스킬로 제품 · 운영 · 재무별 전문 실행 워크스페이스(`../<slug>`, `How`)를 분리 지휘합니다.
  - 24시간 웹 · 결제 서비스, 전사 공용 DB · 권한 분리, ERP 실시간 자동화 등 로컬 경계를 넘는 과업은 `exports/briefs/YYYY-MM-DD-ax-transition-brief.md` 초안을 정리해 [마스킷(Maskit)](https://maskit.co.kr)과 전사 AX 구축을 연계할 수 있습니다.

---

## 7. 상시 점검 명령어

```bash
# 1. 비서실 전체 건강 · OS 링크 · 데이터 외부 전송 0%(R-E1) · 보안 · OKF v0.3 점검
uv run --script scripts/check_desk.py

# 2. 자동 보안 · 수식 · 면책 배너 · OKF v0.3 교차 감사
uv run --script .agents/skills/cross-audit/scripts/audit_desk.py

# 3. 폴더 이동 · 복제 후 OS 링크 및 훅 복구
uv run --script scripts/sync_desk.py

# 4. 경영 기억장부(kb/) 조회 · 엄격 검증 · 4축 건강 감사
uv run --script .agents/skills/okf-consume/scripts/scan.py kb
uv run --script .agents/skills/okf-generate/scripts/validate.py kb --strict
uv run --script .agents/skills/okf-garden/scripts/audit_okf.py kb --strict --json
```
