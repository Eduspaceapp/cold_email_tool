# config.py
"""
Configuration file for loading environment variables & initializing AI clients.
Supports:
- Azure OpenAI (for parsing, extraction, etc.)
- Anthropic Claude (for final resume refinement)
"""

import os
from dotenv import load_dotenv
from openai import AzureOpenAI
import anthropic

# --- Load environment variables from .env file ---
load_dotenv()

# --- Retrieve Azure OpenAI configs from environment ---
api_key = os.getenv("subscription_key")
api_base = os.getenv("endpoint")
api_version = os.getenv("api_version")
deployment_name = os.getenv("deployment")

# --- Retrieve Anthropic Claude API key ---
claude_api_key = os.getenv("ANTHROPIC_API_KEY")

# --- Optional: sanity check & warning if env vars are missing ---
missing = []
if not api_key: missing.append("subscription_key")
if not api_base: missing.append("endpoint")
if not api_version: missing.append("api_version")
if not deployment_name: missing.append("deployment")
if not claude_api_key: missing.append("ANTHROPIC_API_KEY")

if missing:
    print(f"⚠️ Warning: Missing environment variables: {', '.join(missing)}")

# --- Initialize AI clients ---
client = AzureOpenAI(
    api_key=api_key,
    api_version=api_version,
    azure_endpoint=api_base
)

claude_client = anthropic.Anthropic(api_key=claude_api_key)

# Note:
# - `client` is used in parse_resume.py
# - `claude_client` is used in refine_resume.py