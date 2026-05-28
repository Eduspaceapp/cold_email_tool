"""
structure_profile_handler.py
----------------------------
Production-grade GPT profile structuring API handler.

Pipeline:
- Validate authentication
- Validate identifiers
- Download PDF
- Validate PDF
- Extract PDF text
- Generate GPT structured profile
- Validate structured output
- Log success/failure

IMPORTANT:
- No FastAPI route definitions
- No DB logic
"""

import json

from fastapi import status
from fastapi.responses import (
    JSONResponse,
    Response,
)

from services.validator import (
    ValidationError,
    validate_resume_url_or_linkedin_pdf_url,
)
from services.structured_profile_validator import validate_structured_profile_output

from services.file_fetcher import download_pdf_from_url

from services.pdf_validator import validate_pdf

from services.extractor import extract_pdf_text

from services.gpt_resume_structurer import generate_structured_resume

from logs.logging_config import (
    logger,
    log_success,
    log_failure,
)

# =========================================================
# CONFIG
# =========================================================

API_TOKEN = "178d741479e2428bca31bd31b5ddcbc0f865c3b1c2d7ec739fe464ca0792c96f"

PROFILE_STRUCTURE_LOG_TYPE = 9

MAX_STRUCTURED_PROFILE_CHARS = 12000


# =========================================================
# ERROR RESPONSE
# =========================================================

def error_response(
    message: str,
    status_code: int,
) -> JSONResponse:

    return JSONResponse(
        status_code=status_code,
        content={
            "status": False,
            "error": message,
            "data": {},
        },
    )


# =========================================================
# MAIN HANDLER
# =========================================================

def structure_profile_handler(
    *,
    token: str,
    uid: int,
    rid: int,
    resume_url_or_linkedin_pdf_url: str,
) -> Response:
    """
    Main GPT structuring handler.
    """

    inputs_payload = {
        "uid": uid,
        "rid": rid,
        "resume_url_or_linkedin_pdf_url": (
            resume_url_or_linkedin_pdf_url
        ),
    }

    try:

        logger.info(
            "STEP 0 | Request received | UID=%s | RID=%s",
            uid,
            rid,
        )

        # =================================================
        # AUTH VALIDATION
        # =================================================

        if token != API_TOKEN:

            log_failure(
                uid=uid,
                rid=rid,
                status=status.HTTP_401_UNAUTHORIZED,
                inputs=inputs_payload,
                error_message="Invalid authentication token.",
                type=PROFILE_STRUCTURE_LOG_TYPE,
            )

            return error_response(
                "Invalid authentication token.",
                status.HTTP_401_UNAUTHORIZED,
            )

        # =================================================
        # IDENTIFIER VALIDATION
        # =================================================

        logger.info(
            "STEP 1 | Validating identifiers"
        )

        if uid <= 0:

            log_failure(
                uid=uid,
                rid=rid,
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                inputs=inputs_payload,
                error_message=(
                    "UID must be a positive integer."
                ),
                type=PROFILE_STRUCTURE_LOG_TYPE,
            )

            return error_response(
                "UID must be a positive integer.",
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        if rid <= 0:

            log_failure(
                uid=uid,
                rid=rid,
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                inputs=inputs_payload,
                error_message=(
                    "RID must be a positive integer."
                ),
                type=PROFILE_STRUCTURE_LOG_TYPE,
            )

            return error_response(
                "RID must be a positive integer.",
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        # =================================================
        # URL VALIDATION
        # =================================================

        logger.info(
            "STEP 2 | Validating document URL"
        )

        validated_url = validate_resume_url_or_linkedin_pdf_url(
            resume_url_or_linkedin_pdf_url
        )

        # =================================================
        # DOWNLOAD PDF
        # =================================================

        logger.info(
            "STEP 3 | Downloading PDF"
        )

        pdf_bytes = download_pdf_from_url(
            validated_url
        )

        # =================================================
        # VALIDATE PDF
        # =================================================

        logger.info(
            "STEP 4 | Validating PDF"
        )

        validate_pdf(
            pdf_bytes
        )

        # =================================================
        # EXTRACT TEXT
        # =================================================

        logger.info(
            "STEP 5 | Extracting PDF text"
        )

        extracted_text = extract_pdf_text(
            pdf_bytes
        )

        if not extracted_text:

            raise ValidationError(
                "EMPTY_EXTRACTION",
                "Failed to extract text from PDF.",
            )

        # =================================================
        # GPT STRUCTURING
        # =================================================

        logger.info(
            "STEP 6 | Generating structured profile via GPT"
        )

        structured_profile = (
            generate_structured_resume(
                resume_text=extracted_text
            )
        )

        validate_structured_profile_output(
            structured_profile
        )

        # =================================================
        # STRUCTURE VALIDATION
        # =================================================

        logger.info(
            "STEP 7 | Validating structured profile"
        )

        if not isinstance(
            structured_profile,
            dict,
        ):

            raise ValidationError(
                "INVALID_PROFILE",
                "Structured profile must be a JSON object.",
            )

        if not structured_profile:

            raise ValidationError(
                "EMPTY_PROFILE",
                "Structured profile is empty.",
            )

        serialized_profile = json.dumps(
            structured_profile,
            ensure_ascii=False,
        )

        if (
            len(serialized_profile)
            > MAX_STRUCTURED_PROFILE_CHARS
        ):

            raise ValidationError(
                "PROFILE_TOO_LARGE",
                "Structured profile exceeds allowed size.",
            )

        # =================================================
        # SUCCESS LOG
        # =================================================

        log_success(
            uid=uid,
            rid=rid,
            inputs=inputs_payload,
            output=structured_profile,
            type=PROFILE_STRUCTURE_LOG_TYPE,
        )

        logger.info(
            "SUCCESS | Structured profile generated | UID=%s | RID=%s",
            uid,
            rid,
        )

        # =================================================
        # SUCCESS RESPONSE
        # =================================================

        return {
            "status": True,
            "error": "",
            "data": {
                "structured_profile": structured_profile,
            },
        }

    # =====================================================
    # VALIDATION ERRORS
    # =====================================================

    except ValidationError as e:

        logger.warning(
            "VALIDATION FAILED | UID=%s | RID=%s | %s",
            uid,
            rid,
            e.message,
        )

        log_failure(
            uid=uid,
            rid=rid,
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            inputs=inputs_payload,
            error_message=e.message,
            type=PROFILE_STRUCTURE_LOG_TYPE,
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,\
            content=e.to_dict(),
        )

    # =====================================================
    # UNEXPECTED ERRORS
    # =====================================================

    except Exception:

        logger.exception(
            "UNHANDLED ERROR | UID=%s | RID=%s",
            uid,
            rid,
        )

        log_failure(
            uid=uid,
            rid=rid,
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            inputs=inputs_payload,
            error_message=(
                "Internal server error during profile structuring."
            ),
            type=PROFILE_STRUCTURE_LOG_TYPE,
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=e.to_dict(),
        )