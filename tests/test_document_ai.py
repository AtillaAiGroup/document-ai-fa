from document_ai_fa import (
    cleanup_ocr, is_valid_iban, is_valid_national_code, normalize_mobile,
    process_document,
)
from document_ai_fa.extract import extract_amounts, extract_dates

# 0499370899 is a checksum-valid test national code (constructed for tests,
# not a real person's code).
VALID_NATIONAL_CODE = "0499370899"
# Well-known mod-97-valid example sheba used in banking documentation.
VALID_IBAN = "IR062960000000100324200001"

def test_cleanup_repairs_ocr_errors():
    assert cleanup_ocr("مبلغ فاكتور 12 500 000 تومان مي باشد .") == \
        "مبلغ فاکتور 12500000 تومان می‌باشد."

def test_national_code_checksum():
    assert is_valid_national_code(VALID_NATIONAL_CODE)
    assert not is_valid_national_code("0499370898")   # wrong check digit
    assert not is_valid_national_code("1111111111")   # repeated digits
    assert not is_valid_national_code("12345")        # too short

def test_iban_mod97():
    assert is_valid_iban(VALID_IBAN)
    assert is_valid_iban("IR06 2960 0000 0010 0324 2000 01")
    assert not is_valid_iban("IR072960000000100324200001")  # broken check digits
    assert not is_valid_iban("IR0629600000001003242000")    # too short for IR

def test_mobile_normalisation():
    assert normalize_mobile("+98 912 345 6789") == "09123456789"
    assert normalize_mobile("00989123456789") == "09123456789"
    assert normalize_mobile("9123456789") == "09123456789"
    assert normalize_mobile("02122334455") is None  # landline rejected

def test_jalali_dates_numeric_and_written():
    fields = extract_dates("قرارداد در تاریخ 1403/05/12 و جلسه 3 مهر 1403 برگزار شد.")
    values = [f.value for f in fields]
    assert values == ["1403-05-12", "1403-07-03"]

def test_invalid_jalali_date_rejected():
    assert extract_dates("تاریخ 1403/13/40") == []
    assert extract_dates("تاریخ 1403/07/31") == []  # Mehr has 30 days

def test_amounts_with_multipliers_and_rial():
    fields = extract_amounts("مبلغ 500 میلیون تومان و جریمه 2,000,000 ریال است.")
    assert [f.value for f in fields] == ["500000000", "200000"]

def test_amount_requires_currency():
    assert extract_amounts("تعداد 500 عدد کالا تحویل شد.") == []

def test_pipeline_end_to_end():
    raw = (
        f"فاكتور فروش شماره 1234 در تاريخ 1403/05/12 صادر شد. "
        f"مبلغ قابل پرداخت 12,500,000 تومان مي باشد. "
        f"كد ملي خريدار {VALID_NATIONAL_CODE} و شماره شبا {VALID_IBAN} است. "
        f"تلفن تماس 09123456789"
    )
    result = process_document(raw)
    assert result.by_kind("amount_toman")[0].value == "12500000"
    assert result.by_kind("jalali_date")[0].value == "1403-05-12"
    assert result.by_kind("national_code")[0].validated
    assert result.by_kind("iban")[0].validated
    assert result.by_kind("mobile")[0].value == "09123456789"
    assert 0.8 < result.mean_confidence <= 1.0
    as_dict = result.to_dict()
    assert as_dict["fields"] and as_dict["mean_confidence"] > 0

def test_pipeline_drops_invalid_national_code():
    result = process_document("کد ملی 1234567890 اعلام شد.")
    assert result.by_kind("national_code") == []
