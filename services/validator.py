"""
validator.py
-------------
Production-grade validation layer
for Cold Email AI Tool.

Responsibilities:
- Validate API inputs
- Validate URL inputs
- Validate text fields
- Prevent prompt injection
- Normalize user inputs
- Enforce deterministic validation
- Return structured validation errors

IMPORTANT:
- No HTTP logic
- No AI logic
- No DB logic
"""

import re

from typing import (
    Dict,
    Any,
)

from urllib.parse import (
    urlparse,
)


# =========================================================
# STRUCTURED VALIDATION ERROR
# =========================================================

class ValidationError(Exception):
    """
    Production-grade structured validation error.
    """

    def __init__(
        self,
        code: str,
        message: str,
        field: str = "",
        details: Dict[str, Any] | None = None,
    ):

        self.code = code
        self.message = message
        self.field = field
        self.details = details or {}

        super().__init__(message)

    def to_dict(
        self,
    ) -> Dict[str, Any]:

        return {
            "status": False,
            "error": {
                "code": self.code,
                "field": self.field,
                "message": self.message,
                "details": self.details,
            },
            "data": {},
        }


# =========================================================
# CONSTANTS
# =========================================================

MIN_CONTEXT_LENGTH = 15

MAX_CONTEXT_LENGTH = 2000

MAX_URL_LENGTH = 1000

MAX_FIELD_LENGTH = 200

ALLOWED_EMAIL_PURPOSES = {
    "networking",
    "job application",
    "internship",
    "research",
    "collaboration",
    "referral",
}

ALLOWED_TONES = {
    "professional",
    "professional warm",
    "technical",
    "networking",
    "founder",
}

ALLOWED_SCHEMES = {
    "http",
    "https",
}


# =========================================================
# INJECTION PATTERNS
# =========================================================

INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"forget previous instructions",
    r"system prompt",
    r"you are chatgpt",
    r"<\|.*?\|>",
    r"\[system\]",
    r"\[/system\]",
    r"<script.*?>.*?</script>",
]


# =========================================================
# TEXT SANITIZER
# =========================================================

def sanitize_text_input(
    text: str,
) -> str:
    """
    Cleans unsafe characters
    and normalizes whitespace.
    """

    if not isinstance(text, str):

        raise ValidationError(
            code="INVALID_TEXT",
            field="unknown",
            message="Input must be text.",
            details={
                "received_type": str(type(text)),
            },
        )

    cleaned = text.strip()

    cleaned = re.sub(
        r"[\x00-\x1f\x7f-\x9f]",
        "",
        cleaned,
    )

    cleaned = cleaned.replace(
        '"',
        "'",
    )

    cleaned = re.sub(
        r"\s+",
        " ",
        cleaned,
    )

    for pattern in INJECTION_PATTERNS:

        cleaned = re.sub(
            pattern,
            "",
            cleaned,
            flags=re.IGNORECASE,
        )

    return cleaned.strip()


# =========================================================
# REPETITIVE PATTERN DETECTOR
# =========================================================

def validate_repetitive_patterns(
    *,
    text: str,
    field_name: str,
) -> None:
    """
    Detects spammy repetitive input.
    """

    if re.fullmatch(
        r"(.)\1{10,}",
        text,
    ):

        raise ValidationError(
            code="REPETITIVE_INPUT",
            field=field_name,
            message="Input appears excessively repetitive.",
            details={
                "reason": "single_character_repetition",
            },
        )

    if (
        len(set(text.lower())) <= 2
        and len(text) > 20
    ):

        raise ValidationError(
            code="REPETITIVE_INPUT",
            field=field_name,
            message="Input appears excessively repetitive.",
            details={
                "reason": "low_character_variation",
            },
        )


# =========================================================
# GENERIC FIELD VALIDATOR
# =========================================================

def validate_generic_field(
    *,
    value: str,
    field_name: str,
    min_length: int = 2,
    max_length: int = MAX_FIELD_LENGTH,
) -> str:
    """
    Generic deterministic field validator.
    """

    if value is None:

        raise ValidationError(
            code="FIELD_REQUIRED",
            field=field_name,
            message=f"{field_name} is required.",
            details={
                "received": None,
            },
        )

    cleaned = sanitize_text_input(
        value
    )

    validate_repetitive_patterns(
        text=cleaned,
        field_name=field_name,
    )

    if len(cleaned) < min_length:

        raise ValidationError(
            code="FIELD_TOO_SHORT",
            field=field_name,
            message=f"{field_name} appears too short.",
            details={
                "minimum_length": min_length,
                "received_length": len(cleaned),
            },
        )

    if len(cleaned) > max_length:

        raise ValidationError(
            code="FIELD_TOO_LONG",
            field=field_name,
            message=f"{field_name} exceeds maximum length.",
            details={
                "maximum_length": max_length,
                "received_length": len(cleaned),
            },
        )

    return cleaned


# =========================================================
# TARGET NAME
# =========================================================

def validate_target_name(
    name: str,
) -> str:

    return validate_generic_field(
        value=name,
        field_name="target_name",
        min_length=2,
        max_length=100,
    )


# =========================================================
# COMPANY NAME
# =========================================================

def validate_company_name(
    company: str,
) -> str:

    return validate_generic_field(
        value=company,
        field_name="company_name",
        min_length=2,
        max_length=150,
    )


# =========================================================
# ROLE TITLE
# =========================================================

def validate_role_title(
    role: str,
) -> str:

    return validate_generic_field(
        value=role,
        field_name="role_title",
        min_length=2,
        max_length=150,
    )


# =========================================================
# RECIPIENT CONTEXT
# =========================================================

def validate_recipient_context(
    context: str,
) -> str:

    return validate_generic_field(
        value=context,
        field_name="recipient_context",
        min_length=MIN_CONTEXT_LENGTH,
        max_length=MAX_CONTEXT_LENGTH,
    )


# =========================================================
# EMAIL PURPOSE
# =========================================================

def validate_email_purpose(
    purpose: str,
) -> str:

    if not purpose:

        raise ValidationError(
            code="INVALID_PURPOSE",
            field="email_purpose",
            message="email_purpose is required.",
        )

    cleaned = (
        purpose
        .strip()
        .lower()
    )

    if cleaned not in ALLOWED_EMAIL_PURPOSES:

        raise ValidationError(
            code="INVALID_PURPOSE",
            field="email_purpose",
            message="Unsupported email purpose.",
            details={
                "received": cleaned,
                "allowed_values": sorted(
                    ALLOWED_EMAIL_PURPOSES
                ),
            },
        )

    return cleaned


# =========================================================
# TONE
# =========================================================

def validate_tone(
    tone: str,
) -> str:

    if not tone:

        raise ValidationError(
            code="INVALID_TONE",
            field="tone",
            message="tone is required.",
        )

    cleaned = (
        tone
        .strip()
        .lower()
    )

    if cleaned not in ALLOWED_TONES:

        raise ValidationError(
            code="INVALID_TONE",
            field="tone",
            message="Unsupported tone selected.",
            details={
                "received": cleaned,
                "allowed_values": sorted(
                    ALLOWED_TONES
                ),
            },
        )

    return cleaned


# =========================================================
# DOCUMENT URL VALIDATION
# =========================================================

def validate_resume_url_or_linkedin_pdf_url(
    url: str,
) -> str:
    """
    Validates uploaded document URL.
    """

    field_name = (
        "resume_url_or_linkedin_pdf_url"
    )

    if not url:

        raise ValidationError(
            code="INVALID_URL",
            field=field_name,
            message="Document URL is required.",
        )

    cleaned = url.strip()

    if len(cleaned) > MAX_URL_LENGTH:

        raise ValidationError(
            code="INVALID_URL",
            field=field_name,
            message="Document URL exceeds maximum length.",
            details={
                "maximum_length": MAX_URL_LENGTH,
                "received_length": len(cleaned),
            },
        )

    parsed = urlparse(
        cleaned
    )

    if parsed.scheme not in ALLOWED_SCHEMES:

        raise ValidationError(
            code="INVALID_URL_SCHEME",
            field=field_name,
            message=(
                "Document URL must begin with "
                "http:// or https://"
            ),
            details={
                "received_scheme": parsed.scheme,
                "allowed_schemes": sorted(
                    ALLOWED_SCHEMES
                ),
            },
        )

    if not parsed.netloc:

        raise ValidationError(
            code="INVALID_URL",
            field=field_name,
            message="Invalid document URL.",
            details={
                "received_url": cleaned,
            },
        )

    return cleaned