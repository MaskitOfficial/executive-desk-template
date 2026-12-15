---
name: contract-labor-guard
description: "Pre-screen B2B service/supply/NDA contracts against company negotiation red-lines (10-clause toxic detector) and labor/3.3% freelancer withholding rules using scripts/check_redlines.py. Enforces mandatory legal/labor disclaimer banner, triggers STOP_ESCALATE on high-risk legal/labor matters to draft specialist consultation briefs (exports/briefs/), and drafts polite counterparty revision emails (exports/memos/)."
---

# Contract & Labor Guard — 계약 10대 독소조항 · 노무 3.3% 사전 점검 및 전문가 에스컬레이션

변호사법 제109조 · 공인노무사법 제27조 · 세무사법 안전선을 준수하면서, 대표·임원이 계약서 서명이나 외주·인사 판단 전에 **협상 레드라인 위반과 고위험 사안을 1차 선별**하는 스킬입니다.

---

## 1. 절대 안전선 (면책 배너 & 고위험 `STOP_ESCALATE`)

1. **필수 면책 배너 (`⚠️ [AI 사전 점검 고지]`)**:
   - 이 스킬로 생성하는 모든 계약·노무·세무 점검 리포트(`workspace/contracts/`, `exports/briefs/`, `exports/memos/`) 맨 위에는 반드시 아래 표준 면책 배너 블록쿼트를 원문 그대로 포함합니다:
     > **⚠️ [AI 사전 점검 고지]**
     > 본 문서는 변호사법 제109조 · 공인노무사법 제27조 · 세무사법 준수를 위한 **경영진 내부 사전 점검 체크리스트**이며, 법률·노무·세무 전문가의 정식 자문이나 유권해석이 아닙니다. 실제 계약 체결, 분쟁 대응, 인사 조치, 세무 신고 전에는 반드시 자격을 갖춘 변호사 · 공인노무사 · 세무사의 최종 검토를 받으시기 바랍니다.
   - 작성 완료 후 반드시 `scripts/check_redlines.py --verify-disclaimer <파일>`로 누락 여부를 검증합니다.
2. **고위험 Red-Line 즉시 중단 (`STOP_ESCALATE`)**:
   - 아래 사안이 감지되면 AI가 자체 법률·노무·세무 결론을 내리지 않고 즉시 **`STOP_ESCALATE`**로 전환해 변호사·공인노무사·세무사에게 전달할 사실관계 정리 및 질문지 브리프(`exports/briefs/YYYY-MM-DD-brief-to-{lawyer,labor-attorney,tax-accountant}.md`)를 작성합니다:
     - **법무 고위험**: 주주간계약(`SHA`)·신주인수·투자·M&A, 3년 이상 장기 독점/전속 계약, 소송·내용증명·가압류·고소/고발·강제집행·지재권 침해 분쟁, `kb/references/company-profile.md`의 `high_value_contract_krw`(기본 `50,000,000원`) 이상 고액 계약
     - **노무 고위험**: 해고·권고사직·징계·감봉, 임금체불, 산업재해, 직장 내 괴롭힘·성희롱, 부당해고·노동위원회 진정, 위장도급·불법파견, 3.3% 프리랜서의 근로자성 징후 복합 감지(고정 출퇴근 + 전속성 + 직접 업무 지휘)
     - **세무 고위험**: 세무조사 대응, 조세불복·경정청구·조세심판, 비상장주식 평가·가업승계·증여세 분쟁, 가공·허위 세금계산서 관련 질의

---

## 2. 결정론적 점검 CLI (`scripts/check_redlines.py`)

### ① 계약서 / 노무 텍스트 사전 점검 및 전문가 브리프 자동 생성
```bash
UV_OFFLINE=1 uv run --no-cache --script .agents/skills/contract-labor-guard/scripts/check_redlines.py \
  --file "inbox/체험샘플/샘플_용역계약서_독소조항포함.md" \
  --profile "kb/references/company-profile.md" \
  --brief-dir "exports/briefs" \
  --json
```
- `.md`, `.txt`, `.csv`, `.docx`, `.hwpx` 문서를 지원하며, 판독 불가/미지원 형식은 안전하게 `UNREADABLE`(exit `1`)로 중단합니다.
- `--contract-amount <원>`: 문서 내 금액이 명시되지 않았거나 별도 견적 금액을 반영할 때 직접 지정
- `--emit-brief <경로>`: 특정 경로에 전문가 상담 브리프를 즉시 생성

### ② 프리랜서 3.3% 원천징수 정확 검산 (원단위 절사)
```bash
UV_OFFLINE=1 uv run --no-cache --script .agents/skills/contract-labor-guard/scripts/check_redlines.py \
  --calc-33 3000000
```
- 소득세 `3.0%`(10원 미만 절사) + 지방소득세 `0.3%`(소득세의 10%, 10원 미만 절사) = 원천징수 합계 및 실지급액, 근로자성 오분류 체크리스트 반환

### ③ 산출물 면책 배너 누락 검증
```bash
UV_OFFLINE=1 uv run --no-cache --script .agents/skills/contract-labor-guard/scripts/check_redlines.py \
  --verify-disclaimer "exports/briefs/YYYY-MM-DD-brief-to-lawyer.md"
```

---

## 3. 실무 보고 및 거래처 협의 메일 흐름

1. **결론 3줄 우선**으로 판정(`PASS` / `REVIEW_REQUIRED` / `STOP_ESCALATE`), 적발된 독소조항 건수, 대표님이 지금 결정할 1가지를 보고합니다.
2. `REVIEW_REQUIRED`인 경우 10대 독소조항(`C01` 선금 부재 · `C02` 지급기한 초과 · `C03` 무제한 수정 · `C04` 원천 지재권 양도 · `C05` 과도한 지체상금 · `C06` 일방 해지/위약벌 · `C07` 손해배상 상한 미설정 · `C08` 과도한 경업금지 · `C09` 자동갱신 독소 · `C10` 불리한 전속 관할)별 **조항 근거 + 수정 권고 문구**를 표로 정리합니다.
3. 거래처에 바로 보낼 수 있는 **정중하고 단호한 수정 협의 메일 초안**(`exports/memos/YYYY-MM-DD-<상대방>-contract-revision-email.md`)을 작성할 때는, 문서 최상단에 표준 면책 배너를 두고 메일 본문 바로 위에 아래 절취선을 넣어 실수로 내부 배너가 외부 발송되지 않도록 분리합니다(실제 이메일 발송은 반드시 대표님 최종 승인 후 수행):
   ```markdown
   ---
   [발송용 메일 본문 — 외부 발송 시 위 내부 점검 고지 배너는 제외하고 아래 본문만 복사하세요]
   ```
