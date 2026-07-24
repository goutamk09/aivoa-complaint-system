"""Generate the realistic sample complaint documents used for Phase 6 demos.

Not part of the app's runtime — this is a one-off content-generation script (per the
assignment: "You may create your own realistic pharmaceutical complaint PDFs, emails,
or images for demonstration"). Requires reportlab, which is NOT in requirements.txt
since the running app never needs it: `pip install reportlab` to regenerate.

Usage: python scripts/generate_sample_documents.py
"""

import pathlib

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

OUT_DIR = pathlib.Path(__file__).resolve().parents[2] / "sample-data"

PDF_TEXT_LINES = [
    "KANTO DISTRIBUTORS PVT. LTD.",
    "Customer Complaint Notification",
    "",
    "Date: 12-Jul-2026",
    "To: Quality Assurance Department",
    "",
    "Product: Metformin Hydrochloride API, Pharmaceutical Grade",
    "Lot Number: CHG260712A",
    "Quantity Affected: 50 kg (2 HDPE drums)",
    "",
    "Complaint Description:",
    "During incoming inspection at our facility, two HDPE drums from the above",
    "lot were found to contain visible foreign particulate matter throughout the",
    "material. The material has been quarantined and incoming use has been",
    "halted pending your investigation. Please advise on root cause and",
    "corrective action at your earliest convenience.",
    "",
    "Regards,",
    "QA Department, Kanto Distributors",
]

EML_CONTENT = """\
Subject: URGENT - Quality Complaint - Amoxicillin Capsules 500mg Batch BMX24601
From: qa@apollopharmacy.example
To: complaints@aivoa-pharma.example
Content-Type: text/plain; charset=utf-8

Dear QA Team,

We are writing to report a quality issue with Amoxicillin Capsules 500mg,
Batch BMX24601, received on 10-Jul-2026.

Upon opening several blister strips for dispensing, our pharmacist noticed
that a number of capsules exhibited an unusual yellow-brown discoloration
compared to the reference standard. Approximately 24 capsules across 3
strips were affected. The remainder of the batch has been quarantined.

Please investigate and advise on next steps, including whether further
batches from this lot should be quarantined.

Regards,
Apollo Pharmacy QA
"""


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)

    pdf_path = OUT_DIR / "sample-complaint-kanto-distributors.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    text = c.beginText(50, 750)
    text.setFont("Helvetica", 11)
    for line in PDF_TEXT_LINES:
        text.textLine(line)
    c.drawText(text)
    c.save()
    print(f"Wrote {pdf_path}")

    eml_path = OUT_DIR / "sample-complaint-apollo-pharmacy.eml"
    eml_path.write_text(EML_CONTENT)
    print(f"Wrote {eml_path}")


if __name__ == "__main__":
    main()
