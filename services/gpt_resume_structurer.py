"""
GPT Resume Structurer (GPT-1)
------------------------------
Responsible for:
- Sending resume text to GPT-5
- Loading external prompt template
- Enforcing strict JSON output mode
- Retrying once on failure
"""

import os
import json
import re

from pathlib import Path

from typing import (
    Dict,
    Any,
)

from openai import AzureOpenAI

from config import client
from config import deployment_name

from logs.logging_config import logger

from services.validator import (
    ValidationError,
)


AZURE_ENDPOINT = os.getenv(
    "endpoint"
)

AZURE_API_KEY = os.getenv(
    "subscription_key"
)

AZURE_API_VERSION = os.getenv(
    "api_version"
)

AZURE_DEPLOYMENT = os.getenv(
    "deployment"
)

MAX_RETRIES = 2


# =========================================================
# PROMPT LOADER
# =========================================================

def _load_prompt(
    filename: str,
) -> str:

    prompt_path = (
        Path(__file__)
        .resolve()
        .parent.parent
        / "prompts"
        / filename
    )

    if not prompt_path.exists():

        raise ValidationError(
            code="PROMPT_NOT_FOUND",
            field="prompt_file",
            message=(
                f"Prompt file '{filename}' "
                f"not found."
            ),
            details={
                "filename": filename,
                "resolved_path": str(
                    prompt_path
                ),
            },
        )

    try:

        return prompt_path.read_text(
            encoding="utf-8"
        )

    except Exception as e:

        raise ValidationError(
            code="PROMPT_READ_FAILED",
            field="prompt_file",
            message="Failed to read prompt file.",
            details={
                "filename": filename,
                "reason": str(e),
            },
        )


# =========================================================
# ROBUST JSON PARSER
# =========================================================

def _clean_json_response(
    raw_content: str,
) -> Dict[str, Any]:

    if (
        not raw_content
        or not isinstance(raw_content, str)
    ):

        raise ValidationError(
            code="STRUCTURE_EMPTY_RESPONSE",
            field="gpt_response",
            message="GPT returned empty response.",
        )

    cleaned = re.sub(
        r"```json|```",
        "",
        raw_content,
        flags=re.IGNORECASE,
    ).strip()

    match = re.search(
        r"\{.*\}",
        cleaned,
        re.DOTALL,
    )

    if not match:

        raise ValidationError(
            code="STRUCTURE_JSON_NOT_FOUND",
            field="gpt_response",
            message=(
                "No valid JSON object found "
                "in GPT response."
            ),
            details={
                "response_preview": (
                    cleaned[:500]
                ),
            },
        )

    try:

        parsed = json.loads(
            match.group(0)
        )

    except json.JSONDecodeError as e:

        raise ValidationError(
            code="STRUCTURE_JSON_INVALID",
            field="gpt_response",
            message="Invalid JSON from GPT.",
            details={
                "json_error": str(e),
            },
        )

    if not isinstance(parsed, dict):

        raise ValidationError(
            code="STRUCTURE_JSON_OBJECT_REQUIRED",
            field="gpt_response",
            message=(
                "GPT response must be a "
                "JSON object."
            ),
            details={
                "received_type": str(
                    type(parsed)
                ),
            },
        )

    return parsed


# =========================================================
# MAIN FUNCTION
# =========================================================

def generate_structured_resume(
    *,
    resume_text: str,
) -> Dict[str, Any]:

    logger.info(
        "Starting GPT resume structuring."
    )

    if not resume_text:

        raise ValidationError(
            code="EMPTY_RESUME_TEXT",
            field="resume_text",
            message="Resume text is empty.",
        )

    if not isinstance(
        resume_text,
        str,
    ):

        raise ValidationError(
            code="INVALID_RESUME_TEXT",
            field="resume_text",
            message=(
                "Resume text must be a string."
            ),
            details={
                "received_type": str(
                    type(resume_text)
                ),
            },
        )

    system_prompt = _load_prompt(
        "resume_struct_prompt.txt"
    )

    last_error_message = None

    for attempt in range(
        MAX_RETRIES + 1
    ):

        try:

            logger.info(
                (
                    "Calling GPT-5 for resume "
                    "structuring | Attempt=%s"
                ),
                attempt + 1,
            )

            if attempt == 0:

                user_prompt = f"""
RAW RESUME TEXT
---------------
{resume_text}
"""

            else:

                user_prompt = f"""
Previous output failed validation.

ERROR:
{last_error_message}

STRICT FIX INSTRUCTIONS:
- Ensure ALL required fields are present
- Ensure NO empty fields where values are expected
- Ensure ALL "quantified_result" fields contain measurable values
- Maintain strict JSON format

Resume Text:
{resume_text}
"""

            response = (
                client.chat.completions.create(
                    model=deployment_name,
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt,
                        },
                        {
                            "role": "user",
                            "content": user_prompt,
                        },
                    ],
                    temperature=0,
                    response_format={
                        "type": "json_object"
                    },
                    max_tokens=5000,
                    timeout=30,
                )
            )

            if (
                not response.choices
                or not response.choices[0]
                .message.content
            ):

                raise ValidationError(
                    code="STRUCTURE_NO_RESPONSE",
                    field="gpt_response",
                    message=(
                        "GPT did not return "
                        "any content."
                    ),
                )

            raw_content = (
                response
                .choices[0]
                .message.content
            )

            logger.debug(
                (
                    "RAW GPT OUTPUT "
                    "(truncated): %s"
                ),
                raw_content[:1000],
            )

            structured_json = (
                _clean_json_response(
                    raw_content
                )
            )

            logger.info(
                (
                    "Resume structuring "
                    "completed successfully."
                )
            )

            return structured_json

        except ValidationError as e:

            logger.warning(
                (
                    "Validation failed "
                    "| Attempt=%s | Error=%s"
                ),
                attempt + 1,
                e.message,
            )

            last_error_message = (
                e.message
            )

            if attempt >= MAX_RETRIES:
                raise

        except Exception as e:

            logger.exception(
                (
                    "Unexpected error during "
                    "resume structuring "
                    "| Attempt=%s"
                ),
                attempt + 1,
            )

            if attempt >= MAX_RETRIES:

                raise ValidationError(
                    code="STRUCTURE_GPT_FAILURE",
                    field="gpt_resume_structurer",
                    message=(
                        "Failed to generate "
                        "structured resume."
                    ),
                    details={
                        "reason": str(e),
                    },
                )

    raise ValidationError(
        code="STRUCTURE_UNKNOWN_FAILURE",
        field="gpt_resume_structurer",
        message=(
            "Unknown failure during "
            "resume structuring."
        ),
    )