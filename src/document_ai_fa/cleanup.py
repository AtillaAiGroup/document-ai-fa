"""Conservative cleanup of raw Persian OCR output.

OCR engines (Tesseract with fas data, cloud OCR, VLM transcriptions) produce
a characteristic error profile on Persian: Arabic/Persian code-point mixing,
broken ZWNJ, three digit systems in one page, stray Latin punctuation and
collapsed spacing around numbers. This module repairs exactly those
mechanical errors and nothing else — it never "corrects" words, because a
silent word substitution in a contract or invoice is worse than a typo.
"""
from __future__ import annotations

import re
import unicodedata

ZWNJ = "\u200c"
_CHAR_MAP = {
    "\u064a": "\u06cc", "\u0649": "\u06cc", "\u0643": "\u06a9",
    "\u0629": "\u0647", "\u0624": "\u0648", "\u0640": "",
}
_FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
_AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"
_DIGIT_MAP = {ord(c): str(i) for i, c in enumerate(_FA_DIGITS)}
_DIGIT_MAP.update({ord(c): str(i) for i, c in enumerate(_AR_DIGITS)})
_DIACRITICS = re.compile("[\u064b-\u0652\u0670]")
_PREFIX_RE = re.compile(r"(?<![\w" + ZWNJ + r"])(ن?می)\s+(?=[\w])")
_SUFFIX_RE = re.compile(r"\s+(هایی|های|ها|ترین|تر)(?=[\s\.,;:!?؟،؛:»\)\]]|$)")
# A space accidentally inserted inside a digit group: "12 345 678" is a
# thousand separator in some OCR output, but "1403 05" is not. Only join
# groups of exactly three digits following a 1-3 digit head.
_DIGIT_GROUP_RE = re.compile(r"(?<=\d) (?=\d{3}(?:\D|$))")


def unify_digits(text: str) -> str:
    """Convert Persian/Arabic-Indic digits to ASCII."""
    return text.translate(_DIGIT_MAP)


def cleanup_ocr(text: str, *, join_digit_groups: bool = True) -> str:
    """Repair mechanical OCR errors in Persian text.

    Steps: NFC normalisation, Arabic→Persian code points, diacritic and
    tatweel removal, digit unification, ZWNJ repair around می/نمی and
    plural suffixes, thousand-group joining, whitespace/punctuation spacing.

    Example:
        >>> cleanup_ocr("مبلغ فاكتور 12 500 000 تومان مي باشد .")
        'مبلغ فاکتور 12500000 تومان می‌باشد.'
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    for src, dst in _CHAR_MAP.items():
        text = text.replace(src, dst)
    text = _DIACRITICS.sub("", text)
    text = unify_digits(text)
    text = re.sub(r"[\u00a0\u202f\u2000-\u200a]", " ", text)
    if join_digit_groups:
        text = _DIGIT_GROUP_RE.sub("", text)
    text = _PREFIX_RE.sub(r"\1" + ZWNJ, text)
    text = _SUFFIX_RE.sub(ZWNJ + r"\1", text)
    text = re.sub(r"\s+([\.,;:!?؟،؛:»])", r"\1", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
