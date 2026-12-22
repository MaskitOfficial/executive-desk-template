#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Contract 10-Clause Toxic Scanner, Labor 3.3% Calculator & STOP_ESCALATE Brief Generator.

100% stdlib, zero outbound data exfiltration (contract-labor-guard, executive-desk-template v1.1.0).
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

DISCLAIMER_MARKER = "⚠️ [AI 사전 점검 고지]"
DISCLAIMER_BANNER = (
    "> **⚠️ [AI 사전 점검 고지]**\n"
    "> 본 문서는 변호사법 제109조 · 공인노무사법 제27조 · 세무사법 준수를 위한 **경영진 내부 사전 점검 체크리스트**이며, "
    "법률·노무·세무 전문가의 정식 자문이나 유권해석이 아닙니다. 실제 계약 체결, 분쟁 대응, 인사 조치, 세무 신고 전에는 "
    "반드시 자격을 갖춘 변호사 · 공인노무사 · 세무사의 최종 검토를 받으시기 바랍니다."
)

DEFAULT_THRESHOLDS = {
    "high_value_contract_krw": 50_000_000,
    "min_advance_pct": 30,
    "max_payment_days": 30,
    "max_daily_penalty_pct": 0.25,
}

MAX_ZIP_ENTRY_BYTES = 50 * 1024 * 1024
MAX_ZIP_COMPRESS_RATIO = 100.0
TEXT_EXTENSIONS = {".md", ".txt", ".csv", ".tsv", ".json", ".html", ".htm", ".log", ""}
OFFICE_XML_EXTENSIONS = {".docx", ".hwpx"}

LEGAL_HARD_TRIGGERS: list[tuple[str, re.Pattern[str]]] = [
    ("주주간계약(SHA)", re.compile(r"주주\s*간\s*계약|\bSHA\b(?!-?\d)|shareholders?'?\s+agreements?", re.IGNORECASE)),
    ("신주인수·투자계약", re.compile(r"신주인수계약|투자계약|전환사채|상환전환우선주")),
    ("인수합병(M&A)", re.compile(r"인수합병|\bM&A\b|영업양수도", re.IGNORECASE)),
    ("장기 독점·전속 계약", re.compile(r"(?:[3-9]|\d{2,})\s*년[^\n.]{0,25}?(?:독점|전속)|장기\s*독점")),
    (
        "내용증명·가압류·고소·강제집행",
        re.compile(
            r"내용증명|가압류|가처분|형사고소|고소장|고발장|강제집행|지급명령|중재\s*신청"
            r"|(?<![가-힣])(?:고소|고발)(?![가-힣])|(?<![가-힣])고소(?:를|하|당|했|할|예정)"
            r"|(?<![가-힣])고발(?:을|하|당|했|할|예정)"
        ),
    ),
    ("지식재산권 침해 분쟁", re.compile(r"지식재산권\s*침해\s*분쟁|특허\s*침해\s*소송|저작권\s*침해\s*분쟁")),
    ("소송·법적 분쟁", re.compile(r"소송\s*제기|소송이\s*제기|소송\s*대응|민사소송|형사소송|소장\s*접수|피소|\blawsuits?\b|\blitigations?\b", re.IGNORECASE)),
]

LABOR_HARD_TRIGGERS: list[tuple[str, re.Pattern[str]]] = [
    (
        "해고·부당해고·권고사직",
        re.compile(r"부당\s*해고|권고\s*사직|징계\s*해고|정리\s*해고|(?<![가-힣])해고|wrongful\s+termination|unfair\s+dismissal", re.IGNORECASE),
    ),
    ("징계·감봉·정직", re.compile(r"징계위원회|징계\s*처분|징계|감봉|정직\s*처분")),
    (
        "임금체불·퇴직금 분쟁",
        re.compile(
            r"임금\s*체불|체불\s*임금"
            r"|퇴직금[을이가]?\s*(?:[^\n.]{0,15}?)?(?:미지급|체불|지연|밀림|밀렸|안\s*주|못\s*(?:받|주|줬))"
            r"|급여[를이가]?\s*(?:[^\n.]{0,15}?)?(?:미지급|체불|지연|밀림|밀렸)"
            r"|월급[이가을]?\s*(?:[^\n.]{0,15}?)?(?:미지급|체불|밀림|밀렸|안\s*주|못\s*(?:받|주|줬))"
            r"|체불|unpaid\s+wages?",
            re.IGNORECASE,
        ),
    ),
    ("산업재해(산재)", re.compile(r"산업재해|산재\s*신청|산재\s*처리|(?<![가-힣])산재(?!되|해|하|한|된)")),
    ("직장 내 괴롭힘·성희롱", re.compile(r"직장\s*내\s*괴롭힘|성희롱")),
    ("노동위원회·노동청 진정", re.compile(r"노동위원회|고용노동부\s*진정|노동청\s*진정")),
    ("위장도급·불법파견", re.compile(r"위장도급|불법파견")),
]

TAX_HARD_TRIGGERS: list[tuple[str, re.Pattern[str]]] = [
    ("세무조사 대응", re.compile(r"세무\s*조사")),
    ("조세불복·경정청구·조세심판", re.compile(r"조세\s*불복|경정\s*청구|조세\s*심판|과세전적부심사")),
    ("비상장주식 평가·가업승계·증여세 분쟁", re.compile(r"비상장\s*주식\s*평가|가업\s*승계|증여세\s*분쟁|상속세\s*분쟁")),
    ("가공·허위 세금계산서", re.compile(r"가공\s*세금계산서|허위\s*세금계산서|자료상")),
]

HANGUL_DIGITS = {
    "영": 0, "공": 0,
    "일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "륙": 6, "칠": 7, "팔": 8, "구": 9,
    "壹": 1, "貳": 2, "參": 3, "肆": 4, "伍": 5, "陸": 6, "柒": 7, "捌": 8, "玖": 9,
}
SMALL_UNITS = {"십": 10, "백": 100, "천": 1000, "拾": 10, "百": 100, "千": 1000}
BIG_UNITS = {"만": 10_000, "억": 100_000_000, "조": 1_000_000_000_000, "萬": 10_000, "億": 100_000_000}
HANGUL_AMOUNT_RE = re.compile(
    r"(?:금\s*)?([0-9,.일이삼사오육륙칠팔구영공壹貳參肆伍陸柒捌玖십백천만억조拾百千萬億\s]{1,40}?)\s*원(?:정)?"
)
VAT_INCLUSIVE_PAREN_RE = re.compile(r"\([^)]*(?:부가세\s*포함|부가가치세\s*포함|VAT\s*포함)[^)]*\)", re.IGNORECASE)
AMOUNT_LABEL_RE = re.compile(r"계약\s*금액|용역\s*대금|용역\s*비|계약\s*총액|공급\s*가액|총\s*계약|총\s*대금")


def load_thresholds(profile_path: Path | None) -> dict[str, Any]:
    thresholds = dict(DEFAULT_THRESHOLDS)
    if profile_path is None or not profile_path.is_file():
        return thresholds
    text = profile_path.read_text(encoding="utf-8-sig", errors="replace")
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip()
            if "#" in v and not (v.startswith('"') or v.startswith("'")):
                v = v.split("#", 1)[0].strip()
            v = v.strip('"').strip("'")
            if k == "high_value_contract_krw":
                cleaned = re.sub(r"[₩￦,\s원]", "", v)
                try:
                    thresholds[k] = int(cleaned)
                except ValueError:
                    print(f"[WARN] company-profile.md의 {k} 값을 정수로 파싱하지 못해 기본값을 사용합니다: {v!r}", file=sys.stderr)
            elif k in {"min_advance_pct", "max_payment_days"}:
                cleaned = re.sub(r"[%일,\s]", "", v)
                try:
                    thresholds[k] = int(float(cleaned))
                except ValueError:
                    print(f"[WARN] company-profile.md의 {k} 값을 파싱하지 못해 기본값을 사용합니다: {v!r}", file=sys.stderr)
            elif k == "max_daily_penalty_pct":
                cleaned = re.sub(r"[%,\s]", "", v)
                try:
                    thresholds[k] = float(cleaned)
                except ValueError:
                    print(f"[WARN] company-profile.md의 {k} 값을 파싱하지 못해 기본값을 사용합니다: {v!r}", file=sys.stderr)
    return thresholds


def _extract_xml_zip_text(path: Path, ext: str) -> str:
    paragraphs: list[str] = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            if ext == ".docx":
                targets = [n for n in zf.namelist() if n == "word/document.xml"]
            else:
                targets = sorted(
                    n for n in zf.namelist()
                    if n.startswith("Contents/section") and n.endswith(".xml")
                )
            if not targets:
                raise ValueError(f"{ext} 문서 내부에서 본문 XML을 찾을 수 없습니다.")
            for name in targets:
                info = zf.getinfo(name)
                if info.file_size > MAX_ZIP_ENTRY_BYTES:
                    raise ValueError(f"{name} 항목 크기({info.file_size:,}B)가 안전 한도(50MB)를 초과합니다.")
                if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_ZIP_COMPRESS_RATIO:
                    raise ValueError(f"{name} 압축 비율이 안전 한도를 초과합니다.")
                with zf.open(info, "r") as stream:
                    buf: list[str] = []
                    for _event, elem in ET.iterparse(stream, events=("end",)):
                        tag = elem.tag.split("}", 1)[-1].lower()
                        if tag == "t" and elem.text:
                            buf.append(elem.text)
                        elif tag in ("p", "tr") and buf:
                            line = "".join(buf).strip()
                            if line:
                                paragraphs.append(line)
                            buf.clear()
                        elem.clear()
                    if buf:
                        line = "".join(buf).strip()
                        if line:
                            paragraphs.append(line)
    except (zipfile.BadZipFile, ET.ParseError, OSError) as exc:
        raise ValueError(f"{ext} 문서 파싱에 실패했습니다: {exc}") from exc
    return "\n".join(paragraphs)


def read_document_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in OFFICE_XML_EXTENSIONS:
        text = _extract_xml_zip_text(path, ext)
        if not text.strip():
            raise ValueError(f"{ext} 문서에서 읽을 수 있는 텍스트를 추출하지 못했습니다.")
        return text

    if ext not in TEXT_EXTENSIONS:
        raise ValueError(
            f"지원하지 않는 파일 형식({ext})입니다. 텍스트/마크다운(.md, .txt, .csv) 또는 .docx/.hwpx로 변환해 점검하세요."
        )

    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = raw.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise ValueError(f"UTF-16 문서 디코딩에 실패했습니다: {exc}") from exc
    else:
        if b"\x00" in raw:
            raise ValueError("바이너리(NUL 바이트 포함) 파일은 텍스트 계약서로 점검할 수 없습니다.")
        decoded: str | None = None
        for enc in ("utf-8-sig", "utf-8", "cp949"):
            try:
                decoded = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if decoded is None:
            fallback = raw.decode("utf-8", errors="replace")
            if len(fallback) > 0 and (fallback.count("\ufffd") / len(fallback)) > 0.01:
                raise ValueError("텍스트 인코딩이 손상되어 계약서 본문을 안전하게 판독할 수 없습니다.")
            text = fallback
        else:
            text = decoded

    if text and (text.count("\ufffd") / len(text)) > 0.01:
        raise ValueError("문서 텍스트에 판독 불가 문자 비율이 1%를 초과합니다.")
    return text


def parse_korean_number_phrase(phrase: str) -> int | None:
    s = phrase.replace(",", "").strip()
    if not s:
        return None
    # Reject strings containing stray non-numeral characters
    tokens = re.findall(
        r"\d+(?:\.\d+)?|[일이삼사오육륙칠팔구영공壹貳參肆伍陸柒捌玖]|[십백천만억조拾百千萬億]",
        s,
    )
    if not tokens:
        return None
    if "".join(tokens) != re.sub(r"\s+", "", s):
        return None

    has_big_or_small = any(t in SMALL_UNITS or t in BIG_UNITS for t in tokens)
    if not has_big_or_small:
        if len(tokens) == 1 and re.fullmatch(r"\d+", tokens[0]):
            return int(tokens[0])
        return None

    total = 0.0
    section = 0.0
    current_num: float | None = None

    for tok in tokens:
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            if current_num is not None:
                return None
            current_num = float(tok)
        elif tok in HANGUL_DIGITS:
            d = float(HANGUL_DIGITS[tok])
            if current_num is not None:
                return None
            current_num = d
        elif tok in SMALL_UNITS:
            unit = SMALL_UNITS[tok]
            val = 1.0 if current_num is None else current_num
            section += val * unit
            current_num = None
        elif tok in BIG_UNITS:
            unit = BIG_UNITS[tok]
            sec_val = section + (current_num if current_num is not None else 0.0)
            if sec_val == 0.0:
                sec_val = 1.0
            total += sec_val * unit
            section = 0.0
            current_num = None

    total += section + (current_num if current_num is not None else 0.0)
    result = int(round(total))
    return result if result >= 100_000 else None


def extract_contract_amount_krw(text: str) -> tuple[int | None, bool]:
    candidates: list[tuple[int, int]] = []  # (priority, amount_krw)
    saw_amount_label = False

    for raw_line in text.splitlines():
        has_label = bool(AMOUNT_LABEL_RE.search(raw_line))
        if has_label:
            saw_amount_label = True
        priority = 2 if (has_label or re.search(r"보수|대금", raw_line)) else 1

        # Prefer supply price when VAT-inclusive total is also written in parentheses
        line = raw_line
        if re.search(r"부가(?:가치)?세\s*별도|공급\s*가액", raw_line):
            stripped_vat = VAT_INCLUSIVE_PAREN_RE.sub("", raw_line)
            if stripped_vat.strip():
                line = stripped_vat

        # Pattern A: numeric KRW with 원/KRW suffix OR ₩/￦/KRW prefix
        for m in re.finditer(r"(?<![0-9-])(\d{1,3}(?:,\d{3})+|\d{6,})\s*(?:원|KRW\b)", line, re.IGNORECASE):
            amt = int(m.group(1).replace(",", ""))
            if amt >= 100_000:
                candidates.append((priority, amt))

        for m in re.finditer(r"(?:₩|￦|\bKRW\s*)(\d{1,3}(?:,\d{3})+|\d{6,})(?!\d)", line, re.IGNORECASE):
            amt = int(m.group(1).replace(",", ""))
            if amt >= 100_000:
                candidates.append((priority, amt))

        # Pattern B: Hangul / mixed Korean numerals (금 일억원정, 금 육천만원정, 1억 2천 5백만 원)
        for m in HANGUL_AMOUNT_RE.finditer(line):
            parsed = parse_korean_number_phrase(m.group(1))
            if parsed is not None and parsed >= 100_000:
                candidates.append((priority, parsed))

    if not candidates:
        return None, saw_amount_label
    max_prio = max(p for p, _ in candidates)
    return max(amt for p, amt in candidates if p == max_prio), False


def find_evidence_line(text: str, pattern: re.Pattern[str]) -> str:
    for line in text.splitlines():
        if pattern.search(line):
            return line.strip()[:160]
    m = pattern.search(text)
    return m.group(0).strip()[:160] if m else ""


def detect_high_risk_triggers(
    text: str,
    detected_amount_krw: int | None,
    thresholds: dict[str, Any],
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    legal_hits: list[dict[str, str]] = []
    labor_hits: list[dict[str, str]] = []
    tax_hits: list[dict[str, str]] = []

    for label, pat in LEGAL_HARD_TRIGGERS:
        if pat.search(text):
            legal_hits.append({"domain": "legal", "trigger": label, "evidence": find_evidence_line(text, pat)})

    # Bare "소송" only when NOT inside standard court jurisdiction clause ("관할")
    if not any(h["trigger"] == "소송·법적 분쟁" for h in legal_hits):
        for line in text.splitlines():
            if "소송" in line and not re.search(r"관할|법원", line):
                legal_hits.append({"domain": "legal", "trigger": "소송·법적 분쟁", "evidence": line.strip()[:160]})
                break

    threshold_krw = int(thresholds["high_value_contract_krw"])
    if detected_amount_krw is not None and detected_amount_krw >= threshold_krw:
        legal_hits.append(
            {
                "domain": "legal",
                "trigger": f"고액 계약 기준 초과 ({detected_amount_krw:,}원 >= {threshold_krw:,}원)",
                "evidence": f"계약금액 {detected_amount_krw:,}원이 회사 레드라인 기준({threshold_krw:,}원) 이상입니다.",
            }
        )

    for label, pat in LABOR_HARD_TRIGGERS:
        if pat.search(text):
            labor_hits.append({"domain": "labor", "trigger": label, "evidence": find_evidence_line(text, pat)})

    # Worker misclassification cluster: freelancer/3.3% + >= 2 subordination signs
    if re.search(r"3\.3%|프리랜서|업무\s*위탁|외주\s*계약", text):
        sub_signs: list[str] = []
        if re.search(r"출퇴근|09:00|18:00|정시\s*출근|지정\s*장소\s*상주|상주\s*근무", text):
            sub_signs.append("고정 출퇴근·근무장소 지정")
        if re.search(r"겸업\s*금지|전속\s*계약|타사\s*업무\s*금지", text):
            sub_signs.append("겸업 금지·전속성")
        if re.search(r"근태\s*관리|직접\s*업무\s*지시|매일\s*보고|업무\s*결재", text):
            sub_signs.append("직접 지휘·감독 및 근태 관리")
        if len(sub_signs) >= 2:
            labor_hits.append(
                {
                    "domain": "labor",
                    "trigger": "프리랜서 근로자성 오분류 고위험 징후",
                    "evidence": f"감지 징후({len(sub_signs)}건): {', '.join(sub_signs)}",
                }
            )

    for label, pat in TAX_HARD_TRIGGERS:
        if pat.search(text):
            tax_hits.append({"domain": "tax", "trigger": label, "evidence": find_evidence_line(text, pat)})

    return legal_hits, labor_hits, tax_hits


def scan_ten_toxic_clauses(text: str, thresholds: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    min_adv = int(thresholds["min_advance_pct"])
    max_days = int(thresholds["max_payment_days"])
    max_pen = float(thresholds["max_daily_penalty_pct"])

    # C01: 선금 부재 / 기준 미달 (both noun-first and Korean SOV rate-first)
    c01_no_adv = re.compile(
        r"선금\s*없이|선급금\s*없이|착수금\s*없이|선금\s*\*{0,2}0\*{0,2}\s*%|선급금\s*\*{0,2}0\*{0,2}\s*%|전액\s*잔금"
    )
    c01_pct_pats = [
        re.compile(r"(?:선금|선급금|착수금)[^\n.]{0,25}?\*{0,2}(\d+)\*{0,2}\s*%"),
        re.compile(r"\*{0,2}(\d+)\*{0,2}\s*%[^\n.]{0,20}?(?:선금|선급금|착수금)"),
    ]
    if c01_no_adv.search(text):
        findings.append(
            {
                "clause_id": "C01",
                "title": "선금(착수금) 부재",
                "severity": "HIGH",
                "evidence": find_evidence_line(text, c01_no_adv),
                "recommendation": f"착수 시 계약금액의 최소 {min_adv}% 이상 선금(착수금) 지급 조항을 추가하세요.",
            }
        )
    else:
        low_adv: tuple[int, re.Pattern[str]] | None = None
        for pat in c01_pct_pats:
            for m in pat.finditer(text):
                pct = int(m.group(1))
                if pct < min_adv and (low_adv is None or pct < low_adv[0]):
                    low_adv = (pct, pat)
        if low_adv is not None:
            findings.append(
                {
                    "clause_id": "C01",
                    "title": f"선금 비율 기준 미달 ({low_adv[0]}% < {min_adv}%)",
                    "severity": "MEDIUM",
                    "evidence": find_evidence_line(text, low_adv[1]),
                    "recommendation": f"선금 비율을 당사 기준인 {min_adv}% 이상으로 상향 협의하세요.",
                }
            )

    # C02: 지급기한 초과 / 어음 지급
    c02_days = re.compile(r"(?:검수|납품|청구|세금계산서|완료)[^\n.]{0,35}?\*{0,2}(\d+)\*{0,2}\s*일\s*(?:이내|후|뒤)")
    c02_bill = re.compile(r"어음\s*(?:으로\s*)?지급|약속어음")
    days_hit: tuple[int, str] | None = None
    for m in c02_days.finditer(text):
        d_val = int(m.group(1))
        if d_val > max_days and (days_hit is None or d_val > days_hit[0]):
            days_hit = (d_val, m.group(0))
    if days_hit or c02_bill.search(text):
        ev = find_evidence_line(text, c02_days if days_hit else c02_bill)
        detail = f"지급기한 초과 ({days_hit[0]}일 > {max_days}일)" if days_hit else "어음 지급 조건"
        findings.append(
            {
                "clause_id": "C02",
                "title": f"대금 지급 조건 불리 — {detail}",
                "severity": "HIGH",
                "evidence": ev,
                "recommendation": f"검수 완료 후 {max_days}일 이내 현금 계좌이체 조건으로 수정하고 어음 지급 문구를 삭제하세요.",
            }
        )

    # C03: 검수 모호 / 무제한 무상 수정
    c03_pat = re.compile(
        r"무제한\s*(?:무상\s*)?수정|횟수\s*제한\s*없|횟수에\s*제한\s*없이|만족할\s*때까지\s*(?:무상으로\s*)?수정|검수\s*기간을\s*두지\s*않"
    )
    if c03_pat.search(text):
        findings.append(
            {
                "clause_id": "C03",
                "title": "무제한·무상 수정 및 검수 기준 모호",
                "severity": "HIGH",
                "evidence": find_evidence_line(text, c03_pat),
                "recommendation": "검수 기간(예: 납품 후 10영업일 이내 미통보 시 합격 간주)과 무상 수정 횟수(예: 과업 범위 내 2회) 상한을 명시하세요.",
            }
        )

    # C04: 원천 지재권 / 템플릿 일체 무상 양도
    c04_pat = re.compile(
        r"(?:원천\s*기술|기존\s*보유|표준\s*템플릿|템플릿|프레임워크|사전\s*보유)[^\n.]{0,55}?(?:양도|귀속)"
        r"|지식재산권\s*일체[^\n.]{0,35}?(?:무상\s*양도|갑에게\s*귀속)"
    )
    if c04_pat.search(text):
        findings.append(
            {
                "clause_id": "C04",
                "title": "기존 원천 기술·템플릿 포함 지식재산권 일체 양도",
                "severity": "CRITICAL",
                "evidence": find_evidence_line(text, c04_pat),
                "recommendation": "신규 제작 산출물과 기존 보유 원천 기술·템플릿(Background IP)을 분리해 원천 기술은 당사 유보 및 사용권 부여로 수정하세요.",
            }
        )

    # C05: 과도한 지체상금률 (supports both noun-first and Korean SOV rate-first + Markdown bold)
    c05_pct_pats = [
        re.compile(r"(?:지체상금|지연배상)[^\n.]{0,55}?\*{0,2}(\d+(?:\.\d+)?)\*{0,2}\s*%"),
        re.compile(r"\*{0,2}(\d+(?:\.\d+)?)\*{0,2}\s*%[^\n.]{0,45}?(?:지체상금|지연배상)"),
    ]
    c05_permille_pats = [
        re.compile(r"(?:지체상금|지연배상)[^\n.]{0,55}?1,?000\s*분의\s*\*{0,2}(\d+(?:\.\d+)?)\*{0,2}"),
        re.compile(r"1,?000\s*분의\s*\*{0,2}(\d+(?:\.\d+)?)\*{0,2}[^\n.]{0,45}?(?:지체상금|지연배상)"),
    ]
    pen_hit: float | None = None
    pen_ev = ""
    for pat in c05_pct_pats:
        for m in pat.finditer(text):
            val = float(m.group(1))
            if max_pen < val <= 5.0 and (pen_hit is None or val > pen_hit):
                pen_hit = val
                pen_ev = find_evidence_line(text, pat)
    for pat in c05_permille_pats:
        for m in pat.finditer(text):
            val = float(m.group(1)) / 10.0
            if val > max_pen and (pen_hit is None or val > pen_hit):
                pen_hit = val
                pen_ev = find_evidence_line(text, pat)
    if pen_hit is not None:
        findings.append(
            {
                "clause_id": "C05",
                "title": f"과도한 지체상금률 (일 {pen_hit}% > 기준 {max_pen}%)",
                "severity": "HIGH",
                "evidence": pen_ev,
                "recommendation": f"지체상금률을 일 {max_pen}% 이하(1,000분의 2.5 이내)로 낮추고 총 지체상금 상한(예: 계약금액의 10%)을 명시하세요.",
            }
        )

    # C06: 일방적 임의 해지 / 과도한 위약벌 (noun-first & Korean SOV rate-first)
    c06_pat = re.compile(
        r"언제든지\s*일방적으로\s*해지|사유를?\s*불문하고\s*해지|기지급\s*대금\s*전액\s*반환"
        r"|위약벌로\s*계약금액의\s*\*{0,2}(?:[3-9]\d|100)\*{0,2}\s*%"
        r"|계약금액의\s*\*{0,2}(?:[3-9]\d|100)\*{0,2}\s*%[^\n.]{0,25}?위약벌"
    )
    if c06_pat.search(text):
        findings.append(
            {
                "clause_id": "C06",
                "title": "일방적 임의 해지 또는 과도한 위약벌",
                "severity": "HIGH",
                "evidence": find_evidence_line(text, c06_pat),
                "recommendation": "해지 시 기성고 정산 의무를 명시하고, 일방적 임의 해지 및 과도한 위약벌 조항을 상호 대등한 시정 최고(14일) 절차로 변경하세요.",
            }
        )

    # C07: 손해배상 상한 미설정 / 무제한·간접손해 배상
    c07_pat = re.compile(
        r"손해배상\s*상한을?\s*두지\s*않|상한\s*없이\s*배상|무제한\s*(?:배상|책임)"
        r"|간접[·,\s]*특별\s*손해[^\n.]{0,25}?(?:포함|배상)|한도\s*없이\s*전액\s*배상"
    )
    if c07_pat.search(text):
        findings.append(
            {
                "clause_id": "C07",
                "title": "손해배상 상한 미설정 및 무제한·간접손해 배상",
                "severity": "CRITICAL",
                "evidence": find_evidence_line(text, c07_pat),
                "recommendation": "고의·중과실 외 통상손해에 한해 계약금액(또는 기지급 대금) 범위 내로 손해배상 총액 상한을 설정하고 간접·특별손해를 제외하세요.",
            }
        )

    # C08: 과도한 경업금지 / 독점 구속
    c08_pat = re.compile(r"경업\s*금지|동종\s*업계[^\n.]{0,30}?(?:거래할\s*수\s*없|금지)|독점\s*공급\s*의무")
    if c08_pat.search(text):
        findings.append(
            {
                "clause_id": "C08",
                "title": "과도한 경업금지 또는 독점 구속",
                "severity": "MEDIUM",
                "evidence": find_evidence_line(text, c08_pat),
                "recommendation": "영업 자유를 과도하게 제한하는 광범위 경업금지를 삭제하고 비밀유지 의무(NDA) 범위로 한정하세요.",
            }
        )

    # C09: 불리한 자동갱신
    c09_pat = re.compile(
        r"자동\s*(?:연장|갱신)[^\n.]{0,50}?(?:90일|3개월|6개월)|(?:90일|3개월|6개월)[^\n.]{0,30}?통보하지\s*않으면\s*자동"
    )
    if c09_pat.search(text):
        findings.append(
            {
                "clause_id": "C09",
                "title": "불리한 장기 자동갱신 및 조기 해지통보 조건",
                "severity": "MEDIUM",
                "evidence": find_evidence_line(text, c09_pat),
                "recommendation": "서면 합의 갱신으로 전환하거나, 자동갱신 시 해지 통보 기한을 만료 30일 전으로 단축하세요.",
            }
        )

    # C10: 불리한 전속 관할 / 해외 중재
    c10_pat = re.compile(r"갑의\s*(?:본점\s*)?소재지[^\n.]{0,25}?전속\s*관할|해외\s*중재|싱가포르\s*국제중재|ICC\s*중재")
    if c10_pat.search(text):
        findings.append(
            {
                "clause_id": "C10",
                "title": "일방에 불리한 전속 관할 또는 해외 중재",
                "severity": "LOW",
                "evidence": find_evidence_line(text, c10_pat),
                "recommendation": "민사소송법상 관할 법원 또는 서울중앙지방법원 합의 관할로 중립화하세요.",
            }
        )

    return findings


def calc_33_withholding(gross_krw: int) -> dict[str, Any]:
    income_tax_krw = ((gross_krw * 3) // 100) // 10 * 10
    local_tax_krw = (income_tax_krw // 10) // 10 * 10
    withholding_total_krw = income_tax_krw + local_tax_krw
    net_pay_krw = gross_krw - withholding_total_krw
    return {
        "status": "ok",
        "mode": "calc_33",
        "gross_krw": gross_krw,
        "income_tax_krw": income_tax_krw,
        "local_tax_krw": local_tax_krw,
        "withholding_total_krw": withholding_total_krw,
        "net_pay_krw": net_pay_krw,
        "formula_note": "국고금관리법 제47조 원단위 절사 적용 (소득세 3.0% 10원 미만 절사 + 지방소득세 = 소득세의 10% 10원 미만 절사)",
        "worker_misclassification_checklist": [
            "출퇴근 시간과 근무 장소가 회사 규정에 따라 고정되어 있지 않은가?",
            "회사가 업무 수행 과정에 구체적·지속적 지휘·감독을 하지 않는가?",
            "타사 프로젝트 병행(겸업)을 금지하거나 전속 근무를 강제하지 않는가?",
            "작업 도구·장비·비용을 프리랜서가 독립적으로 부담하는가?",
            "보수가 근로의 대가(고정 월급)가 아닌 결과물·과업 달성 대가인가?",
        ],
        "disclaimer": DISCLAIMER_BANNER,
    }


def resolve_specialist(legal_hits: list[Any], labor_hits: list[Any], tax_hits: list[Any]) -> str | None:
    has_l = bool(legal_hits)
    has_r = bool(labor_hits)
    has_t = bool(tax_hits)
    if has_l and has_r and has_t:
        return "multi-specialist"
    if has_l and has_r:
        return "both"
    if has_l and has_t:
        return "lawyer-and-tax-accountant"
    if has_r and has_t:
        return "labor-attorney-and-tax-accountant"
    if has_l:
        return "lawyer"
    if has_r:
        return "labor-attorney"
    if has_t:
        return "tax-accountant"
    return None


def unique_brief_path(brief_dir: Path, base_stem: str) -> Path:
    candidate = brief_dir / f"{base_stem}.md"
    if not candidate.exists():
        return candidate
    idx = 2
    while True:
        candidate = brief_dir / f"{base_stem}-{idx}.md"
        if not candidate.exists():
            return candidate
        idx += 1


def render_specialist_brief(result: dict[str, Any], source_label: str, iso_date: str) -> str:
    specialist = result.get("specialist") or "lawyer"
    target_title = {
        "lawyer": "변호사 법률 검토 상담 브리프",
        "labor-attorney": "공인노무사 노무 자문 상담 브리프",
        "tax-accountant": "세무사 세무 검토 상담 브리프",
        "both": "변호사 · 공인노무사 합동 검토 상담 브리프",
        "lawyer-and-tax-accountant": "변호사 · 세무사 합동 검토 상담 브리프",
        "labor-attorney-and-tax-accountant": "공인노무사 · 세무사 합동 검토 상담 브리프",
        "multi-specialist": "변호사 · 공인노무사 · 세무사 합동 검토 상담 브리프",
    }.get(specialist, "전문가 상담 브리프")

    lines = [
        f"# {iso_date} {target_title}",
        "",
        DISCLAIMER_BANNER,
        "",
        "## 1. 핵심 요약 (3줄 결론)",
        "",
        f"- **검토 대상**: `{source_label}`",
        f"- **판정 상태**: **`{result['verdict']}`** (권장 전문가: `{specialist}`)",
        f"- **감지 사유**: 고위험 트리거 `{len(result['high_risk_triggers'])}`건, 독소조항 체크 `{result['findings_count']}`건",
        "",
        "## 2. 고위험 Red-Line 감지 내역 (`STOP_ESCALATE` 사유)",
        "",
    ]

    if result["high_risk_triggers"]:
        for idx, hit in enumerate(result["high_risk_triggers"], 1):
            lines.append(f"{idx}. **[{hit['domain'].upper()}] {hit['trigger']}** — 근거: `{hit['evidence']}`")
    else:
        lines.append("- 고위험 즉시 중단 사유는 감지되지 않았으나, 요청에 따라 전문가 검토 브리프를 작성했습니다.")

    lines.extend(["", "## 3. 10대 독소조항 사전 점검 표", ""])
    if result["findings"]:
        lines.append("| 코드 | 항목 | 위험도 | 원문 근거 | 사전 수정 방향 |")
        lines.append("| :---: | :--- | :---: | :--- | :--- |")
        for f in result["findings"]:
            ev = f["evidence"].replace("|", "\\|")
            rec = f["recommendation"].replace("|", "\\|")
            lines.append(f"| `{f['clause_id']}` | {f['title']} | **{f['severity']}** | {ev} | {rec} |")
    else:
        lines.append("- 자동 패턴 스캔 기준 추가 독소조항은 감지되지 않았습니다.")

    lines.extend(
        [
            "",
            "## 4. 전문가에게 확인할 5대 핵심 질문",
            "",
            "1. 위 감지된 고위험 사안 및 독소조항 중 서명·실행 전 반드시 삭제하거나 문구를 교체해야 할 최우선 조항은 무엇입니까?",
            "2. 상대방이 전면 삭제를 거부할 경우 법적·세무적 리스크를 허용 가능한 수준으로 통제할 대체 문구(손해배상 상한, 원천 IP 유보, 검수 간주 등)는 무엇입니까?",
            "3. 본 사안과 관련해 우리 회사가 사전에 확보해 두어야 할 서면 증빙(이메일 합의, 검수 확인서, 정산 내역 등)은 무엇입니까?",
            "4. 계약 불이행·분쟁·노무·세무 이슈가 현실화될 경우 예상되는 최대 재무적·법적 노출 규모는 어느 정도입니까?",
            "5. 향후 유사 계약·인사·세무 건의 재발 방지를 위해 우리 회사 표준 계약서·규정에 반영할 필수 조항은 무엇입니까?",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description=(
            "Contract 10-Clause Toxic Scanner, Labor 3.3%% Calculator & STOP_ESCALATE Brief Generator "
            "(100%% stdlib, No Outbound Data Exfiltration)."
        )
    )
    parser.add_argument("--file", type=Path, default=None, help="Contract or labor document file (.md/.txt/.docx/.hwpx) to screen.")
    parser.add_argument("--text", type=str, default=None, help="Inline text to screen.")
    parser.add_argument("--profile", type=Path, default=None, help="Path to kb/references/company-profile.md.")
    parser.add_argument("--contract-amount", type=int, default=None, help="Explicit contract amount in KRW.")
    parser.add_argument("--emit-brief", type=Path, default=None, help="Write specialist consultation brief to this path.")
    parser.add_argument("--brief-dir", type=Path, default=None, help="Directory to auto-write brief on STOP_ESCALATE.")
    parser.add_argument("--date", type=str, default=None, help="ISO date YYYY-MM-DD (defaults to today).")
    parser.add_argument("--calc-33", type=str, default=None, help="Calculate exact 3.3%% withholding for gross KRW.")
    parser.add_argument("--verify-disclaimer", type=Path, default=None, help="Verify mandatory disclaimer banner in file.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON (default for screening/calc).")
    args = parser.parse_args()

    # Validate --date strictly to prevent path traversal
    if args.date is not None:
        try:
            iso_date = datetime.date.fromisoformat(args.date.strip()).isoformat()
        except ValueError:
            print(f"[FAIL] --date 형식이 올바르지 않습니다 (YYYY-MM-DD 필요): {args.date!r}", file=sys.stderr)
            return 1
    else:
        iso_date = datetime.date.today().isoformat()

    # Mode 1: Disclaimer verifier
    if args.verify_disclaimer is not None:
        target = args.verify_disclaimer.expanduser().resolve()
        if not target.is_file():
            payload = {"status": "fail", "file": str(target), "has_disclaimer": False, "error": "File not found."}
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 1
        try:
            content = read_document_text(target)
        except ValueError as exc:
            payload = {"status": "fail", "file": str(target), "has_disclaimer": False, "error": str(exc)}
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 1
        stripped = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)
        ok = DISCLAIMER_MARKER in stripped
        payload = {
            "status": "ok" if ok else "fail",
            "file": str(target),
            "has_disclaimer": ok,
            "required_marker": DISCLAIMER_MARKER,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    # Mode 2: 3.3% Withholding calculator
    if args.calc_33 is not None:
        raw_num = re.sub(r"[,\s원₩￦]", "", args.calc_33)
        if not re.fullmatch(r"[0-9]+", raw_num):
            print(f"[FAIL] 유효한 정수 금액이 아닙니다 (0 이상의 ASCII 숫자만 허용): {args.calc_33!r}", file=sys.stderr)
            return 1
        print(json.dumps(calc_33_withholding(int(raw_num)), ensure_ascii=False, indent=2))
        return 0

    # Mode 3: Contract & Labor Screening
    if args.file is None and args.text is None:
        print("[FAIL] --file, --text, --calc-33, 또는 --verify-disclaimer 중 하나를 지정하세요.", file=sys.stderr)
        return 1

    if args.file is not None:
        src_path = args.file.expanduser().resolve()
        if not src_path.is_file():
            print(f"[FAIL] 대상 파일을 찾을 수 없습니다: {src_path}", file=sys.stderr)
            return 1
        try:
            text = read_document_text(src_path)
        except ValueError as exc:
            err_payload = {
                "status": "error",
                "source": src_path.name,
                "verdict": "UNREADABLE",
                "error": str(exc),
                "disclaimer": DISCLAIMER_BANNER,
            }
            print(json.dumps(err_payload, ensure_ascii=False, indent=2))
            return 1
        source_label = src_path.name
    else:
        text = args.text or ""
        source_label = "inline-text"

    profile_path = args.profile.expanduser().resolve() if args.profile else None
    if profile_path is None:
        auto_prof = Path.cwd() / "kb" / "references" / "company-profile.md"
        if auto_prof.is_file():
            profile_path = auto_prof

    thresholds = load_thresholds(profile_path)
    if args.contract_amount is not None:
        detected_krw = args.contract_amount
        amount_unparsed = False
    else:
        detected_krw, amount_unparsed = extract_contract_amount_krw(text)

    legal_hits, labor_hits, tax_hits = detect_high_risk_triggers(text, detected_krw, thresholds)
    findings = scan_ten_toxic_clauses(text, thresholds)

    if amount_unparsed:
        findings.insert(
            0,
            {
                "clause_id": "C00",
                "title": "계약금액 자동 파싱 불가 — 고액 에스컬레이션 기준 수동 확인 필요",
                "severity": "MEDIUM",
                "evidence": find_evidence_line(text, AMOUNT_LABEL_RE),
                "recommendation": f"문서 내 계약금액을 수동 확인하고 --contract-amount 옵션으로 {thresholds['high_value_contract_krw']:,}원 초과 여부를 재검증하세요.",
            },
        )

    specialist = resolve_specialist(legal_hits, labor_hits, tax_hits)
    if specialist is not None:
        verdict = "STOP_ESCALATE"
    elif findings:
        verdict = "REVIEW_REQUIRED"
    else:
        verdict = "PASS"

    result: dict[str, Any] = {
        "status": "ok",
        "source": source_label,
        "verdict": verdict,
        "specialist": specialist,
        "detected_contract_krw": detected_krw,
        "amount_unparsed": amount_unparsed,
        "thresholds": thresholds,
        "high_risk_triggers": legal_hits + labor_hits + tax_hits,
        "findings_count": len(findings),
        "findings": findings,
        "disclaimer": DISCLAIMER_BANNER,
    }

    brief_target: Path | None = None
    if args.emit_brief is not None:
        brief_target = args.emit_brief.expanduser().resolve()
    elif args.brief_dir is not None and verdict == "STOP_ESCALATE":
        slug_map = {
            "both": "lawyer-and-labor-attorney",
            "lawyer": "lawyer",
            "labor-attorney": "labor-attorney",
            "tax-accountant": "tax-accountant",
            "lawyer-and-tax-accountant": "lawyer-and-tax-accountant",
            "labor-attorney-and-tax-accountant": "labor-attorney-and-tax-accountant",
            "multi-specialist": "multi-specialist",
        }
        slug = slug_map.get(specialist or "lawyer", "lawyer")
        brief_target = unique_brief_path(args.brief_dir.expanduser().resolve(), f"{iso_date}-brief-to-{slug}")

    if brief_target is not None:
        brief_target.parent.mkdir(parents=True, exist_ok=True)
        brief_md = render_specialist_brief(result, source_label, iso_date)
        brief_target.write_text(brief_md, encoding="utf-8", newline="\n")
        result["brief_path"] = str(brief_target)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
