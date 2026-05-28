"""
main.py
-------
Production-grade FastAPI entrypoint
for Cold Email AI Tool.
"""

from fastapi import (
    FastAPI,
    Request,
    status,
)

from fastapi.middleware.cors import (
    CORSMiddleware,
)

from fastapi.responses import (
    JSONResponse,
)

from fastapi.exceptions import (
    RequestValidationError,
)

from json import (
    JSONDecodeError,
)

from schemas.models import (
    StructureProfileRequest,
    StructureProfileResponse,
    GenerateColdEmailRequest,
    GenerateColdEmailResponse,
)

from api.structure_profile_handler import (
    structure_profile_handler,
)

from api.generate_mail_handler import (
    generate_mail_handler,
)

from logs.logging_config import (
    logger,
    log_failure,
)


# =========================================================
# FASTAPI INIT
# =========================================================

app = FastAPI(
    title="Cold Email AI Backend",
    version="1.0.0",
    description=(
        "Production-grade Cold Email AI API"
    ),
)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# ERROR RESPONSE
# =========================================================

def error_response(
    message: str,
    status_code: int,
):

    return JSONResponse(
        status_code=status_code,
        content={
            "status": False,
            "error": message,
            "data": {},
        },
    )


# =========================================================
# LOG TYPE RESOLUTION
# =========================================================

def resolve_log_type_from_path(
    path: str,
) -> int:

    if path.startswith(
        "/cold-email/structure-profile"
    ):
        return 9

    if path.startswith(
        "/cold-email/generate-cold-email"
    ):
        return 10

    return -1


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/health")
async def health():

    return {
        "status": "ok",
    }


# =========================================================
# GLOBAL VALIDATION HANDLER
# =========================================================

@app.exception_handler(
    RequestValidationError
)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):

    logger.warning(
        "REQUEST VALIDATION FAILED | PATH=%s",
        request.url.path,
    )

    log_failure(
        uid=0,
        rid=0,
        status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        inputs={},
        error_message="Invalid request payload.",
        type=resolve_log_type_from_path(
            request.url.path
        ),
    )

    return error_response(
        "Invalid request payload.",
        status.HTTP_422_UNPROCESSABLE_ENTITY,
    )


# =========================================================
# MALFORMED JSON HANDLER
# =========================================================

@app.exception_handler(
    JSONDecodeError
)
async def json_decode_exception_handler(
    request: Request,
    exc: JSONDecodeError,
):

    logger.warning(
        "MALFORMED JSON | PATH=%s",
        request.url.path,
    )

    log_failure(
        uid=0,
        rid=0,
        status=status.HTTP_400_BAD_REQUEST,
        inputs={},
        error_message="Malformed JSON request.",
        type=resolve_log_type_from_path(
            request.url.path
        ),
    )

    return error_response(
        "Malformed JSON request.",
        status.HTTP_400_BAD_REQUEST,
    )


# =========================================================
# UNHANDLED EXCEPTION HANDLER
# =========================================================

@app.exception_handler(
    Exception
)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):

    logger.exception(
        "UNHANDLED SERVER ERROR"
    )

    log_failure(
        uid=0,
        rid=0,
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        inputs={},
        error_message="Internal server error.",
        type=resolve_log_type_from_path(
            request.url.path
        ),
    )

    return error_response(
        "Internal server error.",
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


# =========================================================
# API 1 — STRUCTURE PROFILE
# =========================================================

@app.post(
    "/cold-email/structure-profile",
    response_model=StructureProfileResponse,
)
def structure_profile_api(
    request: StructureProfileRequest,
):

    return structure_profile_handler(
        token=request.token,
        uid=request.uid,
        rid=request.rid,
        resume_url_or_linkedin_pdf_url=(
            str(
                request
                .resume_url_or_linkedin_pdf_url
            )
        ),
    )


# =========================================================
# API 2 — GENERATE EMAIL
# =========================================================

@app.post(
    "/cold-email/generate-cold-email",
    response_model=GenerateColdEmailResponse,
)
def generate_email_api(
    request: GenerateColdEmailRequest,
):

    return generate_mail_handler(
        token=request.token,
        uid=request.uid,
        rid=request.rid,
        structured_profile=(
            request.structured_profile
        ),
        target_name=request.target_name,
        company_name=request.company_name,
        role_title=request.role_title,
        recipient_context=request.recipient_context,
        email_purpose=request.email_purpose,
        tone=request.tone,
    )