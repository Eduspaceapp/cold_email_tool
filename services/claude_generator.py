"""
claude_generator.py
-------------------
Production-grade Claude API generation layer
for Cold Email AI Tool.

Responsibilities:
- Send prompt to Claude
- Handle retries
- Handle API failures
- Normalize Claude responses
- Return structured provider errors

IMPORTANT:
- No prompt building
- No parsing logic
- No DB logic
"""

import time

from typing import (
    Tuple,
)

from anthropic import (
    APIError,
    APITimeoutError,
    RateLimitError,
)

from config import (
    claude_client,
)

from services.validator import (
    ValidationError,
)


# =========================================================
# CONFIG
# =========================================================

CLAUDE_MODEL = (
    "claude-sonnet-4-20250514"
)

MAX_RETRIES = 3

TEMPERATURE = 0.4

MAX_TOKENS = 1600


# =========================================================
# MAIN GENERATOR
# =========================================================

def generate_claude_text(
    *,
    prompt: str,
) -> Tuple[bool, str]:
    """
    Generates Claude response safely.

    Returns:
    (
        success,
        response_text
    )
    """

    if not prompt:

        raise ValidationError(
            code="EMPTY_PROMPT",
            field="prompt",
            message="Claude prompt is empty.",
        )

    if not isinstance(
        prompt,
        str,
    ):

        raise ValidationError(
            code="INVALID_PROMPT_TYPE",
            field="prompt",
            message=(
                "Claude prompt must be a string."
            ),
            details={
                "received_type": str(
                    type(prompt)
                ),
            },
        )

    retry_delay = 2

    for attempt in range(
        1,
        MAX_RETRIES + 1,
    ):

        try:

            response = (
                claude_client.messages.create(
                    model=CLAUDE_MODEL,
                    max_tokens=MAX_TOKENS,
                    temperature=TEMPERATURE,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                )
            )

            if (
                not response.content
                or len(response.content) == 0
            ):

                raise ValidationError(
                    code="CLAUDE_EMPTY_RESPONSE",
                    field="claude_response",
                    message=(
                        "Claude returned empty response."
                    ),
                )

            generated_text = (
                response.content[0]
                .text
                .strip()
            )

            if not generated_text:

                raise ValidationError(
                    code="CLAUDE_EMPTY_TEXT",
                    field="claude_response",
                    message=(
                        "Claude generated empty text."
                    ),
                )

            return (
                True,
                generated_text,
            )

        except RateLimitError as e:

            if attempt == MAX_RETRIES:

                raise ValidationError(
                    code="CLAUDE_RATE_LIMIT",
                    field="claude_api",
                    message=(
                        "Claude API rate limit exceeded."
                    ),
                    details={
                        "attempt": attempt,
                        "reason": str(e),
                    },
                )

            time.sleep(
                retry_delay
            )

            retry_delay *= 2

        except APITimeoutError as e:

            if attempt == MAX_RETRIES:

                raise ValidationError(
                    code="CLAUDE_TIMEOUT",
                    field="claude_api",
                    message=(
                        "Claude API timeout."
                    ),
                    details={
                        "attempt": attempt,
                        "reason": str(e),
                    },
                )

            time.sleep(
                retry_delay
            )

            retry_delay *= 2

        except APIError as e:

            if attempt == MAX_RETRIES:

                raise ValidationError(
                    code="CLAUDE_API_ERROR",
                    field="claude_api",
                    message=(
                        "Claude API request failed."
                    ),
                    details={
                        "attempt": attempt,
                        "provider_error": str(e),
                    },
                )

            time.sleep(
                retry_delay
            )

            retry_delay *= 2

        except ValidationError:
            raise

        except Exception as e:

            raise ValidationError(
                code="CLAUDE_UNKNOWN_FAILURE",
                field="claude_generator",
                message=(
                    "Unexpected Claude generation failure."
                ),
                details={
                    "reason": str(e),
                },
            )

    raise ValidationError(
        code="CLAUDE_GENERATION_FAILED",
        field="claude_generator",
        message="Claude generation failed.",
    )