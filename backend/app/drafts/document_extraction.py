import io
from email import message_from_bytes
from email.message import Message

from pypdf import PdfReader

from app.core.exceptions import ValidationFailedError


def extract_text_from_upload(filename: str, content: bytes, content_type: str | None) -> str:
    """Turn an uploaded complaint document (PDF, .eml, or plain text) into raw text that
    can be fed through the same LangGraph extraction graph used for chat messages.

    Per the assignment ("production-grade OCR or document parsing is not required"),
    this only needs to handle text-based PDFs and plain-text/email content — not scanned
    images requiring OCR.
    """
    lower_name = filename.lower()

    if content_type == "application/pdf" or lower_name.endswith(".pdf"):
        return _extract_pdf_text(content)
    if lower_name.endswith(".eml") or content_type == "message/rfc822":
        return _extract_eml_text(content)
    if lower_name.endswith(".txt") or (content_type or "").startswith("text/"):
        return content.decode("utf-8", errors="replace").strip()

    raise ValidationFailedError(
        f"Unsupported file type for '{filename}'. Upload a PDF, .eml, or .txt file."
    )


def _extract_pdf_text(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    pages_text = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages_text).strip()
    if not text:
        raise ValidationFailedError(
            "Couldn't extract any text from this PDF — it may be a scanned image "
            "(OCR is out of scope for this assessment). Try a text-based PDF instead."
        )
    return text


def _extract_eml_text(content: bytes) -> str:
    msg: Message = message_from_bytes(content)

    if msg.is_multipart():
        text_parts = []
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    text_parts.append(payload.decode(charset, errors="replace"))
        body = "\n".join(text_parts)
    else:
        payload = msg.get_payload(decode=True)
        charset = msg.get_content_charset() or "utf-8"
        body = payload.decode(charset, errors="replace") if payload else ""

    subject = msg.get("Subject", "")
    sender = msg.get("From", "")
    header = f"Subject: {subject}\nFrom: {sender}\n\n" if (subject or sender) else ""

    text = (header + body).strip()
    if not text:
        raise ValidationFailedError("Couldn't extract any text from this email file.")
    return text
