---
name: voice-to-decision
description: "Extract transcripts locally (0% network, no API keys) from Apple Voice Memos (.m4a ISO BMFF tsrp atom) and meeting transcripts (.txt, .md, .srt, .vtt), then convert them into executive decisions (kb/decisions/ ADR), staff action directives (exports/memos/), and CEO pending follow-ups (kb/tracking/)."
---

# Voice to Decision — 통화·회의 녹음 → 의사결정 · 실행 지시문 · 미결 트래킹

외부 음성인식 API 키나 클라우드 전송(`0%`) 없이 로컬 파일에서 직접 대본을 추출하고, 경영진 결재에 바로 쓸 수 있는 **3종 산출물(확정 의사결정 ADR · 담당자 지시문 · 대표 직접 확인 대기 항목)**로 구조화하는 스킬입니다.

---

## 1. 결정론적 로컬 대본 추출 (`scripts/extract_voice.py`)

`inbox/`에 놓인 `.m4a`(아이폰·맥 음성메모 `tsrp` 아톰 내장 파일) 또는 `.txt`/`.md`/`.srt`/`.vtt` 녹취록에 대해 먼저 아래 스크립트를 실행합니다 (`UV_OFFLINE=1` 순수 표준 라이브러리):

```bash
UV_OFFLINE=1 uv run --no-cache --script .agents/skills/voice-to-decision/scripts/extract_voice.py \
  "inbox/체험샘플/샘플_통화메모_아이폰녹음.m4a" \
  --format json
```

- **Markdown 요약 출력이 필요할 때**: `--format markdown --out exports/memos/YYYY-MM-DD-transcript.md`
- **지원 입력**:
  - `.m4a` (Apple Voice Memos ISO BMFF `ftyp`/`moov`/`udta`/`meta`/`tsrp` UTF-8 JSON 대본, `mdat` 오디오 본문은 `seek`로 건너뛰어 대용량 녹음도 `O(1)` 메모리 처리)
  - *(체험 샘플 참고)*: `inbox/체험샘플/샘플_통화메모_아이폰녹음.m4a`는 저장소 경량화를 위해 오디오 트랙 없이 Apple 음성메모 대본 아톰(`tsrp`)만 담은 테스트 픽스처이므로, 일반 플레이어에서는 재생 소리가 없으나 `extract_voice.py`가 5개 발화를 정상 추출합니다.
  - `.txt`, `.md`, `.srt`, `.vtt` (`UTF-8 BOM` / `UTF-8` / `UTF-16` / `CP949` 자동 인코딩 판별 및 타임스탬프 정규화)
- **주의 (`tsrp` 대본이 없는 일반 `.m4a`인 경우)**: 스크립트가 `"status": "no_transcript"`를 반환하면 외부 API로 임의 전송하지 말고, 아이폰 음성메모 앱에서 대본을 먼저 생성하거나 클로바노트·삼성 녹음 `.txt` 사본을 `inbox/`에 넣어 달라고 안내합니다.

---

## 2. 3종 경영 산출물 분리 작성 절차

대본 추출이 완료되면 먼저 `kb/references/company-profile.md`와 관련 트랙(`explore-okf-knowledge`)을 조회한 뒤, 발화 내용을 아래 3개 축으로 명확히 분리합니다:

### ① 확정 의사결정 (ADR 초안 → `kb/decisions/YYYY-MM-DD-<slug>.md`)
- 이미 통화·회의에서 결론이 확정된 사항만 기록합니다(`OKF v0.1` `type: "Decision"`).
- 필수 구조: **결론 3줄 요약** + **`[① 배경·맥락 · ② 검토 선택지 · ③ 비용·리스크 트레이드오프 · ④ 확정 결정과 근거]`** + 원문 타임스탬프(`[00:06]`) 인용.
- `manage-okf-knowledge` 절차에 따라 `kb/decisions/index.md`와 `kb/log.md`를 원자적으로 동기화하고 `validate_okf.py kb` (`0 error(s), 0 warning(s)`)를 검증합니다.

### ② 담당자 전달용 실행 지시문 (`exports/memos/YYYY-MM-DD-<topic>-directive.md`)
- 담당자별로 **무엇을 · 어떤 기준으로 · 언제까지** 완료해야 하는지 바로 복사해 보낼 수 있는 비즈니스 한국어 지시문 초안을 작성합니다.
- 외부 메일·메신저 실제 발송은 절대 자동 수행하지 않고 대표님 최종 확인 후 전달하도록 안내합니다.

### ③ 대표 직접 확인·결정 대기 항목 (`kb/tracking/YYYY-MM-DD-work-tracking.md`)
- 아직 결론이 나지 않았거나 대표님이 직접 상대방과 통화·결재해야 하는 안건만 체크리스트로 분리해 최신 `kb/tracking/` 스냅샷에 기록합니다.
- 새 일자 스냅샷(`YYYY-MM-DD-work-tracking.md`)을 생성할 때는 반드시 `kb/tracking/index.md`와 `kb/log.md`를 함께 원자적으로 동기화하고 `validate_okf.py kb` (`0 error(s), 0 warning(s)`)를 확인합니다.

---

## 3. 보안 · 개인정보 안전선

- 통화·회의 대본에 불필요한 주민등록번호나 개인 휴대전화(합성 `010-0000-XXXX` 외)가 포함되어 있으면 `kb/`와 `exports/`에 기록할 때 즉시 마스킹 또는 제거합니다.
- 대본에서 계약 독소조항·고액 계약·노무 분쟁 징후가 감지되면 즉시 [`contract-labor-guard`](../contract-labor-guard/SKILL.md)로 연계 점검합니다.
