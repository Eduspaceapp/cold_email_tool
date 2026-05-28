"""
extractor.py
------------
Production-grade PDF text extraction layer.

Responsibilities:
- Extract clean text from PDFs
- Normalize extracted content
- Reject corrupted/scanned PDFs

IMPORTANT:
- No HTTP logic
- No AI logic
- No DB logic
"""

from io import BytesIO

import fitz

from services.validator import (
    ValidationError,
)


# =========================================================
# CONFIG
# =========================================================

MAX_EXTRACTED_TEXT_LENGTH = 50000


# =========================================================
# TEXT NORMALIZER
# =========================================================

def normalize_extracted_text(
    text: str,
) -> str:
    """
    Cleans extracted PDF text.
    """

    import re

    normalized = text.replace(
        '"',
        "'",
    )

    normalized = re.sub(
        r"[ \t]+",
        " ",
        normalized,
    )

    normalized = re.sub(
        r"\n{3,}",
        "\n\n",
        normalized,
    )

    normalized = re.sub(
        r"[-_=]{3,}",
        " ",
        normalized,
    )

    return normalized.strip()


# =========================================================
# PDF TEXT EXTRACTION
# =========================================================

def extract_pdf_text(
    pdf_bytes: bytes,
) -> str:
    """
    Extracts text from validated PDF bytes.
    """

    if not pdf_bytes:

        raise ValidationError(
            code="EMPTY_PDF",
            field="resume_pdf",
            message="PDF bytes are empty.",
        )

    try:

        pdf_stream = BytesIO(
            pdf_bytes
        )

        document = fitz.open(
            stream=pdf_stream,
            filetype="pdf",
        )

    except Exception as e:

        raise ValidationError(
            code="PDF_EXTRACTION_FAILED",
            field="resume_pdf",
            message="Failed to open PDF.",
            details={
                "reason": str(e),
            },
        )

    extracted_pages = []

    text_found = False

    total_pages = 0

    try:

        total_pages = len(document)

        for index, page in enumerate(document):

            try:

                page_text = page.get_text(
                    "text"
                )

            except Exception as e:

                raise ValidationError(
                    code="PAGE_EXTRACTION_FAILED",
                    field="resume_pdf",
                    message=(
                        "Failed to extract text "
                        f"from page {index + 1}."
                    ),
                    details={
                        "page_number": index + 1,
                        "reason": str(e),
                    },
                )

            if (
                page_text
                and page_text.strip()
            ):

                text_found = True

                extracted_pages.append(
                    page_text
                )

    finally:
        document.close()

    if not text_found:

        raise ValidationError(
            code="PDF_EMPTY",
            field="resume_pdf",
            message=(
                "No readable text found in PDF."
            ),
            details={
                "total_pages": total_pages,
            },
        )

    extracted_text = "\n".join(
        extracted_pages
    ).strip()

    normalized = normalize_extracted_text(
        extracted_text
    )

    if not normalized:

        raise ValidationError(
            code="NORMALIZED_TEXT_EMPTY",
            field="resume_pdf",
            message=(
                "Extracted PDF text became empty "
                "after normalization."
            ),
        )

    original_length = len(
        normalized
    )

    if (
        original_length
        > MAX_EXTRACTED_TEXT_LENGTH
    ):

        normalized = normalized[
            :MAX_EXTRACTED_TEXT_LENGTH
        ]

    return normalized