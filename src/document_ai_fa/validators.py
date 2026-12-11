"""Checksum validators for Iranian identifiers.

Extraction without validation is guesswork: any 10-digit string looks like a
national code. These validators implement the published checksum algorithms
so extracted fields can be *verified*, and the pipeline can report an honest
confidence instead of a plausible-looking fabrication.
"""
from __future__ import annotations

import re


def _digits_only(value: str) -> str:
    return re.sub(r"\D", "", value)


def is_valid_national_code(code: str) -> bool:
    """Validate an Iranian national code (کد ملی) by its checksum.

    Algorithm: for digits d1..d10, compute S = sum(d_i * (11 - i)) for
    i = 1..9, R = S mod 11; the check digit d10 must equal R when R < 2,
    otherwise 11 - R. Codes with all identical digits are rejected even
    though some satisfy the checksum arithmetically.
    """
    digits = _digits_only(code)
    if len(digits) != 10 or len(set(digits)) == 1:
        return False
    total = sum(int(digits[i]) * (10 - i) for i in range(9))
    remainder = total % 11
    check = int(digits[9])
    return check == remainder if remainder < 2 else check == 11 - remainder


def is_valid_iban(iban: str) -> bool:
    """Validate an IBAN (ISO 13616 mod-97). Iranian sheba numbers are
    ``IR`` followed by 24 digits; other country codes are checked by the
    generic mod-97 rule and length 15-34."""
    compact = re.sub(r"\s+", "", iban).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", compact):
        return False
    if compact.startswith("IR") and not re.fullmatch(r"IR\d{24}", compact):
        return False
    rearranged = compact[4:] + compact[:4]
    numeric = "".join(str(int(c, 36)) for c in rearranged)
    return int(numeric) % 97 == 1


def format_iban(iban: str) -> str:
    """Format an IBAN in groups of four: ``IR06 2960 ...``."""
    compact = re.sub(r"\s+", "", iban).upper()
    return " ".join(compact[i:i + 4] for i in range(0, len(compact), 4))


def normalize_mobile(phone: str) -> str | None:
    """Normalise an Iranian mobile number to ``09xxxxxxxxx`` or return None.

    Accepts ``+98``, ``0098``, ``98`` and bare ``9xxxxxxxxx`` forms, with
    spaces or dashes. Landlines are intentionally not accepted here.
    """
    digits = _digits_only(phone)
    if digits.startswith("0098"):
        digits = digits[4:]
    elif digits.startswith("98") and len(digits) == 12:
        digits = digits[2:]
    if re.fullmatch(r"9\d{9}", digits):
        digits = "0" + digits
    return digits if re.fullmatch(r"09\d{9}", digits) else None


def is_valid_postal_code(code: str) -> bool:
    """Iranian postal codes are 10 digits and never start with 0 or 2...
    (first digit is the province zone, 1-9 excluding 2 in current use);
    we validate the conservative published shape: 10 digits, first != 0,
    and the 5th digit != 0."""
    digits = _digits_only(code)
    return bool(re.fullmatch(r"[1-9]\d{3}[1-9]\d{5}", digits))
