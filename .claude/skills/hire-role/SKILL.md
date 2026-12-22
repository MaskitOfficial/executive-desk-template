---
name: hire-role
description: "Interactively hire a new custom AI executive staff role (role-<slug>) by scanning an existing folder strictly read-only (0 mutations) for .csv/.xlsx/.docx/.hwpx schemas and scaffolding a standard Agent Skill (.agents/skills/role-<slug>/SKILL.md + references/manual.md) synchronized with kb/references/company-profile.md and kb/log.md. Strictly forbids non-standard .agents/departments/."
---

# Hire Role — 대화형 AI 직무(`role-*`) 채용 및 기존 폴더 읽기 전용 OJT 학습

대표·임원이 *"우리 회사 월간 자문사 정산 담당 AI 직원을 하나 뽑고 싶어"* 또는 *"기존 영업/운영 폴더 구조를 익혀서 전담 참모로 만들어 줘"*라고 요청할 때, 비표준 `.agents/departments/`를 만들지 않고 **국제 표준 `Agent Skills` (`.agents/skills/role-<slug>/SKILL.md` + `references/manual.md`)**로 새 직무를 즉시 채용하는 스킬입니다.

---

## 1. 1단계: 기존 자료 폴더 100% 읽기 전용 스캔 (`scripts/scan_folder_schema.py`)

대표님이 참고할 기존 폴더를 알려주시면 먼저 읽기 전용 스키마 스캐너를 실행해 파일명 패턴, 확장자 분포, `.csv`/`.xlsx` 헤더 컬럼, `.docx`/`.hwpx` 문서 구조를 파악합니다(스캔 전후 파일 크기·수정 시각을 대조해 원본 `0`바이트 불변을 보장):

```bash
uv run --script .agents/skills/hire-role/scripts/scan_folder_schema.py \
  --path "<기존-자료-폴더-경로>"
```

---

## 2. 2단계: 직무기술서(JD) + 4요소 업무매뉴얼 합의

스캔 결과(또는 대표님 설명)를 바탕으로 아래 **4요소 업무매뉴얼**을 간결하게 정리해 대표님 확인을 받습니다:

1. **① 시작 재료 (`--inputs`)**: 이 직무가 넘겨받는 파일·폴더·입력 조건
2. **② 처리 기준과 순서 (`--steps`)**: 단계별 계산·검산·분류 규칙
3. **③ 멈춤 · 보고 조건 [안돈] (`--stop-conditions`)**: AI가 자체 판단을 멈추고 대표님께 즉시 보고해야 할 예외·위험 조건
4. **④ 합격 산출물 (`--deliverables`)**: 최종 저장 위치, 파일명 규칙, 필수 검산 항목

---

## 3. 3단계: 표준 `role-<slug>` 스킬 생성 및 로스터 동기화 (`scripts/scaffold_role_skill.py`)

합의가 끝나면 아래 스크립트로 `.agents/skills/role-<slug>/SKILL.md`와 `references/manual.md`를 생성합니다:

```bash
uv run --script .agents/skills/hire-role/scripts/scaffold_role_skill.py \
  --slug advisory \
  --title "월간 자문사 정산·청구 담당" \
  --summary "월간 자문사 청구서 대조, 부가세 10% 검산 및 이상 청구 보고 전담 AI 직무" \
  --inputs "inbox/ 자문사 청구서(.csv/.xlsx/.hwpx)" \
  --steps "1) 원본 읽기 전용 확인 2) 계약 단가·부가세 10% 대조 3) 정산 요약표 작성" \
  --stop-conditions "계약 단가 초과 청구, 세금계산서 누락, 개인정보 열 감지 시 즉시 중단 보고" \
  --deliverables "workspace/operations/advisory-ledger.csv 및 exports/memos/ 정산 보고서" \
  --learned-columns "vendor_name,month,supply_krw,vat_krw"
```

- **3대 에이전트 즉시 반영**: 활성 비서실에서는 `.claude/skills`가 OS 네이티브 링크(macOS 심볼릭 링크 / Windows NTFS Junction)로 연결되어 있어 별도 동기화 없이 `Antigravity` · `Codex` · `Claude Code` 3대 도구에 즉시 노출됩니다.
- **OKF v0.3 단일 정본 동기화**: 스크립트가 `kb/references/company-profile.md`의 활성 스킬 로스터 표와 `generated` 타임스탬프, `kb/log.md`를 함께 갱신하고 `validate.py kb --strict` (`0 errors, 0 warnings`)를 자동 검증합니다.
- **역할 경계 (3단계 확장 사다리)**: 비서실 내부 반복 업무는 `hire-role`(`role-*`)로 채용하고, 독립 코드/실행 프로젝트를 형제 폴더(`../<slug>`)로 분리할 때는 `build-harness` 스킬을 사용합니다.
- **금지 사항**: 비표준 `.agents/departments/` 폴더나 `GEMINI.md`는 절대 생성하지 않습니다.
