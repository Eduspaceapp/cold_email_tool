"""
output_validator.py
-------------------
Production-grade output validation layer
for Cold Email AI Tool.

Responsibilities:
- Validate subject quality
- Validate email body quality
- Detect placeholders
- Detect AI disclaimers
- Detect spam patterns
- Validate structured GPT profile output
- Return structured validation errors

IMPORTANT:
- No formatting logic
- No greeting logic
- No signature logic
- No regeneration logic
"""

import re

from typing import (
    Dict,
    Any,
)

from services.validator import (
    ValidationError,
)


# =========================================================
# AI DISCLAIMER PATTERNS
# =========================================================

AI_DISCLAIMER_PATTERNS = [
    "as an ai",
    "language model",
    "i cannot assist with",
    "i do not have personal opinions",
]

# =========================================================
# COMMON HELPERS
# =========================================================

def _ensure_type(
    value: Any,
    expected_type: type,
    field_path: str,
) -> None:

    if not isinstance(
        value,
        expected_type,
    ):

        raise ValidationError(
            code="OUTPUT_TYPE_ERROR",
            field=field_path,
            message=(
                f"Invalid type at '{field_path}'."
            ),
            details={
                "expected_type": (
                    expected_type.__name__
                ),
                "received_type": str(
                    type(value).__name__
                ),
            },
        )

# =========================================================
# SUBJECT VALIDATOR
# =========================================================

def validate_subject(
    subject: str,
) -> None:
    """
    Validates production-grade
    cold email subject quality.
    """

    if not subject:

        raise ValidationError(
            code="EMPTY_SUBJECT",
            field="subject",
            message="Subject is empty.",
        )

    cleaned = subject.strip()

    words = cleaned.split()

    if len(words) > 8:

        raise ValidationError(
            code="SUBJECT_TOO_LONG",
            field="subject",
            message=(
                "Subject exceeds maximum word limit."
            ),
            details={
                "max_words": 8,
                "received_words": len(words),
            },
        )

    if len(cleaned) > 80:

        raise ValidationError(
            code="SUBJECT_TOO_LONG",
            field="subject",
            message=(
                "Subject exceeds maximum length."
            ),
            details={
                "max_length": 80,
                "received_length": len(cleaned),
            },
        )

    if re.search(
        r"[!?]{2,}",
        cleaned,
    ):

        raise ValidationError(
            code="SUBJECT_EXCESSIVE_PUNCTUATION",
            field="subject",
            message=(
                "Subject contains excessive punctuation."
            ),
        )

    spam_patterns = [
        r"\bfree\b",
        r"\burgent\b",
        r"\bact now\b",
        r"\blimited offer\b",
        r"\bexclusive\b",
        r"\bdon't miss\b",
    ]

    lowered = cleaned.lower()

    for pattern in spam_patterns:

        if re.search(
            pattern,
            lowered,
        ):

            raise ValidationError(
                code="SPAM_SUBJECT",
                field="subject",
                message=(
                    "Subject appears spam-like."
                ),
                details={
                    "matched_pattern": pattern,
                },
            )

    letters = re.sub(
        r"[^A-Za-z]",
        "",
        cleaned,
    )

    if (
        letters
        and letters.isupper()
    ):

        raise ValidationError(
            code="ALL_CAPS_SUBJECT",
            field="subject",
            message=(
                "Subject cannot be fully uppercase."
            ),
        )


# =========================================================
# PLACEHOLDER DETECTOR
# =========================================================

def detect_placeholders(
    text: str,
) -> None:
    """
    Detects unresolved placeholders.
    """

    placeholder_patterns = [

        # brackets
        r"\[.*?\]",
        r"\{\{.*?\}\}",
        r"\(.*?name.*?\)",

        # template variables
        r"<.*?>",

        # unresolved placeholders
        r"\byour name\b",
        r"\bcompany name\b",
        r"\bhiring manager\b",
        r"\brecipient name\b",
        r"\binsert .*?\b",
        r"\btbd\b",
    ]

    lowered = text.lower()

    for pattern in placeholder_patterns:

        if re.search(
            pattern,
            lowered,
        ):

            raise ValidationError(
                code="PLACEHOLDER_DETECTED",
                field="email_body",
                message=(
                    "Generated output contains "
                    "unresolved placeholders."
                ),
                details={
                    "matched_pattern": pattern,
                },
            )


# =========================================================
# AI DISCLAIMER DETECTOR
# =========================================================

def detect_ai_disclaimers(
    text: str,
) -> None:

    lowered = text.lower()

    for pattern in AI_DISCLAIMER_PATTERNS:

        if pattern in lowered:

            raise ValidationError(
                code="AI_DISCLAIMER_DETECTED",
                field="email_body",
                message=(
                    "Generated output contains AI disclaimer."
                ),
                details={
                    "matched_pattern": pattern,
                },
            )


# =========================================================
# OPENING VALIDATOR
# =========================================================

def validate_opening(
    email_body: str,
) -> None:
    """
    Validates against generic AI-style openings.
    """

    normalized = re.sub(
        r"\s+",
        " ",
        email_body.lower(),
    ).strip()

    opening_window = normalized[:250]

    banned_patterns = [

        r"\bi hope this email finds you well\b",
        r"\bi hope you're doing well\b",
        r"\bi wanted to reach out\b",
        r"\bmy name is .* and i'm reaching out\b",
        r"\bi came across your profile\b",
        r"\bi recently came across your work\b",
    ]

    for pattern in banned_patterns:

        if re.search(
            pattern,
            opening_window,
        ):

            raise ValidationError(
                code="GENERIC_OPENING",
                field="email_body",
                message=(
                    "Generated email contains "
                    "generic opening language."
                ),
                details={
                    "matched_pattern": pattern,
                },
            )


# =========================================================
# EMAIL LENGTH VALIDATOR
# =========================================================

def validate_email_length(
    email_body: str,
) -> None:

    word_count = len(
        email_body.split()
    )

    if word_count < 50:

        raise ValidationError(
            code="EMAIL_TOO_SHORT",
            field="email_body",
            message=(
                "Generated email is too short."
            ),
            details={
                "minimum_words": 50,
                "received_words": word_count,
            },
        )

    if word_count > 200:

        raise ValidationError(
            code="EMAIL_TOO_LONG",
            field="email_body",
            message=(
                "Generated email exceeds maximum length."
            ),
            details={
                "maximum_words": 200,
                "received_words": word_count,
            },
        )


# =========================================================
# STRUCTURE VALIDATOR
# =========================================================

def validate_email_structure(
    email_body: str,
) -> None:
    """
    Validates structural cleanliness
    of generated email.
    """

    cleaned = email_body.strip()

    markdown_patterns = [
        r"```",
        r"^#",
        r"\*\*",
        r"__",
    ]

    for pattern in markdown_patterns:

        if re.search(
            pattern,
            cleaned,
            flags=re.MULTILINE,
        ):

            raise ValidationError(
                code="MARKDOWN_LEAKAGE",
                field="email_body",
                message=(
                    "Generated email contains "
                    "markdown leakage."
                ),
                details={
                    "matched_pattern": pattern,
                },
            )

    json_patterns = [
        r'"\s*subject\s*"\s*:',
        r'"\s*email_body\s*"\s*:',
        r"^\s*\{",
        r"\}\s*$",
    ]

    json_hits = 0

    for pattern in json_patterns:

        if re.search(
            pattern,
            cleaned,
            flags=re.MULTILINE,
        ):
            json_hits += 1

    if json_hits >= 2:

        raise ValidationError(
            code="JSON_LEAKAGE",
            field="email_body",
            message=(
                "Generated email contains "
                "JSON leakage."
            ),
        )


# =========================================================
# CTA VALIDATOR
# =========================================================

def validate_cta(
    email_body: str,
) -> None:
    """
    Validates presence of a soft conversational CTA.
    """

    paragraphs = [
        p.strip().lower()
        for p in email_body.split("\n\n")
        if p.strip()
    ]

    if not paragraphs:

        raise ValidationError(
            code="MISSING_CTA",
            field="email_body",
            message="Generated email is missing CTA.",
        )

    closing_section = " ".join(
        paragraphs[-2:]
    )

    cta_patterns = [

        # conversational ask
        r"\bwould you be open to\b",
        r"\bopen to a conversation\b",
        r"\bworth a conversation\b",
        r"\bwould it make sense\b",
        r"\binterested in discussing\b",

        # meeting/discussion intent
        r"\bbrief conversation\b",
        r"\bquick conversation\b",
        r"\bshort conversation\b",
        r"\bcompare notes\b",
        r"\bchat further\b",

        # soft scheduling
        r"\b15 minutes\b",
        r"\b20 minutes\b",
        r"\b30 minutes\b",

        # openness
        r"\bhappy to discuss\b",
        r"\bhappy to share\b",
        r"\bglad to discuss\b",
        r"\bwould value your thoughts\b",

        # soft recipient-directed ask
        r"\bif you're open\b",
        r"\bif useful\b",
        r"\bif that would be useful\b",
    ]

    for pattern in cta_patterns:

        if re.search(
            pattern,
            closing_section,
        ):
            return

    raise ValidationError(
        code="MISSING_CTA",
        field="email_body",
        message=(
            "Generated email is missing "
            "a conversational CTA."
        ),
        details={
            "checked_section": (
                closing_section[:300]
            ),
        },
    )


# =========================================================
# EMAIL BODY VALIDATOR
# =========================================================

def validate_email_body(
    email_body: str,
) -> None:

    if not email_body:

        raise ValidationError(
            code="EMPTY_EMAIL_BODY",
            field="email_body",
            message=(
                "Generated email body is empty."
            ),
        )

    validators = [
        detect_placeholders,
        detect_ai_disclaimers,
        validate_opening,
        validate_email_length,
        validate_email_structure,
        validate_cta,
    ]

    for validator in validators:

        validator(
            email_body
        )

# =========================================================
# MASTER OUTPUT VALIDATOR
# =========================================================

def validate_generated_output(
    generated_data: Dict[str, Any]
) -> None:

    if not isinstance(
        generated_data,
        dict,
    ):

        raise ValidationError(
            code="INVALID_OUTPUT_TYPE",
            field="generated_output",
            message=(
                "Generated output must be a dictionary."
            ),
            details={
                "received_type": str(
                    type(generated_data)
                ),
            },
        )

    subject = generated_data.get(
        "subject",
        "",
    )

    email_body = generated_data.get(
        "email_body",
        "",
    )

    validate_subject(
        subject
    )

    validate_email_body(
        email_body
    )