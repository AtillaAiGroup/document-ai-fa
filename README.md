# Document AI FA

**OCR post-processing for Persian documents: mechanical-error cleanup,
structured field extraction, and checksum-validated identifiers — Jalali
dates, amounts in toman, national code (کد ملی), sheba/IBAN, mobile, email —
each with provenance offsets and an honest confidence score.**

[![CI](https://github.com/AtillaAiGroup/document-ai-fa/actions/workflows/ci.yml/badge.svg)](https://github.com/AtillaAiGroup/document-ai-fa/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![AtillAI](https://img.shields.io/badge/by-AtillAI-orange)](https://atillai.ir)

![Extraction report: per-field confidence on the demo invoice and exhaustive single-digit mutation rejection for national code and IBAN validators](docs/assets/results.svg)

![Pipeline: raw OCR through cleanup, extractors and validators to a DocumentResult with offsets and confidence](docs/assets/architecture.svg)

*Figures are generated from live measurements, not illustrations — regenerate with
`PYTHONPATH=src python3 scripts/plot_results.py`.*

Raw OCR of a Persian invoice is not data. It is Arabic code points mixed
with Persian ones, broken ZWNJ, three digit systems on one page, and
10-digit strings that *look* like national codes. This library turns that
into structured, **validated** fields: a national code is only returned if
its checksum passes, an IBAN only if mod-97 passes, a Jalali date only if
it exists on the Jalali calendar. What cannot be verified is not invented.

## Pipeline

```mermaid
flowchart LR
    A[Raw OCR text] --> B[cleanup_ocr<br/>code points · digits · ZWNJ]
    B --> C[Extractors<br/>dates · amounts · codes]
    C --> D[Validators<br/>checksum · mod-97 · calendar]
    D --> E[DocumentResult<br/>fields + offsets + confidence]
    E --> F{mean confidence}
    F -->|high| G[Auto-accept]
    F -->|low| H[Human review queue]
```

## Install

```bash
pip install git+https://github.com/AtillaAiGroup/document-ai-fa.git
```

Python 3.10+, **zero runtime dependencies**.

## Quickstart

```python
from document_ai_fa import process_document

raw = """
فاكتور فروش شماره 4521 در تاريخ 1403/05/12 صادر شد.
مبلغ قابل پرداخت 12,500,000 تومان مي باشد و مهلت پرداخت تا 12 شهريور 1403 است.
كد ملي خريدار 0499370899 و شماره شبا IR062960000000100324200001 ثبت شده است.
تلفن تماس 09123456789
"""

result = process_document(raw)
for f in result.fields:
    print(f.kind, f.value, f"confidence={f.confidence:.2f}", "validated" if f.validated else "")
print("mean confidence:", round(result.mean_confidence, 2))
```

Output (computed, not illustrative):

```
jalali_date 1403-05-12 confidence=1.00 validated
amount_toman 12500000 confidence=0.95
jalali_date 1403-06-12 confidence=0.95 validated
national_code 0499370899 confidence=1.00 validated
iban IR06 2960 0000 0010 0324 2000 01 confidence=1.00 validated
mobile 09123456789 confidence=0.85 validated
mean confidence: 0.95
```

Runnable version with JSON output: [`examples/quickstart.py`](examples/quickstart.py).

## What is extracted

| Field | Normalisation | Validation |
|---|---|---|
| `jalali_date` | `1403-05-12` (numeric + written «۱۲ مرداد ۱۴۰۳») | Real Jalali calendar, incl. leap years |
| `amount_toman` | Integer toman; هزار/میلیون/میلیارد multipliers; ریال ÷ 10 | Currency word required (no false positives from quantities) |
| `national_code` | 10 digits | Published checksum; repeated-digit codes rejected |
| `iban` | Grouped `IR06 2960 ...` | ISO 13616 mod-97 + Iranian length |
| `mobile` | `09xxxxxxxxx` from `+98`/`0098`/bare forms | Iranian mobile shape; landlines rejected |
| `email` | Lower-cased | Address shape |

## Confidence, honestly

Confidence is rule-based and documented in the source: checksum-validated
identifiers score highest, a context keyword nearby (مبلغ، تاریخ، کد ملی،
شبا) raises the score, bare pattern matches score lowest. It is a **triage
signal** for routing documents to human review — not an accuracy claim.
`mean_confidence` exists so your pipeline can auto-accept clean documents
and queue the rest.

## API

| Symbol | Purpose |
|---|---|
| `process_document(raw_text)` | Full pipeline → `DocumentResult` |
| `cleanup_ocr(text)` | Conservative mechanical OCR repair |
| `is_valid_national_code(code)` | کد ملی checksum |
| `is_valid_iban(iban)` / `format_iban(iban)` | Sheba/IBAN mod-97 + formatting |
| `normalize_mobile(phone)` | Iranian mobile → `09xxxxxxxxx` or `None` |
| `DocumentResult.by_kind(kind)` / `.to_dict()` | Grouped / JSON access |

## Design principles & honest limits

- Cleanup repairs **mechanical** errors only. It never substitutes words:
  a silent word change in a contract is worse than a typo.
- Extraction is deterministic and model-free, so it is unit-testable and
  auditable. Layout-aware extraction (tables, stamps, signatures) and
  handwriting are out of scope for this core — see the production section.
- Amounts written fully in words («پانصد میلیون تومان» without digits) are
  not parsed yet; digit + multiplier forms are.

## Roadmap

- [ ] Amounts written in Persian words
- [ ] Postal code, company registration ID and economic code extractors
- [ ] Per-field review-queue export (CSV/JSONL) with offset highlighting
- [ ] Optional spaCy-style pipeline API

## Production version & enterprise support

This open-source core is complete and usable as-is — it is not a crippled
demo. What AtillAI offers commercially, for teams that need to ship to
production rather than experiment, is the layer around it:

- End-to-end Document AI: OCR + layout analysis + this extraction core, tuned on your document types (invoices, contracts, medical and legal files)
- Fine-tuned Persian OCR/VLM models for low-quality scans and handwriting
- Hosted extraction API with confidence-based human-review workflow
- On-premise deployment for sensitive financial/medical documents

Engagements start with a technical assessment of your data and constraints,
not a sales call. Contact: **[atillai.ir](https://atillai.ir)**.

## Citation

```bibtex
@software{atillai_document_ai_fa,
  author  = {AtillAI (Fardis Data Pardazan Atilla)},
  title   = {Document AI FA},
  year    = {2026},
  url     = {https://github.com/AtillaAiGroup/document-ai-fa}
}
```

## License

MIT — see [LICENSE](LICENSE). Built and maintained by
[AtillAI](https://atillai.ir), Tabriz, Iran.


## خلاصه فارسی

پردازش پس از OCR برای اسناد فارسی: پاک‌سازی خطاهای مکانیکی متن
(حروف عربی/فارسی، ارقام، نیم‌فاصله) و استخراج ساخت‌یافتهٔ فیلدها —
تاریخ جلالی، مبلغ به تومان، کد ملی با اعتبارسنجی رقم کنترلی، شمارهٔ
شبا با اعتبارسنجی mod-97، موبایل و ایمیل — همراه با امتیاز اطمینان و
محل دقیق هر فیلد در متن. فیلدی که قابل اعتبارسنجی نباشد برگردانده
نمی‌شود. نسخهٔ سازمانی و API میزبانی‌شده از طریق
[atillai.ir](https://atillai.ir) ارائه می‌شود.
