"""
file_fetcher.py
---------------
Production-grade PDF fetch layer.

Responsibilities:
- SSRF protection
- Secure PDF download
- Content-Type validation
- File size enforcement
- PDF signature validation

IMPORTANT:
- No AI logic
- No DB logic
"""

import ipaddress
import socket
import requests

from urllib.parse import urlparse
from typing import Optional


from services.validator import (
    ValidationError,
)


# =========================================================
# CONFIG
# =========================================================

_ALLOWED_SCHEMES = {
    "http",
    "https",
}

_BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
}

_TIMEOUT_SECONDS = 20

_MAX_FILE_SIZE_MB = 5

_MAX_FILE_SIZE_BYTES = (
    _MAX_FILE_SIZE_MB * 1024 * 1024
)


# =========================================================
# URL SECURITY VALIDATION
# =========================================================

def validate_remote_url(
    url: str,
) -> None:

    parsed = urlparse(url)

    if parsed.scheme not in _ALLOWED_SCHEMES:

        raise ValidationError(
            code="INVALID_URL_SCHEME",
            field="resume_url_or_linkedin_pdf_url",
            message="Invalid URL scheme.",
            details={
                "received_scheme": parsed.scheme,
                "allowed_schemes": sorted(
                    _ALLOWED_SCHEMES
                ),
            },
        )

    hostname: Optional[str] = (
        parsed.hostname
    )

    if not hostname:

        raise ValidationError(
            code="INVALID_URL",
            field="resume_url_or_linkedin_pdf_url",
            message="Invalid document URL.",
            details={
                "received_url": url,
            },
        )

    if hostname.lower() in _BLOCKED_HOSTS:

        raise ValidationError(
            code="BLOCKED_URL",
            field="resume_url_or_linkedin_pdf_url",
            message="Blocked hostname.",
            details={
                "blocked_host": hostname,
            },
        )

    try:

        resolved_ip = socket.gethostbyname(
            hostname
        )

        ip = ipaddress.ip_address(
            resolved_ip
        )

        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_reserved
            or ip.is_link_local
        ):

            raise ValidationError(
                code="BLOCKED_URL",
                field="resume_url_or_linkedin_pdf_url",
                message=(
                    "Private network URLs are blocked."
                ),
                details={
                    "resolved_ip": resolved_ip,
                },
            )

    except socket.gaierror:

        raise ValidationError(
            code="DNS_RESOLUTION_FAILED",
            field="resume_url_or_linkedin_pdf_url",
            message="Failed to resolve hostname.",
            details={
                "hostname": hostname,
            },
        )

    except ValueError:

        raise ValidationError(
            code="INVALID_IP_ADDRESS",
            field="resume_url_or_linkedin_pdf_url",
            message="Resolved IP address is invalid.",
            details={
                "hostname": hostname,
            },
        )


# =========================================================
# PDF DOWNLOADER
# =========================================================

def download_pdf_from_url(
    url: str,
) -> bytes:
    """
    Downloads validated PDF bytes.
    """

    validate_remote_url(
        url
    )

    headers = {
        "User-Agent": "ColdEmailAI/1.0",
        "Accept": "application/pdf",
    }

    try:

        response = requests.get(
            url,
            timeout=_TIMEOUT_SECONDS,
            headers=headers,
            allow_redirects=True,
            stream=True,
        )

    except requests.Timeout:

        raise ValidationError(
            code="DOWNLOAD_TIMEOUT",
            field="resume_url_or_linkedin_pdf_url",
            message="Document download timed out.",
            details={
                "timeout_seconds": _TIMEOUT_SECONDS,
            },
        )

    except requests.RequestException as e:

        raise ValidationError(
            code="DOWNLOAD_FAILED",
            field="resume_url_or_linkedin_pdf_url",
            message="Failed to download document.",
            details={
                "reason": str(e),
            },
        )

    if response.status_code != 200:

        raise ValidationError(
            code="DOWNLOAD_FAILED",
            field="resume_url_or_linkedin_pdf_url",
            message=(
                f"Document download failed "
                f"(HTTP {response.status_code})."
            ),
            details={
                "status_code": response.status_code,
            },
        )

    content_type = (
        response.headers
        .get("Content-Type", "")
        .lower()
    )

    if (
        "pdf" not in content_type
        and "octet-stream" not in content_type
    ):

        raise ValidationError(
            code="INVALID_DOCUMENT",
            field="resume_url_or_linkedin_pdf_url",
            message="URL does not point to a PDF file.",
            details={
                "received_content_type": content_type,
            },
        )

    content = bytearray()

    downloaded = 0

    for chunk in response.iter_content(
        chunk_size=8192
    ):

        if not chunk:
            continue

        downloaded += len(chunk)

        if downloaded > _MAX_FILE_SIZE_BYTES:

            raise ValidationError(
                code="FILE_TOO_LARGE",
                field="resume_url_or_linkedin_pdf_url",
                message=(
                    f"PDF exceeds "
                    f"{_MAX_FILE_SIZE_MB}MB limit."
                ),
                details={
                    "max_file_size_mb": (
                        _MAX_FILE_SIZE_MB
                    ),
                },
            )

        content.extend(chunk)

    pdf_bytes = bytes(content)

    if not pdf_bytes:

        raise ValidationError(
            code="EMPTY_FILE",
            field="resume_url_or_linkedin_pdf_url",
            message="Downloaded PDF is empty.",
        )

    if not pdf_bytes.startswith(b"%PDF"):

        raise ValidationError(
            code="INVALID_PDF",
            field="resume_url_or_linkedin_pdf_url",
            message=(
                "Downloaded file is not a valid PDF."
            ),
        )

    return pdf_bytes