"""Structured field extraction from cleaned Persian document text.

Every extractor returns :class:`Field` objects carrying the raw matched
text, the normalised value, character offsets and a confidence in [0, 1].
Confidence is rule-based and documented per extractor: checksum-validated
identifiers score highest, context keywords (مبلغ، تاریخ، کد ملی...) raise
the score, and bare pattern matches score lowest. Nothing here calls a
model, so results are deterministic and unit-testable.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .cleanup import cleanup_ocr
from .validators import format_iban, is_valid_iban, is_valid_national_code, normalize_mobile

JALALI_MONTHS = {
    "فروردین": 1, "اردیبهشت": 2, "خرداد": 3, "تیر": 4, "مرداد": 5,
    "شهریور": 6, "مهر": 7, "آبان": 8, "آذر": 9, "دی": 10, "بهمن": 11,
    "اسفند": 12,
}
_MONTH_DAYS = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, 29]


@dataclass(frozen=True)
class Field:
    """One extracted field with provenance and confidence."""

    kind: str
    value: str
    raw: str
    start: int
    end: int
    confidence: float
    validated: bool = False


def _context_boost(text: str, start: int, keywords: tuple[str, ...], window: int = 40) -> float:
    context = text[max(0, start - window):start]
    return 0.15 if any(k in context for k in keywords) else 0.0


def _valid_jalali(year: int, month: int, day: int) -> bool:
    if not (1200 <= year <= 1500 and 1 <= month <= 12):
        return False
    max_day = _MONTH_DAYS[month - 1]
    if month == 12 and _is_jalali_leap(year):
        max_day = 30
    return 1 <= day <= max_day


def _is_jalali_leap(year: int) -> bool:
    # 33-year cycle approximation, exact for the range used in documents.
    return ((year + 12) % 33) % 4 == 1


_DATE_NUMERIC_RE = re.compile(r"\b(1[234]\d{2})[/\-.](\d{1,2})[/\-.](\d{1,2})\b")
_DATE_WORDS_RE = re.compile(
    r"\b(\d{1,2})\s+(" + "|".join(JALALI_MONTHS) + r")\s+(1[234]\d{2})\b"
)


def extract_dates(text: str) -> list[Field]:
    """Extract Jalali dates (numeric ``1403/05/12`` and written
    ``12 مرداد 1403``), validated against the Jalali calendar."""
    fields: list[Field] = []
    for m in _DATE_NUMERIC_RE.finditer(text):
        y, mo, d = (int(g) for g in m.groups())
        if _valid_jalali(y, mo, d):
            conf = 0.85 + _context_boost(text, m.start(), ("تاریخ", "مورخ", "در تاریخ"))
            fields.append(Field("jalali_date", f"{y:04d}-{mo:02d}-{d:02d}",
                                m.group(0), m.start(), m.end(), min(conf, 1.0), True))
    for m in _DATE_WORDS_RE.finditer(text):
        d, month_name, y = int(m.group(1)), m.group(2), int(m.group(3))
        mo = JALALI_MONTHS[month_name]
        if _valid_jalali(y, mo, d):
            fields.append(Field("jalali_date", f"{y:04d}-{mo:02d}-{d:02d}",
                                m.group(0), m.start(), m.end(), 0.95, True))
    return sorted(fields, key=lambda f: f.start)


_AMOUNT_RE = re.compile(
    r"(\d{1,3}(?:[,٬]\d{3})+|\d+)\s*(هزار|میلیون|میلیارد)?\s*(تومان|ریال)"
)
_MULTIPLIERS = {None: 1, "هزار": 1_000, "میلیون": 1_000_000, "میلیارد": 1_000_000_000}


def extract_amounts(text: str) -> list[Field]:
    """Extract monetary amounts, normalised to **toman** as an integer string.

    Handles thousand separators, the multipliers هزار/میلیون/میلیارد and
    ریال→تومان conversion (÷10). The currency word is required, which keeps
    dates, codes and quantities out of the results.
    """
    fields: list[Field] = []
    for m in _AMOUNT_RE.finditer(text):
        number = int(m.group(1).replace(",", "").replace("٬", ""))
        value = number * _MULTIPLIERS[m.group(2)]
        if m.group(3) == "ریال":
            value //= 10
        conf = 0.8 + _context_boost(text, m.start(), ("مبلغ", "جمع", "قابل پرداخت", "بها"))
        fields.append(Field("amount_toman", str(value), m.group(0),
                            m.start(), m.end(), min(conf, 1.0)))
    return fields


_NATIONAL_CODE_RE = re.compile(r"(?<!\d)(\d{10})(?!\d)")
_IBAN_RE = re.compile(r"\bIR\d{2}(?:[ ]?\d{4}){5}[ ]?\d{2}\b", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+98|0098|98|0)?9\d{2}[ -]?\d{3}[ -]?\d{4}(?!\d)")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def extract_national_codes(text: str) -> list[Field]:
    """Extract 10-digit candidates; only checksum-valid codes are returned
    as validated fields, invalid candidates are dropped entirely."""
    fields = []
    for m in _NATIONAL_CODE_RE.finditer(text):
        if is_valid_national_code(m.group(1)):
            conf = 0.9 + _context_boost(text, m.start(), ("کد ملی", "شماره ملی"))
            fields.append(Field("national_code", m.group(1), m.group(0),
                                m.start(), m.end(), min(conf, 1.0), True))
    return fields


def extract_ibans(text: str) -> list[Field]:
    """Extract Iranian sheba/IBAN numbers, mod-97 validated."""
    fields = []
    for m in _IBAN_RE.finditer(text):
        compact = re.sub(r"\s+", "", m.group(0)).upper()
        if is_valid_iban(compact):
            conf = 0.9 + _context_boost(text, m.start(), ("شبا", "IBAN", "حساب"))
            fields.append(Field("iban", format_iban(compact), m.group(0),
                                m.start(), m.end(), min(conf, 1.0), True))
    return fields


def extract_phones(text: str) -> list[Field]:
    """Extract Iranian mobile numbers, normalised to 09xxxxxxxxx."""
    fields, seen = [], set()
    for m in _PHONE_RE.finditer(text):
        normalised = normalize_mobile(m.group(0))
        if normalised and m.start() not in seen:
            seen.add(m.start())
            fields.append(Field("mobile", normalised, m.group(0),
                                m.start(), m.end(), 0.85, True))
    return fields


def extract_emails(text: str) -> list[Field]:
    """Extract email addresses."""
    return [
        Field("email", m.group(0).lower(), m.group(0), m.start(), m.end(), 0.9, True)
        for m in _EMAIL_RE.finditer(text)
    ]
