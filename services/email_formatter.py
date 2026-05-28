"""
email_formatter.py
------------------
Production-grade deterministic email
composition and formatting layer.

Responsibilities:
- Normalize subject formatting
- Normalize email body formatting
- Inject greeting deterministically
- Inject signoff deterministically
- Inject sender name deterministically
- Ensure frontend-safe rendering

IMPORTANT:
- No AI logic
- No validation logic
- No DB logic
- No regeneration logic
"""

import re

from typing import (
    Dict,
    Any,
)


# =========================================================
# SUBJECT FORMATTER
# =========================================================

def format_subject(
    subject: str,
) -> str:

    if not subject:
        return ""

    formatted = subject.strip()

    formatted = formatted.strip("\"'")

    formatted = re.sub(
        r"\s+",
        " ",
        formatted,
    )

    formatted = re.sub(
        r"\s+([!?.,])",
        r"\1",
        formatted,
    )

    return formatted.strip()


# =========================================================
# EMAIL BODY FORMATTER
# =========================================================

def format_email_body(
    email_body: str,
) -> str:

    if not email_body:
        return ""

    formatted = email_body.strip()

    # Remove markdown leakage
    formatted = formatted.replace(
        "```",
        "",
    )

    # Normalize spaces
    formatted = re.sub(
        r"[ \t]+",
        " ",
        formatted,
    )

    # Normalize paragraph spacing
    formatted = re.sub(
        r"\n{3,}",
        "\n\n",
        formatted,
    )

    # Clean punctuation spacing
    formatted = re.sub(
        r"[ \t]+([,.!?])",
        r"\1",
        formatted,
    )

    # Normalize dashes
    formatted = re.sub(
        r"\s[-—]\s",
        ", ",
        formatted,
    )

    # Remove trailing spaces
    formatted = "\n".join(
        line.rstrip()
        for line in formatted.splitlines()
    )

    paragraphs = [
        paragraph.strip()
        for paragraph in formatted.split("\n\n")
        if paragraph.strip()
    ]

    formatted = "\n\n".join(
        paragraphs
    )

    return formatted.strip()


# =========================================================
# FINAL EMAIL COMPOSER
# =========================================================

def compose_final_email(
    *,
    email_body: str,
    target_name: str,
    sender_name: str,
) -> str:
    """
    Deterministically composes
    final production email.
    """

    first_name = (
        target_name
        .strip()
        .split()[0]
    )

    cleaned_body = (
        email_body.strip()
    )

    return (
        f"Hi {first_name},\n\n"
        f"{cleaned_body}\n\n"
        f"Best,\n"
        f"{sender_name}"
    )


# =========================================================
# FINAL EMAIL FORMATTER
# =========================================================

def format_generated_email(
    *,
    generated_output: Dict[str, Any],
    target_name: str,
    sender_name: str,
) -> Dict[str, str]:

    subject = generated_output.get(
        "subject",
        "",
    )

    email_body = generated_output.get(
        "email_body",
        "",
    )

    formatted_subject = format_subject(
        subject
    )

    formatted_email_body = format_email_body(
        email_body
    )

    composed_email = compose_final_email(
        email_body=formatted_email_body,
        target_name=target_name,
        sender_name=sender_name,
    )

    return {
        "subject": formatted_subject,
        "email_body": composed_email,
    }