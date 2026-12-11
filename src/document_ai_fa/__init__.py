"""Persian Document AI: OCR post-processing and validated field extraction."""
from .cleanup import cleanup_ocr, unify_digits
from .extract import Field
from .pipeline import DocumentResult, process_document
from .validators import (
    format_iban, is_valid_iban, is_valid_national_code, is_valid_postal_code,
    normalize_mobile,
)

__version__ = "0.1.0"
__all__ = [
    "DocumentResult", "Field", "cleanup_ocr", "format_iban", "is_valid_iban",
    "is_valid_national_code", "is_valid_postal_code", "normalize_mobile",
    "process_document", "unify_digits",
]
