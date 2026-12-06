"""Minimal in-memory PDF builder for deterministic tests."""

from __future__ import annotations

from io import BytesIO

from pypdf import PdfWriter


def build_minimal_pdf(pages_text: list[str], *, encrypt_password: str | None = None) -> bytes:
    """Create a valid PDF with real text streams on each page using pypdf + Helvetica."""
    writer = PdfWriter()
    for text in pages_text:
        page = writer.add_blank_page(width=612, height=792)
        if text:
            from pypdf.generic import (
                ArrayObject,
                DecodedStreamObject,
                DictionaryObject,
                NameObject,
            )

            font = DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica"),
                }
            )
            font_ref = writer._add_object(font)
            resources = DictionaryObject(
                {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
            )
            page[NameObject("/Resources")] = resources

            lines = [ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in text.splitlines()]
            ops = ["BT", "/F1 11 Tf", "50 740 Td", "14 TL"]
            for i, ln in enumerate(lines):
                if i == 0:
                    ops.append(f"({ln}) Tj")
                else:
                    ops.append(f"T* ({ln}) Tj")
            ops.append("ET")
            stream = DecodedStreamObject()
            stream.set_data("\n".join(ops).encode("latin-1", errors="replace"))
            stream_ref = writer._add_object(stream)
            page[NameObject("/Contents")] = ArrayObject([stream_ref])

    if encrypt_password:
        writer.encrypt(encrypt_password)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()
