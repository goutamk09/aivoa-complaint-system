import io

import pytest
from pypdf import PdfWriter

from app.core.exceptions import ValidationFailedError
from app.drafts.document_extraction import extract_text_from_upload


def _make_pdf_bytes(text_lines: list[str]) -> bytes:
    """pypdf can't draw text directly (that needs reportlab), so for a pure-extraction
    unit test we build a minimal single-page PDF and rely on the .txt/.eml paths for
    content assertions; the PDF path itself is exercised against a real generated PDF in
    the manual verification steps documented in
    docs/phase-6-document-extraction-tool.md."""
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_extract_text_from_txt_file() -> None:
    content = b"Apollo Pharmacy reported discolored capsules in amoxicillin 500mg."
    text = extract_text_from_upload("complaint.txt", content, "text/plain")
    assert text == content.decode()


def test_extract_text_from_eml_file() -> None:
    eml = (
        b"Subject: Complaint - Metformin HCl API\r\n"
        b"From: qa@kantodistributors.com\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n"
        b"\r\n"
        b"Lot CHG260712A of Metformin HCl API showed foreign particulate matter "
        b"in 2 HDPE drums.\r\n"
    )
    text = extract_text_from_upload("complaint.eml", eml, "message/rfc822")
    assert "Subject: Complaint - Metformin HCl API" in text
    assert "foreign particulate matter" in text


def test_extract_text_rejects_unsupported_file_type() -> None:
    with pytest.raises(ValidationFailedError):
        extract_text_from_upload("complaint.docx", b"whatever", "application/msword")


def test_extract_text_rejects_pdf_with_no_extractable_text() -> None:
    blank_pdf = _make_pdf_bytes([])
    with pytest.raises(ValidationFailedError):
        extract_text_from_upload("scan.pdf", blank_pdf, "application/pdf")
