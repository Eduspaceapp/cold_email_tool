"""
email_profile_builder.py
------------------------
Production-grade email profile reduction layer
for Cold Email AI Tool.

Responsibilities:
- Reduce structured resume payload size
- Extract only cold-email-relevant information
- Minimize token usage before Claude generation
- Improve generation consistency
- Reduce hallucination surface area
- Normalize candidate experience highlights
- Build compact deterministic email-generation context

IMPORTANT:
- No AI logic
- No HTTP logic
- No DB logic
- No validation logic
- No formatting logic

This builder converts large structured resume data
into a compact profile optimized specifically
for cold email generation.
"""

from typing import Dict, Any

MAX_RECENT_ROLES = 3
MAX_IMPACT_HIGHLIGHTS = 3
MAX_PROJECTS = 2


def build_email_generation_profile(
    structured_profile: Dict[str, Any],
) -> Dict[str, Any]:

    candidate = structured_profile["candidate_profile"]

    recent_roles = []

    for role in structured_profile["career_progression"][:MAX_RECENT_ROLES]:

        highlights = []

        for metric in role.get("impact_metrics", [])[:MAX_IMPACT_HIGHLIGHTS]:

            description = metric.get("description", "").strip()
            quantified = metric.get("quantified_result", "").strip()

            if quantified:
                highlights.append(
                    f"{description} ({quantified})"
                )
            else:
                highlights.append(description)

        recent_roles.append({
            "role_title": role["role_title"],
            "organization": role["organization"],
            "impact_highlights": highlights,
        })

    projects = []

    for project in structured_profile.get("projects", [])[:MAX_PROJECTS]:

        projects.append({
            "project_name": project["project_name"],
            "description": project["description"],
        })

    return {
        "full_name": candidate["full_name"],
        "professional_summary": candidate["professional_summary"],
        "core_skills": candidate["core_skills"][:15],
        "recent_roles": recent_roles,
        "top_projects": projects,
    }