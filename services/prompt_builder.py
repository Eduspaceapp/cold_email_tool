"""
prompt_builder.py
-----------------
Production-grade prompt builder
for Cold Email AI Tool.

Responsibilities:
- Load prompt templates
- Inject sender profile
- Inject recipient context
- Inject tone rules
- Build final Claude prompt

IMPORTANT:
- No AI calls
- No DB logic
- No validation logic
"""

from pathlib import Path

from typing import Dict

import json


# =========================================================
# PROMPT PATHS
# =========================================================

BASE_DIR = (
    Path(__file__)
    .resolve()
    .parent.parent
)

PROMPTS_DIR = (
    BASE_DIR / "prompts"
)

COLD_EMAIL_PROMPT_PATH = (
    PROMPTS_DIR / "cold_email_prompt.txt"
)

SUBJECT_PROMPT_PATH = (
    PROMPTS_DIR / "subject_prompt.txt"
)

TONE_RULE_PATH = (
    PROMPTS_DIR / "tone_rule.txt"
)


# =========================================================
# FILE LOADER
# =========================================================

def load_prompt_file(
    path: Path,
) -> str:
    """
    Loads prompt file safely.
    """

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as file:

        return file.read().strip()


# =========================================================
# PROMPT BUILD
# =========================================================

def build_generation_prompt(
    *,
    target_name: str,
    company_name: str,
    role_title: str,
    recipient_context: str,
    email_purpose: str,
    structured_resume_json: Dict,
    tone: str,
) -> str:
    """
    Builds final Claude prompt.
    """

    cold_email_prompt = load_prompt_file(
        COLD_EMAIL_PROMPT_PATH
    )

    subject_prompt = load_prompt_file(
        SUBJECT_PROMPT_PATH
    )

    tone_rules = load_prompt_file(
        TONE_RULE_PATH
    )

    final_prompt = f"""
{cold_email_prompt}

============================================================
SUBJECT LINE RULES
============================================================

{subject_prompt}

============================================================
TONE RULES
============================================================

{tone_rules}

============================================================
GENERATION INPUTS
============================================================

TARGET NAME:
{target_name}

COMPANY NAME:
{company_name}

ROLE TITLE:
{role_title}

RECIPIENT CONTEXT:
{recipient_context}

EMAIL PURPOSE:
{email_purpose}

REQUESTED TONE:
{tone}

SENDER PROFILE:
{json.dumps(structured_resume_json, indent=2, ensure_ascii=False,)}

============================================================
FINAL INSTRUCTION
============================================================
The structured profile below was extracted from the sender's uploaded resume/profile document.

Use it as factual grounding only.

Do not invent:
- companies
- achievements
- metrics
- credentials
- years of experience
- publications
- prior relationships

Generate one personalized cold email.

The output MUST:
- feel naturally human-written
- use grounded and belivable language
- avoid exaggerated enthusiasm
- remain concise and believable
- stay grounded in provided context
- follow every JSON rule exactly
"""

    return final_prompt.strip()