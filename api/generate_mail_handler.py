"""
generate_mail_handler.py
------------------------
Production-grade Claude cold email generation API.

Pipeline:
- Validate authentication
- Validate identifiers
- Validate structured profile
- Build Claude prompt
- Generate cold email
- Parse Claude JSON
- Humanize output
- Validate output
- Format output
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

from services.email_profile_builder import build_email_generation_profile

from services.validator import (
    ValidationError,
    validate_target_name,
    validate_company_name,
    validate_role_title,
    validate_recipient_context,
    validate_email_purpose,
    validate_tone,
)

from services.prompt_builder import (
    build_generation_prompt,
)

from services.structured_profile_validator import (
    validate_structured_profile_output,  
)
from services.claude_generator import (
    generate_claude_text,
)

from services.claude_text_cleaner import (
    parse_claude_response,
)

from services.humanizer import (
    humanize_email_body,
)

from services.output_validator import (
    validate_generated_output,
)

from services.email_formatter import (
    format_generated_email,
)

from logs.logging_config import (
    logger,
    log_success,
    log_failure,
)


# =========================================================
# CONFIG
# =========================================================

API_TOKEN = "178d741479e2428bca31bd31b5ddcbc0f865c3b1c2d7ec739fe464ca0792c96f"

COLD_EMAIL_LOG_TYPE = 10

MAX_PROFILE_CHARS = 12000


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

def generate_mail_handler(
    *,
    token: str,
    uid: int,
    rid: int,
    structured_profile: dict,
    target_name: str,
    company_name: str,
    role_title: str,
    recipient_context: str,
    email_purpose: str,
    tone: str,
) -> dict | JSONResponse:
    """
    Main Claude cold email generation handler.
    """

    inputs_payload = {
        "uid": uid,
        "rid": rid,
        "structured_profile": structured_profile,
        "target_name": target_name,
        "company_name": company_name,
        "role_title": role_title,
        "recipient_context": recipient_context,
        "email_purpose": email_purpose,
        "tone": tone,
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
                type=COLD_EMAIL_LOG_TYPE,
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
                type=COLD_EMAIL_LOG_TYPE,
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
                type=COLD_EMAIL_LOG_TYPE,
            )

            return error_response(
                "RID must be a positive integer.",
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        # =================================================
        # STRUCTURED PROFILE VALIDATION
        # =================================================

        logger.info(
            "STEP 2 | Validating structured profile"
        )

        if not structured_profile:

            raise ValidationError(
                "EMPTY_PROFILE",
                "Structured profile is empty.",
            )
        
        validate_structured_profile_output(
            structured_profile
        )

        serialized_profile = json.dumps(
            structured_profile,
            ensure_ascii=False,
        )

        if (
            len(serialized_profile)
            > MAX_PROFILE_CHARS
        ):

            raise ValidationError(
                "PROFILE_TOO_LARGE",
                "Structured profile exceeds allowed size.",
            )

        # =================================================
        # FIELD VALIDATION
        # =================================================

        logger.info(
            "STEP 3 | Validating request fields"
        )

        target_name = validate_target_name(
            target_name
        )

        company_name = validate_company_name(
            company_name
        )

        role_title = validate_role_title(
            role_title
        )

        recipient_context = (
            validate_recipient_context(
                recipient_context
            )
        )

        email_purpose = validate_email_purpose(
            email_purpose
        )

        tone = validate_tone(
            tone
        )

        email_profile = build_email_generation_profile(structured_profile)

        serialized_email_profile = json.dumps(
            email_profile,
            ensure_ascii=False,
        )

        if len(serialized_email_profile) > 6000:
            raise ValidationError(
                code= "EMAIL_PROFILE_TOO_LARGE",
                field = "structured_profile",
                message="Email generation profile exceeds allowed size.",
            )

        # =================================================
        # BUILD PROMPT
        # =================================================

        logger.info(
            "STEP 4 | Building Claude prompt"
        )

        prompt = build_generation_prompt(
            target_name=target_name,
            company_name=company_name,
            role_title=role_title,
            recipient_context=recipient_context,
            email_purpose=email_purpose,
            structured_resume_json=email_profile,
            tone=tone,
        )

        # =================================================
        # CLAUDE GENERATION
        # =================================================

        logger.info(
            "STEP 5 | Generating cold email via Claude"
        )

        success, raw_output = (
            generate_claude_text(
                prompt=prompt
            )
        )

        if not success:

            raise ValidationError(
                "CLAUDE_GENERATION_FAILED",
                raw_output,
            )

        # =================================================
        # PARSE CLAUDE RESPONSE
        # =================================================

        logger.info(
            "STEP 6 | Parsing Claude response"
        )

        (
            success,
            parse_error,
            parsed_output,
        ) = parse_claude_response(
            raw_output
        )

        if not success:

            raise ValidationError(
                "INVALID_CLAUDE_OUTPUT",
                parse_error,
            )

        # =================================================
        # HUMANIZE OUTPUT
        # =================================================

        logger.info(
            "STEP 7 | Humanizing email output"
        )

        humanized_output = (
            humanize_email_body(
                parsed_output["email_body"]
            )
        )

        parsed_output["email_body"] = humanized_output

        # =================================================
        # VALIDATE OUTPUT
        # =================================================

        logger.info(
            "STEP 8 | Validating final output"
        )

        validate_generated_output(
            parsed_output
        )

        # =================================================
        # FORMAT OUTPUT
        # =================================================

        logger.info(
            "STEP 9 | Formatting final output"
        )

        sender_name = (
            structured_profile[
                "candidate_profile"
            ]["full_name"]
        )
        
        final_output = format_generated_email(
            generated_output=parsed_output,
            target_name=target_name,
            sender_name=sender_name,
        )

        # =================================================
        # SUCCESS LOG
        # =================================================

        log_success(
            uid=uid,
            rid=rid,
            inputs=inputs_payload,
            output=final_output,
            type=COLD_EMAIL_LOG_TYPE,
        )

        logger.info(
            "SUCCESS | Cold email generated | UID=%s | RID=%s",
            uid,
            rid,
        )

        # =================================================
        # SUCCESS RESPONSE
        # =================================================

        return {
            "status": True,
            "error": "",
            "data": final_output,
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
            type=COLD_EMAIL_LOG_TYPE,
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "status": False,
                "error": e.message,
                "data": {},
            },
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
                "Internal server error during cold email generation."
            ),
            type=COLD_EMAIL_LOG_TYPE,
        )

        return error_response(
            "Internal server error during cold email generation.",
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )