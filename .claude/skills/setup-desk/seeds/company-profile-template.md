---
type: "Reference"
title: <PROFILE_TITLE_YAML>
description: <PROFILE_DESC_YAML>
tags: ["reference", "company-profile", "redlines", "skill-roster"]
timestamp: "<ISO_DATE>T00:00:00Z"
generated:
  by: "process:provision-desk"
  at: "<ISO_DATE>T00:00:00Z"
desk_slug: "<DESK_SLUG>"
owner: <OWNER_NAME_YAML>
company_overview: <COMPANY_OVERVIEW_YAML>
high_value_contract_krw: <HIGH_VALUE_KRW>
min_advance_pct: 30
max_payment_days: 30
max_daily_penalty_pct: 0.25
retain_background_ip: true
---

# <PROFILE_TITLE>

## 1. 회사 및 대표자 개요 (Company & Executive Overview)

| 항목 | 설정 값 |
| :--- | :--- |
| **비서실 식별자 (Workspace)** | `<DESK_SLUG>` |
| **대표 / 사용자 (Owner)** | <OWNER_NAME> |
| **회사 · 조직 개요** | <COMPANY_OVERVIEW> |
| **초기 설정일** | `<ISO_DATE>` |

## 2. 계약 · 노무 협상 레드라인 (Contract & Labor Red-Lines)

| 기준 항목 | 정본 기준값 | 적용 원칙 |
| :--- | :--- | :--- |
| **고액 계약 전문가 에스컬레이션 기준 (`high_value_contract_krw`)** | `<HIGH_VALUE_KRW_FORMATTED>` | 기준액 이상 계약·장기 독점 계약은 자체 결론을 중단(`STOP_ESCALATE`)하고 변호사 상담 브리프 작성 |
| **최소 선금 비율 (`min_advance_pct`)** | `30%` | 용역·제작 계약 착수금 `30%` 미만 시 위험 경고 및 수정 협의안 제시 |
| **최대 대금 지급 기한 (`max_payment_days`)** | `30일` | 검수 완료 후 `30일` 초과 지급 조건(60일·90일·어음) 시 현금흐름 위험 경고 |
| **최대 지체상금률 (`max_daily_penalty_pct`)** | `일 0.25%` | 일 `0.25%` 초과 또는 상한 없는 지체상금 조항 감지 시 수정 협의안 제시 |
| **원천 지재권 유보 (`retain_background_ip`)** | `true` | 기존 보유 원천 기술·노하우·표준 템플릿의 일괄 양도 조항 금지 |
| **대표자 커스텀 레드라인** | <NEGOTIATION_REDLINES> | 계약·견적·외주 검토 시 최우선 대조 |

## 3. 활성 AI 참모 스킬 로스터 (Active Skill Roster)

`hire-role` 스킬로 새 직무(`role-<slug>`)를 채용하면 아래 표와 `kb/log.md`가 자동으로 함께 갱신됩니다.

<!-- ACTIVE_SKILL_ROSTER_START -->
| 스킬 식별자 (`name`) | 구분 | 핵심 역할 | 위치 |
| :--- | :---: | :--- | :--- |
<ACTIVE_SKILL_ROSTER_ROWS>
<!-- ACTIVE_SKILL_ROSTER_END -->
