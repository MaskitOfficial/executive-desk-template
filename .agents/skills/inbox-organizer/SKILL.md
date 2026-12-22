---
name: inbox-organizer
description: "Triage executive dropbox files in inbox/, maintain lossless UTF-8 BOM CSV single-source-of-truth ledgers via Primary-Key Upsert (0 duplicate rows, lossless column migration, Windows Excel PermissionError lock staging), and render verified standalone single-file local HTML executive dashboards (0% external CDN/network requests) separating confirmed revenue (signed=true) from unsigned pipeline (signed=false)."
---

# Inbox Organizer — 서류 분류 · 무손실 CSV 원장 Upsert · 단일 로컬 HTML 경영 대시보드

`inbox/`에 들어온 영업 파이프라인·계약·정산 서류를 정리하고, 수기 편집 덮어쓰기 위험이 큰 단방향 `.xlsx` 재생성 대신 **UTF-8 BOM `.csv` 단일 정본 + Primary-Key Upsert + 검산 통과 단일 로컬 HTML 대시보드(외부 전송 0%)**로 관리하는 스킬입니다.

---

## 1. 왜 UTF-8 BOM `.csv` + 단일 로컬 HTML 대시보드인가?

- **단일 정본 (`Single SSoT`)**: `utf-8-sig`(UTF-8 BOM) `.csv`는 한국어 Windows Excel에서 한글 깨짐 없이 바로 열어 볼 수 있으며, `scripts/ledger_upsert.py`가 Primary Key(`--key`) 기준으로 중복 없이 갱신합니다.
- **무손실 보장**: 컬럼을 추가할 때 기존 행을 100% 보존(`migrate-columns`)하며, Windows Excel이 파일을 열어 잠근 상태(`PermissionError`)라도 원본을 훼손하지 않고 `.pending.csv`에 안전하게 임시 저장합니다.
- **확정 매출 ≠ 미서명 파이프라인 분리**: 서명 완료(`signed=true`) 확정 계약액과 협의 중(`signed=false`) 파이프라인 금액을 절대 섞지 않고, `[원본 행 수 == 렌더링 행 수]` 및 `[공급가 × 10% == 부가세]` 검산을 통과해야만 대시보드를 출력합니다.

---

## 2. 결정론적 원장 관리 CLI (`scripts/ledger_upsert.py`)

### ① Primary-Key Upsert (신규 삽입 / 기존 딜 상태·서명 갱신 — 중복 `0`건)
```bash
uv run --script .agents/skills/inbox-organizer/scripts/ledger_upsert.py upsert \
  --csv workspace/crm/sales-pipeline.csv \
  --key deal_id \
  --row-json '{"deal_id":"DEAL-2026-003","stage":"계약체결","signed":true,"updated_date":"2026-12-15","stale_days":0}'
```
- `supply_krw` 대비 `vat_krw`가 10%와 다르면 즉시 `exit 1`로 차단합니다(자동 재계산이 의도된 경우에만 `--recalc-vat` 사용).
- Excel 파일 잠금 발생 시 원본 `.csv`를 건드리지 않고 `<파일명>.pending.csv`를 생성해 안전 복구를 안내합니다.

### ② 무손실 컬럼 추가 (`migrate-columns` — 기존 행 `100%` 보존)
```bash
uv run --script .agents/skills/inbox-organizer/scripts/ledger_upsert.py migrate-columns \
  --csv workspace/crm/sales-pipeline.csv \
  --add-columns priority,next_step
```

### ③ 검산 통과 단일 로컬 HTML 경영 대시보드 생성 (`dashboard`)
```bash
uv run --script .agents/skills/inbox-organizer/scripts/ledger_upsert.py dashboard \
  --csv workspace/crm/sales-pipeline.csv \
  --out exports/dashboards/sales-pipeline-dashboard.html \
  --as-of 2026-12-15
```
- KPI 카드: **확정 계약액(공급가·VAT·합계)** / **협의 중 파이프라인(미서명 별도)** / **14일 이상 정체 딜 경고** / **D-30 이내 만료 임박 계약 경고**.
- 외부 서버·CDN·웹폰트·네트워크 호출 `0`건의 단일 로컬 HTML 파일로 브라우저 더블클릭 즉시 열람 가능합니다.

---

## 3. `inbox/` 정리 및 개인정보 안전선

- `inbox/` 원본 파일은 읽기 전용(Read-Only)으로 유지하고, 정제 원장은 `workspace/crm/` 또는 `workspace/operations/`에 저장합니다.
- 주민등록번호나 불필요한 개인 휴대전화 열이 포함된 파일이 들어오면 작업을 멈추고 사전 열 삭제(`Drop`) 후 투입하도록 안내합니다.
