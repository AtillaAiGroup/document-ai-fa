"""Process a realistic noisy OCR invoice and print structured fields."""
import json
from document_ai_fa import process_document

RAW_OCR = """
فاكتور فروش شماره 4521 در تاريخ 1403/05/12 صادر شد.
مبلغ قابل پرداخت 12,500,000 تومان مي باشد و مهلت پرداخت تا 12 شهريور 1403 است.
كد ملي خريدار 0499370899 و شماره شبا IR062960000000100324200001 ثبت شده است.
تلفن تماس 09123456789 و ايميل info@example.com
"""

def main() -> None:
    result = process_document(RAW_OCR)
    print("Cleaned text:")
    print(result.cleaned_text)
    print("\nExtracted fields:")
    print(json.dumps(result.to_dict()["fields"], ensure_ascii=False, indent=2))
    print(f"\nMean confidence: {result.mean_confidence:.2f}")

if __name__ == "__main__":
    main()
