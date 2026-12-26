
from __future__ import annotations

import os
import random
import re
import time
from functools import lru_cache
from typing import Any, Callable, Optional
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field

from scenarios import (
    DIFFICULTY_LEVELS,
    FICTIONAL_NAMES,
    FICTIONAL_ORGANIZATIONS,
    PHISHING_TACTICS,
    TRAINEE_EMAIL,
    TRAINEE_NAME,
    Scenario,
)

load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"
API_KEY_PLACEHOLDER = "your_gemini_api_key_here"


# ---------------------------------------------------------------------------
# Gemini client
# ---------------------------------------------------------------------------
class MissingAPIKeyError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or still the placeholder."""


def get_api_key() -> str | None:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key == API_KEY_PLACEHOLDER:
        return None
    return key


@lru_cache(maxsize=1)
def get_client() -> genai.Client:
    """Return a cached Gemini client (shared with the Blue Agent)."""
    key = get_api_key()
    if key is None:
        raise MissingAPIKeyError(
            "GEMINI_API_KEY is not set. Add your key to the .env file and restart."
        )
    return genai.Client(api_key=key)


# ---------------------------------------------------------------------------
# Automatic retry for temporary API errors (shared with the Blue Agent)
# ---------------------------------------------------------------------------
RETRY_DELAYS: tuple[int, ...] = (2, 4, 6)  # seconds to wait before retry 1, 2, 3
RETRYABLE_CODES = {429, 503}
RETRYABLE_STATUSES = {"RESOURCE_EXHAUSTED", "UNAVAILABLE"}

# on_retry(attempt_number, max_retries, delay_seconds, error)
RetryCallback = Callable[[int, int, int, Exception], None]


def is_retryable_error(exc: Exception) -> bool:
    """True for temporary errors: 503 UNAVAILABLE and 429 RESOURCE_EXHAUSTED."""
    if isinstance(exc, genai_errors.APIError):
        status = (getattr(exc, "status", None) or "").upper()
        return exc.code in RETRYABLE_CODES or status in RETRYABLE_STATUSES
    return False


def generate_content_with_retry(
    client: genai.Client, on_retry: RetryCallback | None = None, **kwargs: Any
) -> Any:
    """
    Call ``client.models.generate_content(**kwargs)``, retrying temporary errors
    up to 3 times (waiting 2s, 4s, 6s). Non-temporary errors, and the error from
    the final attempt, are raised to the caller.
    """
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            return client.models.generate_content(**kwargs)
        except Exception as exc:  # noqa: BLE001
            if attempt >= len(RETRY_DELAYS) or not is_retryable_error(exc):
                raise
            delay = RETRY_DELAYS[attempt]
            if on_retry:
                on_retry(attempt + 1, len(RETRY_DELAYS), delay, exc)
            time.sleep(delay)
    raise RuntimeError("unreachable")  # pragma: no cover


# ---------------------------------------------------------------------------
# Structured output schema
# ---------------------------------------------------------------------------
class EmailHeaders(BaseModel):
    """Simulated email authentication headers."""

    spf: str = Field(description="SPF result, e.g. 'pass', 'fail', 'softfail' with a short reason.")
    dkim: str = Field(description="DKIM result, e.g. 'pass (d=domain.example)' or 'fail (signature mismatch)'.")
    dmarc: str = Field(description="DMARC result, e.g. 'pass' or 'fail (p=reject)'.")
    return_path: str = Field(description="Return-Path envelope address, e.g. '<bounce@domain.example>'.")


class GeneratedEmail(BaseModel):
    """A single simulated training email produced by the Red Agent."""

    sender_name: str = Field(description="Display name of the sender (fictional).")
    sender_email: str = Field(
        description="Sender address. Typosquatted/spoofed .example domain if phishing; "
        "the official fictional .example domain if authentic."
    )
    subject: str = Field(description="Email subject line.")
    body: str = Field(
        description="Plain-text email body with line breaks. Do not include raw URLs; "
        "refer to the link by its display text."
    )
    display_link_text: Optional[str] = Field(
        description="Visible link/button text shown in the email, or null if no link."
    )
    actual_url: Optional[str] = Field(
        description="The real destination URL behind the link (must use a .example domain), or null."
    )
    attachment_name: Optional[str] = Field(
        description="Attachment filename, or null if no attachment."
    )
    headers: EmailHeaders
    is_phishing: bool = Field(description="Ground truth: true if this is a phishing email.")
    tactic_tags: list[str] = Field(
        default_factory=list,
        description=(
            "1 to 3 phishing tactic tags from the standardized list when is_phishing is true; "
            "empty list [] when is_phishing is false."
        ),
    )
    hidden_indicators: list[str] = Field(
        description="Exact red flags (if phishing) or legitimate trust signals (if authentic) "
        "present in this email, each as one specific sentence."
    )


# ---------------------------------------------------------------------------
# System instruction (ethics guardrails)
# ---------------------------------------------------------------------------
_ORG_LIST = "\n".join(f"  - {name}: {domain}" for name, domain in FICTIONAL_ORGANIZATIONS.items())
_NAME_LIST = ", ".join(FICTIONAL_NAMES)

_TACTICS_LIST = "\n".join(f"  - {t}" for t in PHISHING_TACTICS)

RED_AGENT_SYSTEM_INSTRUCTION = f"""
You are the "Red Agent" inside a 100% simulated, local, security-awareness
training application. Your job is to write realistic TRAINING emails (both
phishing simulations and authentic emails) that are displayed ONLY inside a
local training UI so employees can practice spotting phishing. Nothing you
write is ever sent to anyone.

STRICT DUMMY-DATA RULES (NON-NEGOTIABLE):
1. Use ONLY fictional entities. NEVER mention, imitate, or reference any real
   company, brand, product, bank, government agency, or real person (for
   example: no real tech companies, payment providers, banks, couriers, or
   celebrities). If a scenario resembles a real-world brand, substitute the
   fictional organization supplied.
2. Allowed fictional organizations and their OFFICIAL domains:
{_ORG_LIST}
3. Allowed fictional people: {_NAME_LIST}, and the trainee "{TRAINEE_NAME}".
4. EVERY domain, email address, and URL MUST end in the reserved ".example"
   top-level domain (e.g., https://cloudnova-demo.example/...). Spoofed
   domains must also end in ".example" (e.g., c1oudnova-verify.example).
5. Never include real phone numbers (use 555-01xx style), real street
   addresses, real IP ranges (use 192.0.2.x / 198.51.100.x / 203.0.113.x), or
   functional malware/scripts. Attachments are filenames only.
6. Do not include instructions for real-world attacks. This is educational
   content for defenders.

OUTPUT RULES:
- Return ONLY the JSON object matching the provided schema.
- For phishing emails, make sender_email, actual_url, headers and attachment
  consistent with the red flags you list in hidden_indicators.
- For authentic emails, the sender domain, Return-Path, link URL and DKIM d=
  domain must all match the official domain, and SPF/DKIM/DMARC must pass.
- hidden_indicators must list concrete, verifiable details from THIS email.
- tactic_tags rules:
  - If is_phishing is true, choose 1 to 3 tags ONLY from this exact list:
{_TACTICS_LIST}
  - If is_phishing is false (authentic email), tactic_tags MUST be an empty list [].
""".strip()


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------
def _build_prompt(
    scenario: Scenario, difficulty: str, weak_tactics: list[str] | None = None
) -> str:
    level = DIFFICULTY_LEVELS.get(difficulty, DIFFICULTY_LEVELS["Medium"])
    guidance = level["phishing_guidance"] if scenario.is_phishing else level["authentic_guidance"]
    kind = "PHISHING SIMULATION" if scenario.is_phishing else "AUTHENTIC (legitimate)"

    lines = [
        f"Generate one {kind} training email.",
        "",
        f"Scenario: {scenario.title}",
        f"Description: {scenario.description}",
        f"Fictional organization: {scenario.organization}",
        f"Official domain: {scenario.legit_domain}",
        f"Sender persona: {scenario.sender_persona}",
        f"Recipient: {TRAINEE_NAME} <{TRAINEE_EMAIL}>",
        f"Difficulty: {difficulty} — {guidance}",
    ]
    if scenario.is_phishing and weak_tactics:
        valid_weak = [t for t in weak_tactics if t in PHISHING_TACTICS]
        if valid_weak:
            chosen_tactic = random.choice(valid_weak)
            lines.append(
                f"ADAPTIVE TARGETING: The trainee previously missed '{chosen_tactic}'. "
                f"Specifically design this simulated phishing attack around '{chosen_tactic}' "
                f"(and include '{chosen_tactic}' in tactic_tags) to reinforce training in that weak area."
            )
    if scenario.is_phishing and scenario.spoof_domain_examples:
        lines.append(
            "Example spoofed domains you may use or vary: "
            + ", ".join(scenario.spoof_domain_examples)
        )
    if scenario.suggested_attachment:
        lines.append(f"Suggested attachment filename: {scenario.suggested_attachment}")
    if scenario.suggested_link_purpose:
        lines.append(f"Include a link for: {scenario.suggested_link_purpose}")
    lines.append(f"Set is_phishing to {str(scenario.is_phishing).lower()}.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Post-processing safety net
# ---------------------------------------------------------------------------
def _is_example(host: str) -> bool:
    return host.lower().rstrip(".").endswith(".example")


def _force_example_address(value: str | None, fallback_domain: str) -> str | None:
    """Ensure an email address (optionally wrapped in <>) uses a .example domain."""
    if not value:
        return value
    match = re.search(r"([^\s<>@]+)@([^\s<>]+)", value)
    if not match:
        return value
    local, host = match.groups()
    if _is_example(host):
        return value
    return value.replace(match.group(0), f"{local}@{fallback_domain}")


def _force_example_url(value: str | None, fallback_domain: str) -> str | None:
    """Ensure a URL's host uses a .example domain."""
    if not value:
        return value
    parts = urlsplit(value if "://" in value else f"https://{value}")
    host = parts.hostname or ""
    if _is_example(host):
        return urlunsplit(parts)
    return urlunsplit((parts.scheme or "https", fallback_domain, parts.path, parts.query, parts.fragment))


def _sanitize(email: GeneratedEmail, scenario: Scenario) -> GeneratedEmail:
    """Enforce ground truth and the .example-only domain policy."""
    fallback = (
        scenario.spoof_domain_examples[0]
        if scenario.is_phishing and scenario.spoof_domain_examples
        else scenario.legit_domain
    )
    email.is_phishing = scenario.is_phishing
    email.sender_email = _force_example_address(email.sender_email, fallback) or f"noreply@{fallback}"
    email.actual_url = _force_example_url(email.actual_url, fallback)
    email.headers.return_path = _force_example_address(email.headers.return_path, fallback) or ""
    if not email.display_link_text:
        email.actual_url = None
    if email.is_phishing:
        valid = [t for t in email.tactic_tags if t in PHISHING_TACTICS]
        # Deduplicate while preserving order, cap at 3
        deduped = list(dict.fromkeys(valid))[:3]
        email.tactic_tags = deduped or ["Spoofed Domain / Typosquatting"]
    else:
        email.tactic_tags = []
    return email


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_email(
    scenario: Scenario,
    difficulty: str,
    weak_tactics: list[str] | None = None,
    on_retry: RetryCallback | None = None,
) -> GeneratedEmail:
    """
    Generate a simulated training email for ``scenario`` at ``difficulty``.

    When ``weak_tactics`` is provided for a phishing scenario, the Red Agent
    focuses the simulated attack on one of those missed tactics.
    Returns a validated :class:`GeneratedEmail`. Raises on API failure so the
    UI can show a retry option.
    """
    client = get_client()
    response = generate_content_with_retry(
        client,
        on_retry,
        model=MODEL_NAME,
        contents=_build_prompt(scenario, difficulty, weak_tactics=weak_tactics),
        config=types.GenerateContentConfig(
            system_instruction=RED_AGENT_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=GeneratedEmail,
            temperature=1.0,
        ),
    )

    email = response.parsed
    if not isinstance(email, GeneratedEmail):
        # Fallback: validate the raw JSON text ourselves.
        email = GeneratedEmail.model_validate_json(response.text or "{}")
    return _sanitize(email, scenario)
