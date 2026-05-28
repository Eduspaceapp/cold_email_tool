"""
claude_text_cleaner.py
----------------------
Production-grade Claude response parser
for Cold Email AI Tool.

Responsibilities:
- Clean Claude output
- Parse JSON safely
- Validate required structure
- Normalize parsed output
- Reject malformed model outputs
- Return structured validation errors

IMPORTANT:
- No AI logic
- No formatting logic
- No DB logic
"""

import json
import re

from typing import (
    Any,
    Dict,
    Tuple,
)

from services.validator import (
    ValidationError,
)


# =========================================================
# REQUIRED KEYS
# =========================================================

REQUIRED_KEYS = {
    "subject",
    "email_body",
}


# =========================================================
# MARKDOWN CLEANER
# =========================================================

def remove_markdown_wrappers(
    text: str,
) -> str:
    """
    Removes markdown wrappers and
    normalizes unicode punctuation.
    """

    if not isinstance(
        text,
        str,
    ):

        raise ValidationError(
            code="INVALID_CLAUDE_RESPONSE_TYPE",
            field="claude_response",
            message=(
                "Claude response must be text."
            ),
            details={
                "received_type": str(
                    type(text)
                ),
            },
        )

    cleaned = text.strip()

    cleaned = re.sub(
        r"^```json",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )

    cleaned = re.sub(
        r"^```",
        "",
        cleaned,
    )

    cleaned = re.sub(
        r"```$",
        "",
        cleaned,
    )

    cleaned = cleaned.replace(
        "—",
        "-",
    )

    cleaned = cleaned.replace(
        "“",
        '"',
    )

    cleaned = cleaned.replace(
        "”",
        '"',
    )

    return cleaned.strip()


# =========================================================
# JSON EXTRACTION
# =========================================================

def extract_json_block(
    text: str,
) -> str:
    """
    Extracts JSON object safely.
    """

    if not text:

        raise ValidationError(
            code="EMPTY_CLAUDE_RESPONSE",
            field="claude_response",
            message="Claude response is empty.",
        )

    start = text.find("{")

    end = text.rfind("}")

    if start == -1 or end == -1:

        raise ValidationError(
            code="JSON_OBJECT_NOT_FOUND",
            field="claude_response",
            message=(
                "No valid JSON object found "
                "in Claude response."
            ),
            details={
                "response_preview": (
                    text[:500]
                ),
            },
        )

    return text[start:end + 1]


# =========================================================
# STRUCTURE VALIDATION
# =========================================================

def validate_response_structure(
    data: Dict[str, Any],
) -> None:
    """
    Validates parsed Claude response structure.
    """

    if isinstance(
        data,
        list,
    ):

        raise ValidationError(
            code="JSON_ARRAY_RETURNED",
            field="claude_response",
            message=(
                "Claude returned a JSON array "
                "instead of a JSON object."
            ),
        )

    if not isinstance(
        data,
        dict,
    ):

        raise ValidationError(
            code="INVALID_JSON_OBJECT",
            field="claude_response",
            message=(
                "Claude response must be a "
                "JSON object."
            ),
            details={
                "received_type": str(
                    type(data)
                ),
            },
        )

    missing = REQUIRED_KEYS - set(
        data.keys()
    )

    if missing:

        raise ValidationError(
            code="MISSING_REQUIRED_KEYS",
            field="claude_response",
            message=(
                "Claude response is missing "
                "required keys."
            ),
            details={
                "missing_keys": sorted(
                    list(missing)
                ),
                "required_keys": sorted(
                    list(REQUIRED_KEYS)
                ),
            },
        )

    subject = data.get(
        "subject",
    )

    email_body = data.get(
        "email_body",
    )

    if not isinstance(
        subject,
        str,
    ):

        raise ValidationError(
            code="INVALID_SUBJECT_TYPE",
            field="subject",
            message="Subject must be text.",
            details={
                "received_type": str(
                    type(subject)
                ),
            },
        )

    if not isinstance(
        email_body,
        str,
    ):

        raise ValidationError(
            code="INVALID_EMAIL_BODY_TYPE",
            field="email_body",
            message="Email body must be text.",
            details={
                "received_type": str(
                    type(email_body)
                ),
            },
        )

    if not subject.strip():

        raise ValidationError(
            code="EMPTY_SUBJECT",
            field="subject",
            message="Subject cannot be empty.",
        )

    if not email_body.strip():

        raise ValidationError(
            code="EMPTY_EMAIL_BODY",
            field="email_body",
            message="Email body cannot be empty.",
        )


# =========================================================
# MAIN PARSER
# =========================================================

def parse_claude_response(
    response_text: str,
) -> Tuple[
    bool,
    str,
    Dict[str, Any],
]:
    """
    Safely parses Claude response.
    """

    if not response_text:

        return (
            False,
            "Claude response is empty.",
            {},
        )

    try:

        cleaned = (
            remove_markdown_wrappers(
                response_text
            )
        )

        json_block = extract_json_block(
            cleaned
        )

        parsed = json.loads(
            json_block
        )

        validate_response_structure(
            parsed
        )

    except json.JSONDecodeError as e:

        return (
            False,
            (
                "Claude returned invalid JSON: "
                f"{str(e)}"
            ),
            {},
        )

    except ValidationError as e:

        return (
            False,
            e.message,
            {},
        )

    except Exception as e:

        return (
            False,
            (
                "Unexpected Claude parsing failure: "
                f"{str(e)}"
            ),
            {},
        )

    parsed["subject"] = (
        parsed["subject"]
        .strip()
    )

    parsed["email_body"] = (
        parsed["email_body"]
        .strip()
    )

    return (
        True,
        "",
        parsed,
    )