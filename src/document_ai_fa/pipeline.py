"""End-to-end document pipeline: cleanup -> extract -> summarise."""
from __future__ import annotations

from dataclasses import dataclass, field

from .cleanup import cleanup_ocr
from .extract import (
    Field, extract_amounts, extract_dates, extract_emails, extract_ibans,
    extract_national_codes, extract_phones,
)

_EXTRACTORS = (
    extract_dates, extract_amounts, extract_national_codes,
    extract_ibans, extract_phones, extract_emails,
)


@dataclass
class DocumentResult:
    """Cleaned text plus every extracted field, grouped access included."""

    cleaned_text: str
    fields: list[Field] = field(default_factory=list)

    def by_kind(self, kind: str) -> list[Field]:
        """All fields of one kind, in document order."""
        return [f for f in self.fields if f.kind == kind]

    @property
    def mean_confidence(self) -> float:
        """Mean field confidence; 0.0 when nothing was extracted.

        This is a triage signal for human review queues, not an accuracy
        claim: route low-confidence documents to a person.
        """
        if not self.fields:
            return 0.0
        return sum(f.confidence for f in self.fields) / len(self.fields)

    def to_dict(self) -> dict:
        """JSON-serialisable representation."""
        return {
            "cleaned_text": self.cleaned_text,
            "mean_confidence": round(self.mean_confidence, 4),
            "fields": [
                {"kind": f.kind, "value": f.value, "raw": f.raw,
                 "start": f.start, "end": f.end,
                 "confidence": round(f.confidence, 4), "validated": f.validated}
                for f in self.fields
            ],
        }


def process_document(raw_text: str) -> DocumentResult:
    """Run the full pipeline on raw OCR text.

    Example:
        >>> result = process_document("مبلغ فاكتور 12,500,000 تومان در تاريخ 1403/05/12")
        >>> result.by_kind("amount_toman")[0].value
        '12500000'
        >>> result.by_kind("jalali_date")[0].value
        '1403-05-12'
    """
    cleaned = cleanup_ocr(raw_text)
    fields: list[Field] = []
    for extractor in _EXTRACTORS:
        fields.extend(extractor(cleaned))
    fields.sort(key=lambda f: (f.start, f.kind))
    return DocumentResult(cleaned_text=cleaned, fields=fields)
