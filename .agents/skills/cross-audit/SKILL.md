---
name: cross-audit
description: "Run 2-Stage independent Cross-Audit on the executive desk: Stage 1 executes deterministic scripts/audit_desk.py (harness, R-E1 no-outbound-exfiltration AST/web/shell audit, deep secret/RRN/mobile PII scan, legal disclaimer banner check, CSV 10% VAT math & PK audit, and OKF v0.3 strict validation — never blocking on daily worklogs); Stage 2 delegates read-only semantic audit against kb/references/company-profile.md to the host tool's built-in read-only subagent."
---

# Cross-Audit — 2단계 독립 교차 감사 (결정론 검증 + 읽기 전용 서브에이전트 의미 감사)

산출물을 작성한 직후 **작성자 자신의 확증 편향**을 차단하기 위해, **1단계 결정론적 스크립트 감사**와 **2단계 호스트 도구 빌트인 읽기 전용 서브에이전트 교차 검증**을 분리 실행하는 스킬입니다.

> **독소 규칙 금지 (`No MISSING_WORKLOG`)**: 오늘 일일 일지를 쓰지 않았다고 감사를 실패시키거나 커밋을 차단하지 않습니다.

---

## Stage 1. 결정론적 전수 감사 (`scripts/audit_desk.py`)

아래 명령으로 6대 결정론 검사를 먼저 실행합니다:

```bash
uv run --script .agents/skills/cross-audit/scripts/audit_desk.py
```
*(샘플 CSV까지 함께 검증하려면 `--check-samples`, Gitless 모드에서는 자동 감지 또는 `--allow-gitless`, JSON 출력은 `--json`)*

### 6대 결정론 감사 항목
1. **하네스 · OS 링크 · 훅 · 보안 설정 (`check_desk.py`)**: `.agents/departments/` · `GEMINI.md` · `scripts/desk.py` 차단, `SKILL.md` frontmatter 검증, `.claude/settings.json` Dual Lock.
2. **데이터 외부 전송 `0%` (`No Outbound Data Exfiltration`, `R-E1`)**: `scripts/check_desk.py` 단일 정본(`SSoT`)을 재사용해 전 `.py` 파일의 직접 네트워크 모듈(`urllib.request`, `http.client`, `http.cookiejar`, `urlopen`, `socket`, `requests` 등 — 순수 URL 파싱 `urllib.parse`만 정확 예외)·`subprocess`/`os` 전송 명령·PEP 723 `.py.lock` 무결성, 전 `.html`/`.css`/`.js` 외부 CDN·`fetch`/`XMLHttpRequest`/`sendBeacon`, 및 셸 `curl`/`wget`·인라인 `node -e fetch` 호출을 정적 차단합니다(일반 `npm`/`pnpm`/`npx`/`node`는 허용). *(위협 모델 경계: R-E1은 실수 유출 방지용 `Accidental Leak Guard`이며 OS/컨테이너/에이전트 런타임 적대적 코드 격리(`Hostile Sandbox`)를 대체하지 않습니다.)*
3. **심층 개인정보 · 시크릿 스캔**: `.md`·`.csv`·`.json`·`.html`·`.txt` 전수 검사 — `.env` 비밀값 유출, API 토큰 패턴, 주민등록번호, 비마스킹 실 휴대전화 번호(`010-0000-XXXX` 합성 번호만 허용).
4. **법무·노무 면책 배너 (`⚠️ [AI 사전 점검 고지]`) 누락 검사**: `workspace/contracts/`, `exports/briefs/`(`ax-transition-brief` 제외), 계약·노무 검토 `exports/memos/` 문서 전수 확인.
5. **재무 · 영업 원장 CSV 수식 감사**: `supply_krw`/`vat_krw` 포함 원장의 중복 PK `0`건, `[공급가 × 10% == 부가세]` 및 `[공급가 + 부가세 == 합계]` 오차 `0원` 확인.
6. **`OKF v0.3` 지식함 엄격 검증 (`validate.py kb --strict`)**: `0 errors, 0 warnings` (`info`는 비차단).

---

## Stage 2. 독립 읽기 전용 서브에이전트 의미 감사 (Semantic Cross-Audit)

Stage 1이 `PASS`하면, 주요 의사결정 문서(`kb/decisions/`), 계약·노무 브리프(`exports/briefs/`), 대시보드 요약을 **작성 맥락이 분리된 읽기 전용 서브에이전트**에 위임해 교차 검증합니다:

- **Antigravity**: 빌트인 `research` 서브에이전트 호출 (`invoke_subagent`, TypeName=`research`)
- **OpenAI Codex**: 빌트인 `explorer` 읽기 전용 서브에이전트 위임
- **Claude Code**: 빌트인 `Explore` / 읽기 전용 `Task` 서브에이전트 위임

### 서브에이전트 전달 점검 프롬프트 기준
1. `kb/references/company-profile.md`의 협상 레드라인(`high_value_contract_krw`, `min_advance_pct`, `max_payment_days`, `max_daily_penalty_pct`, 원천 IP 유보)에서 벗어난 권고나 누락이 없는가?
2. 수치·날짜·거래처명이 원본 자료(`inbox/`, `workspace/`)와 모순되지 않는가?
3. 고위험 법무·노무 사안에 대해 AI가 자의적 확정 결론을 내리지 않고 `STOP_ESCALATE` 전문가 상담 브리프로 정확히 전환했는가?
4. 최종 보고는 대표님이 30초 만에 읽을 수 있는 **결론 3줄 우선 + 발견 사항(심각도별) + 즉시 수정 항목** 형식으로 제시합니다.
