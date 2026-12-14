#!/usr/bin/env python3
"""Regenerate docs/assets/{results,architecture}.svg from live measurements.

Left panel: per-field confidence from running ``process_document`` on the
demo invoice below (the same document as examples/quickstart.py).
Right panel: validator strength measured by exhaustive single-digit
mutation -- every one-digit change of a valid national code / IBAN is fed
back to the validator and counted. Nothing is hard-coded.

Stdlib only. Usage:  PYTHONPATH=src python3 scripts/plot_results.py
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from document_ai_fa import is_valid_iban, is_valid_national_code, process_document  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"

RAW = """فاكتور فروش شماره 4521 در تاريخ 1403/05/12 صادر شد.
مبلغ قابل پرداخت 12,500,000 تومان مي باشد و مهلت پرداخت تا 12 شهريور 1403 است.
كد ملي خريدار 0499370899 و شماره شبا IR062960000000100324200001 ثبت شده است.
تلفن تماس 09123456789 و ایمیل info@example.com"""

VALID_NATIONAL_CODE = "0499370899"          # checksum-valid test code, not a real person
VALID_IBAN = "IR062960000000100324200001"    # mod-97-valid documentation example

# Blueprint palette: ink navy on pale drafting paper, signal red stamp.
PAPER, GRID, INK, BLUE, RED, FADE = "#EEF3F8", "#C9D8E8", "#12263A", "#1D5FA8", "#C0392B", "#5A7186"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
SANS = "'Helvetica Neue', Arial, sans-serif"


def measure() -> dict:
    result = process_document(RAW)
    def mutations(value: str, positions: range, validator) -> tuple[int, int]:
        total = rejected = 0
        for i in positions:
            for digit in "0123456789":
                if digit == value[i]:
                    continue
                total += 1
                rejected += not validator(value[:i] + digit + value[i + 1:])
        return rejected, total
    return {
        "fields": result.fields,
        "mean_confidence": result.mean_confidence,
        "national": mutations(VALID_NATIONAL_CODE, range(10), is_valid_national_code),
        "iban": mutations(VALID_IBAN, range(2, 26), is_valid_iban),
    }


def blueprint(width: int, height: int) -> list[str]:
    parts = [f'<rect width="{width}" height="{height}" fill="{PAPER}"/>']
    for x in range(0, width + 1, 40):
        parts.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{height}" stroke="{GRID}" stroke-width="1"/>')
    for y in range(0, height + 1, 40):
        parts.append(f'<line x1="0" y1="{y}" x2="{width}" y2="{y}" stroke="{GRID}" stroke-width="1"/>')
    parts.append(f'<rect x="18" y="18" width="{width - 36}" height="{height - 36}" fill="none" '
                 f'stroke="{INK}" stroke-width="2"/>')
    return parts


def results_svg(m: dict) -> str:
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="680" viewBox="0 0 1200 680" role="img">']
    parts += blueprint(1200, 680)
    parts.append(f'<text x="56" y="74" font-family="{MONO}" font-size="31" font-weight="700" fill="{INK}">'
                 f'DOCUMENT-AI-FA · EXTRACTION REPORT</text>')
    parts.append(f'<text x="56" y="104" font-family="{MONO}" font-size="14.5" fill="{FADE}">'
                 f'demo invoice (examples/quickstart.py) · {len(m["fields"])} fields · '
                 f'mean confidence {m["mean_confidence"]:.2f}</text>')
    # stamp
    parts.append(f'<g transform="rotate(-8 1035 92)"><rect x="942" y="58" width="186" height="62" '
                 f'fill="none" stroke="{RED}" stroke-width="3" rx="6"/>'
                 f'<text x="1035" y="97" text-anchor="middle" font-family="{MONO}" font-size="21" '
                 f'font-weight="700" fill="{RED}">VALIDATED</text></g>')
    # left: confidence lollipops
    x0, x1, top, row = 300, 640, 168, 56
    parts.append(f'<text x="56" y="146" font-family="{MONO}" font-size="16" font-weight="700" fill="{BLUE}">'
                 f'FIELD CONFIDENCE (rule-based triage score)</text>')
    for tick in (0.0, 0.5, 1.0):
        x = x0 + tick * (x1 - x0)
        parts.append(f'<line x1="{x:.0f}" y1="{top - 8}" x2="{x:.0f}" y2="{top + row * len(m["fields"])}" '
                     f'stroke="{GRID}" stroke-width="1.5"/>')
        parts.append(f'<text x="{x:.0f}" y="{top + row * len(m["fields"]) + 24}" text-anchor="middle" '
                     f'font-family="{MONO}" font-size="12.5" fill="{FADE}">{tick:.1f}</text>')
    seen: dict[str, int] = {}
    for i, field in enumerate(m["fields"]):
        seen[field.kind] = seen.get(field.kind, 0) + 1
        label = field.kind + (f' #{seen[field.kind]}' if list(f.kind for f in m["fields"]).count(field.kind) > 1 else "")
        y = top + i * row + 22
        x = x0 + field.confidence * (x1 - x0)
        colour = BLUE if field.validated else FADE
        parts.append(f'<text x="56" y="{y + 5}" font-family="{MONO}" font-size="15.5" fill="{INK}">{escape(label)}</text>')
        parts.append(f'<line x1="{x0}" y1="{y}" x2="{x:.0f}" y2="{y}" stroke="{colour}" stroke-width="3"/>')
        parts.append(f'<circle cx="{x:.0f}" cy="{y}" r="8" fill="{colour}"/>')
        parts.append(f'<text x="{x + 16:.0f}" y="{y + 5}" font-family="{MONO}" font-size="14.5" '
                     f'font-weight="700" fill="{INK}">{field.confidence:.2f}'
                     f'{" ✓" if field.validated else ""}</text>')
    parts.append(f'<text x="56" y="{top + row * len(m["fields"]) + 56}" font-family="{SANS}" font-size="13.5" '
                 f'fill="{FADE}">✓ = passed checksum / mod-97 / calendar validation. '
                 f'Confidence routes documents to review; it is not an accuracy claim.</text>')
    # right: mutation gates
    gx, gy = 740, 168
    parts.append(f'<text x="{gx}" y="146" font-family="{MONO}" font-size="16" font-weight="700" fill="{BLUE}">'
                 f'VALIDATOR GATES · SINGLE-DIGIT MUTATIONS</text>')
    gates = [("national code\nchecksum", m["national"]), ("sheba / IBAN\nmod-97", m["iban"])]
    for i, (label, (rejected, total)) in enumerate(gates):
        y = gy + i * 168
        parts.append(f'<rect x="{gx}" y="{y}" width="404" height="140" fill="#FFFFFF" fill-opacity="0.72" '
                     f'stroke="{INK}" stroke-width="1.5"/>')
        for j, line in enumerate(label.split("\n")):
            parts.append(f'<text x="{gx + 24}" y="{y + 42 + j * 24}" font-family="{MONO}" font-size="16" '
                         f'fill="{INK}">{escape(line)}</text>')
        parts.append(f'<text x="{gx + 380}" y="{y + 66}" text-anchor="end" font-family="{MONO}" '
                     f'font-size="40" font-weight="700" fill="{RED}">{rejected}/{total}</text>')
        parts.append(f'<text x="{gx + 380}" y="{y + 94}" text-anchor="end" font-family="{MONO}" '
                     f'font-size="13.5" fill="{FADE}">mutants rejected</text>')
        parts.append(f'<rect x="{gx + 24}" y="{y + 112}" width="{356 * rejected / total:.0f}" height="10" fill="{RED}"/>')
    parts.append(f'<text x="{gx}" y="{gy + 376}" font-family="{SANS}" font-size="13.5" fill="{FADE}">'
                 f'Every one-digit corruption of a valid identifier,</text>')
    parts.append(f'<text x="{gx}" y="{gy + 398}" font-family="{SANS}" font-size="13.5" fill="{FADE}">'
                 f're-checked exhaustively at plot time. What cannot</text>')
    parts.append(f'<text x="{gx}" y="{gy + 420}" font-family="{SANS}" font-size="13.5" fill="{FADE}">'
                 f'be verified is not invented.</text>')
    parts.append(f'<text x="1144" y="640" text-anchor="end" font-family="{MONO}" font-size="13" fill="{BLUE}">atillai.ir</text></svg>')
    return "\n".join(parts)


def architecture_svg() -> str:
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="540" viewBox="0 0 1200 540" role="img">']
    parts += blueprint(1200, 540)
    parts.append('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                 f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{RED}"/></marker></defs>')
    parts.append(f'<text x="56" y="72" font-family="{MONO}" font-size="28" font-weight="700" fill="{INK}">'
                 f'PIPELINE · RAW OCR → VALIDATED FIELDS</text>')
    # document page, left
    parts.append(f'<rect x="64" y="116" width="250" height="330" fill="#FFFFFF" stroke="{INK}" stroke-width="2"/>')
    parts.append(f'<path d="M274 116 L314 156 L274 156 Z" fill="{GRID}" stroke="{INK}"/>')
    for i, w in enumerate((180, 210, 150, 205, 120, 195, 165, 90)):
        y = 176 + i * 34
        colour = RED if i in (2, 5) else GRID
        parts.append(f'<rect x="92" y="{y}" width="{w}" height="11" fill="{colour}"/>')
    parts.append(f'<text x="189" y="478" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{INK}">'
                 f'raw OCR text</text>')
    steps = [
        ("01  cleanup_ocr", "code points · digits · ZWNJ — mechanical errors only"),
        ("02  extractors", "Jalali dates · amounts · codes · IBAN · mobile · email"),
        ("03  validators", "checksum · mod-97 · real Jalali calendar — or the field is dropped"),
        ("04  DocumentResult", "fields + provenance offsets + confidence → auto-accept / human review"),
    ]
    for i, (title, sub) in enumerate(steps):
        y = 116 + i * 86
        parts.append(f'<rect x="420" y="{y}" width="700" height="68" fill="#FFFFFF" fill-opacity="0.78" '
                     f'stroke="{BLUE if i < 3 else RED}" stroke-width="2"/>')
        parts.append(f'<text x="448" y="{y + 30}" font-family="{MONO}" font-size="19" font-weight="700" '
                     f'fill="{INK}">{escape(title)}</text>')
        parts.append(f'<text x="448" y="{y + 54}" font-family="{SANS}" font-size="14.5" fill="{FADE}">{escape(sub)}</text>')
        if i < 3:
            parts.append(f'<line x1="770" y1="{y + 68}" x2="770" y2="{y + 84}" stroke="{RED}" '
                         f'stroke-width="2.5" marker-end="url(#arr)"/>')
    parts.append(f'<line x1="314" y1="281" x2="412" y2="281" stroke="{RED}" stroke-width="2.5" marker-end="url(#arr)"/>')
    parts.append('</svg>')
    return "\n".join(parts)


def main() -> None:
    metrics = measure()
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "results.svg").write_text(results_svg(metrics), encoding="utf-8")
    (ASSETS / "architecture.svg").write_text(architecture_svg(), encoding="utf-8")
    for f in metrics["fields"]:
        print(f.kind, f.value, round(f.confidence, 2), "validated" if f.validated else "")
    print("mean confidence:", round(metrics["mean_confidence"], 3))
    print("national-code mutants rejected:", metrics["national"])
    print("IBAN mutants rejected:", metrics["iban"])
    print("wrote", ASSETS / "results.svg", "and", ASSETS / "architecture.svg")


if __name__ == "__main__":
    main()
