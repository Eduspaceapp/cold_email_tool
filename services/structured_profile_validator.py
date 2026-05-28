"""
structured_profile_validator.py
-------------------------------
Production-grade structured profile validation layer
for Cold Email AI Tool.

Responsibilities:
- Validate GPT structured resume output
- Validate Claude structured profile input
- Enforce deterministic schema contracts
- Validate nested object structures
- Validate required fields
- Validate semantic data quality
- Detect markdown leakage
- Detect prompt/system leakage
- Validate measurable impact metrics
- Return structured validation errors

IMPORTANT:
- No AI logic
- No HTTP logic
- No DB logic
- No formatting logic
- No prompt generation logic

This validator acts as the single source of truth
for all structured profile schema validation
across the entire cold email pipeline.
"""

import re
import json 
from typing import Dict, Any
from venv import logger
from services.validator import ValidationError


MIN_NARRATIVE_LENGTH = 80
MIN_TOTAL_METRICS = 0

# =========================================================
# COMMON HELPERS
# =========================================================

def _ensure_type(value: Any, expected_type: type, field_path: str):
    if not isinstance(value, expected_type):
        raise ValidationError(
            "OUTPUT_TYPE_ERROR",
            f"Invalid type at '{field_path}'. Expected {expected_type.__name__}."
        )


def _ensure_key(obj: Dict[str, Any], key: str, parent: str):
    if key not in obj:
        raise ValidationError(
            "OUTPUT_FIELD_MISSING",
            f"Missing required field '{parent}.{key}'."
        )


def _ensure_non_empty_string(value: Any, field_path: str, min_length: int = 1):

    _ensure_type(value, str, field_path)

    cleaned = value.strip()

    if len(cleaned) < min_length:
        raise ValidationError(
            "OUTPUT_EMPTY_FIELD",
            f"Field '{field_path}' is too short or empty."
        )


def _ensure_list(value: Any, field_path: str):
    _ensure_type(value, list, field_path)


def _reject_markdown(text: str, field_path: str):

    if "```" in text:
        raise ValidationError(
            "OUTPUT_MARKDOWN_DETECTED",
            f"Markdown fences detected in '{field_path}'."
        )


def _reject_prompt_leakage(text: str, field_path: str):

    forbidden_markers = [
        "system:",
        "assistant:",
        "you are chatgpt",
        "ignore previous instructions",
    ]

    lowered = text.lower()

    for marker in forbidden_markers:
        if marker in lowered:
            raise ValidationError(
                "CL_SYSTEM_LEAKAGE",
                f"System-level text detected in '{field_path}'."
            )


# ---------------------------------------------------------
# SEMANTIC VALIDATION HELPERS
# ---------------------------------------------------------

def _ensure_quantified(value: str, field_path: str):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            "OUTPUT_EMPTY_FIELD",
            f"{field_path} is empty."
        )

    if not re.search(r"\d", value):
        raise ValidationError(
            "METRIC_NOT_QUANTIFIED",
            f"{field_path} must contain measurable data (numbers, %, counts, etc.)"
        )


# ---------------------------------------------------------
# MAIN VALIDATION FUNCTION
# ---------------------------------------------------------

def validate_structured_profile_output(data: Dict[str, Any]) -> None:

    logger.info("Validating structured resume output.")

    # =========================================================
    # ROOT VALIDATION
    # =========================================================

    _ensure_type(data, dict, "root")

    required_top_fields = [
        "candidate_profile",
        "career_progression",
        "education",
        "projects",
        "certifications",
        "career_narrative_summary",
    ]

    for field in required_top_fields:
        _ensure_key(data, field, "root")

    # =========================================================
    # CANDIDATE PROFILE
    # =========================================================

    profile = data["candidate_profile"]
    _ensure_type(profile, dict, "candidate_profile")

    for field in ["full_name", "professional_summary", "core_skills"]:
        _ensure_key(profile, field, "candidate_profile")

    _ensure_non_empty_string(
        profile["full_name"],
        "candidate_profile.full_name",
        min_length=1,
    )

    summary = profile["professional_summary"].strip()

    if len(summary) < 10:
        raise ValidationError(
            "OUTPUT_EMPTY_FIELD",
            "candidate_profile.professional_summary is too short."
        )

    if len(summary) > 2000:
        raise ValidationError(
            "OUTPUT_TOO_LARGE",
            "candidate_profile.professional_summary is too long."
        )

    _ensure_list(profile["core_skills"], "candidate_profile.core_skills")

    for idx, skill in enumerate(profile["core_skills"]):
        _ensure_non_empty_string(
            skill,
            f"candidate_profile.core_skills[{idx}]",
            min_length=1
        )

    # =========================================================
    # CAREER PROGRESSION
    # =========================================================

    progression = data["career_progression"]
    _ensure_list(progression, "career_progression")

    if len(progression) == 0:
        raise ValidationError(
            "STRUCTURE_NO_EXPERIENCE",
            "At least one career progression entry is required."
        )

    for idx, role in enumerate(progression):

        role_path = f"career_progression[{idx}]"
        _ensure_type(role, dict, role_path)

        for field in ["role_title", "organization", "duration", "impact_metrics"]:
            _ensure_key(role, field, role_path)

        _ensure_non_empty_string(role["role_title"], f"{role_path}.role_title", 1)
        _ensure_non_empty_string(role["organization"], f"{role_path}.organization", 1)
        _ensure_non_empty_string(role["duration"], f"{role_path}.duration", 2)

        metrics = role["impact_metrics"]
        _ensure_list(metrics, f"{role_path}.impact_metrics")

        for m_idx, metric in enumerate(metrics):

            metric_path = f"{role_path}.impact_metrics[{m_idx}]"
            _ensure_type(metric, dict, metric_path)

            _ensure_key(metric, "description", metric_path)
            _ensure_key(metric, "quantified_result", metric_path)

            _ensure_non_empty_string(
                metric["description"],
                f"{metric_path}.description",
                min_length=3,
            )

            qr = metric.get("quantified_result", "").strip()

            if qr == "":
                continue

            _ensure_quantified(qr, f"{metric_path}.quantified_result")

    # =========================================================
    # EDUCATION
    # =========================================================

    education = data["education"]
    _ensure_list(education, "education")

    for idx, edu in enumerate(education):
        path = f"education[{idx}]"
        _ensure_type(edu, dict, path)

        for field in ["degree", "institution"]:
            _ensure_non_empty_string(edu[field], f"{path}.{field}", 2)

        year = edu.get("graduation_year", "").strip()

        if year:
            _ensure_non_empty_string(year, f"{path}.year", 2)

    # =========================================================
    # PROJECTS (OPTIONAL)
    # =========================================================

    projects = data["projects"]
    _ensure_list(projects, "projects")

    for idx, proj in enumerate(projects):
        path = f"projects[{idx}]"

        _ensure_type(proj, dict, path)

        for field in ["project_name", "description", "technologies_used"]:
            _ensure_key(proj, field, path)

        _ensure_non_empty_string(proj["project_name"], f"{path}.project_name", 2)
        _ensure_non_empty_string(proj["description"], f"{path}.description", 3)

        _ensure_list(proj["technologies_used"], f"{path}.technologies_used")

        for t_idx, tech in enumerate(proj["technologies_used"]):
            _ensure_non_empty_string(
                tech,
                f"{path}.technologies_used[{t_idx}]",
                1
            )

    # =========================================================
    # CERTIFICATIONS (OPTIONAL, FLEXIBLE TYPE)
    # =========================================================

    certifications = data["certifications"]
    _ensure_list(certifications, "certifications")

    for idx, cert in enumerate(certifications):

        if isinstance(cert, str):
            _ensure_non_empty_string(cert, f"certifications[{idx}]", 2)

        elif isinstance(cert, dict):
            _ensure_key(cert, "name", f"certifications[{idx}]")
            _ensure_non_empty_string(
                cert["name"],
                f"certifications[{idx}].name",
                1
            )

        else:
            raise ValidationError(
                "OUTPUT_TYPE_ERROR",
                f"Invalid certification format at certifications[{idx}]"
            )

    # =========================================================
    # CAREER NARRATIVE
    # =========================================================

    narrative = data["career_narrative_summary"].strip()

    if len(narrative) < MIN_NARRATIVE_LENGTH:
        raise ValidationError(
            "OUTPUT_EMPTY_FIELD",
            "career_narrative_summary is too short."
        )

    if len(narrative) > 5000:
        raise ValidationError(
            "OUTPUT_TOO_LARGE",
            "career_narrative_summary is too long."
        )

    logger.info("Structured resume validation passed.")
