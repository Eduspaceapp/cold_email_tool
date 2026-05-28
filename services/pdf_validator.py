"""
pdf_validator.py
----------------
Production-grade PDF validation layer.

Responsibilities:
- Validate PDF structure
- Detect scanned PDFs
- Validate text availability
- Prevent corrupted uploads

IMPORTANT:
- No HTTP logic
- No AI logic
- No DB logic
"""

from io import BytesIO

import fitz
import pdfplumber

from services.validator import (
    ValidationError,
)


# =========================================================
# CONFIG
# =========================================================

MIN_TEXT_LENGTH = 300


# =========================================================
# PDF SIGNATURE
# =========================================================

def has_valid_pdf_signature(
    pdf_bytes: bytes,
) -> bool:

    return pdf_bytes.startswith(
        b"%PDF"
    )


# =========================================================
# MAIN VALIDATOR
# =========================================================

def validate_pdf(
    pdf_bytes: bytes,
) -> None:
    """
    Validates uploaded PDF bytes.
    """

    if not pdf_bytes:

        raise ValidationError(
            code="EMPTY_PDF",
            field="resume_pdf",
            message="Uploaded PDF is empty.",
        )

    if not has_valid_pdf_signature(
        pdf_bytes
    ):

        raise ValidationError(
            code="INVALID_PDF",
            field="resume_pdf",
            message="Invalid PDF file.",
        )

    try:

        document = fitz.open(
            stream=pdf_bytes,
            filetype="pdf",
        )

    except Exception as e:

        raise ValidationError(
            code="CORRUPTED_PDF",
            field="resume_pdf",
            message="Corrupted or unreadable PDF.",
            details={
                "reason": str(e),
            },
        )

    try:

        text_found = False

        total_pages = len(document)

        for index, page in enumerate(document):

            page_text = page.get_text()

            if page_text.strip():

                text_found = True
                break

        if not text_found:

            raise ValidationError(
                code="SCANNED_PDF",
                field="resume_pdf",
                message=(
                    "Scanned PDFs are not supported."
                ),
                details={
                    "pages_checked": total_pages,
                },
            )

    finally:
        document.close()

    try:

        extracted_text = ""

        with pdfplumber.open(
            BytesIO(pdf_bytes)
        ) as pdf:

            total_pages = len(pdf.pages)

            for page in pdf.pages:

                extracted_text += (
                    page.extract_text() or ""
                )

    except Exception as e:

        raise ValidationError(
            code="PDF_PARSE_FAILED",
            field="resume_pdf",
            message="Failed to parse PDF.",
            details={
                "reason": str(e),
            },
        )

    cleaned_text = (
        extracted_text.strip()
    )

    if (
        len(cleaned_text)
        < MIN_TEXT_LENGTH
    ):

        raise ValidationError(
            code="INSUFFICIENT_TEXT",
            field="resume_pdf",
            message="PDF contains insufficient text.",
            details={
                "minimum_required_characters": (
                    MIN_TEXT_LENGTH
                ),
                "received_characters": len(
                    cleaned_text
                ),
                "total_pages": total_pages,
            },
        )