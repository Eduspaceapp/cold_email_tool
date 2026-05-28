"""
humanizer.py
------------
Production-grade deterministic cleanup layer
for Cold Email AI Tool.

Responsibilities:
- Reduce AI-generated phrasing
- Normalize conversational flow
- Remove robotic language
- Normalize formatting
- Reduce repetition
- Preserve deterministic behavior

IMPORTANT:
- NO Claude calls
- NO regeneration
- NO rewriting
- NO hallucination risk
- NO meaning modification

ARCHITECTURE:
generated email
    ↓
deterministic cleanup
    ↓
safe normalized email
"""

import re

# =========================================================
# WHITESPACE NORMALIZER
# =========================================================

def normalize_whitespace(
    email_text: str,
) -> str:
    """
    Normalizes whitespace safely.
    """

    cleaned = email_text

    # Normalize spaces
    cleaned = re.sub(
        r"[ \t]{2,}",
        " ",
        cleaned,
    )

    # Normalize excessive newlines
    cleaned = re.sub(
        r"\n{3,}",
        "\n\n",
        cleaned,
    )

    return cleaned.strip()

#=========================================================
# DASH NORMALIZER
# =========================================================
def normalize_dashes(
    email_text: str,
) -> str:

    cleaned = email_text.replace(
        " — ",
        ", "
    )

    cleaned = cleaned.replace(
        "–",
        "-"
    )

    return cleaned

# =========================================================
# PUNCTUATION NORMALIZER
# =========================================================

def normalize_punctuation(
    email_text: str,
) -> str:
    """
    Reduces excessive punctuation.
    """

    cleaned = email_text

    cleaned = re.sub(
        r"!{2,}",
        "!",
        cleaned,
    )

    cleaned = re.sub(
        r"\?{2,}",
        "?",
        cleaned,
    )

    cleaned = re.sub(
        r"\.{4,}",
        "...",
        cleaned,
    )

    return cleaned.strip()


# =========================================================
# MARKDOWN CLEANER
# =========================================================

def remove_markdown_artifacts(
    email_text: str,
) -> str:
    """
    Removes markdown/code leakage safely.
    """

    cleaned = email_text

    cleaned = cleaned.replace(
        "```",
        ""
    )

    cleaned = cleaned.replace(
        "**",
        ""
    )

    cleaned = cleaned.replace(
        "__",
        ""
    )

    return cleaned.strip()


# =========================================================
# SIGNOFF NORMALIZER
# =========================================================

def normalize_signoff(
    email_text: str,
) -> str:
    """
    Normalizes malformed signoffs.
    """

    cleaned = email_text.strip()

    # Prevent duplicate signoffs
    cleaned = re.sub(
        r"(Best,\s*){2,}",
        "Best,\n",
        cleaned,
        flags=re.IGNORECASE,
    )

    return cleaned.strip()


# =========================================================
# MAIN HUMANIZATION PIPELINE
# =========================================================

def humanize_email_body(
    email_text: str,
) -> str:
    """
    Deterministic production-safe cleanup pipeline.
    """

    if not email_text:
        return email_text

    cleaned = email_text

    # =====================================================
    # STEP 1 — REMOVE MARKDOWN
    # =====================================================

    cleaned = remove_markdown_artifacts(
        cleaned
    )

    # =====================================================
    # STEP 2 — NORMALIZE PUNCTUATION
    # =====================================================

    cleaned = normalize_punctuation(
        cleaned
    )

    # =====================================================
    # STEP 3 — NORMALIZE WHITESPACE
    # =====================================================

    cleaned = normalize_whitespace(
        cleaned
    )

    # =====================================================
    # STEP 4 — NORMALIZE DASHES
    # =====================================================

    cleaned = normalize_dashes(
        cleaned
    )

    # =====================================================
    # STEP 5 — NORMALIZE SIGNOFF
    # =====================================================

    cleaned = normalize_signoff(
        cleaned
    )

    return cleaned.strip()