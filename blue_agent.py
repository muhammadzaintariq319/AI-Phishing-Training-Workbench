

from __future__ import annotations

import json
from typing import Any, Literal

from google.genai import types
from pydantic import BaseModel, Field

from red_agent import (
    MODEL_NAME,
    GeneratedEmail,
    RetryCallback,
    generate_content_with_retry,
    get_client,
)

BLUE_AGENT_SYSTEM_INSTRUCTION = """
You are the "Blue Agent", a friendly, expert security-awareness coach inside a
100% simulated, local phishing-training application. All emails are fictional
training content using made-up organizations, people and ".example" domains.
Never reference real companies or real people.

Your goals:
- Teach the trainee HOW to recognize phishing and authentic emails.
- Be encouraging, concise, specific, and practical.
- Always cite concrete evidence from the email (sender domain, URL, headers,
  attachment, wording) rather than generic advice.
Return ONLY JSON matching the provided schema.
""".strip()


# ---------------------------------------------------------------------------
# Structured output schemas
# ---------------------------------------------------------------------------
class Hint(BaseModel):
    hint: str = Field(
        description="One or two sentences nudging the trainee toward what to inspect, "
        "WITHOUT revealing whether the email is phishing or authentic."
    )


IndicatorCategory = Literal[
    "Urgency / Pressure",
    "Sender / Typosquatting",
    "Mismatched URL",
    "Email Authentication (SPF/DKIM/DMARC)",
    "Risky Attachment",
    "Unusual Request",
    "Language / Tone",
    "Legitimate Trait",
]


class Indicator(BaseModel):
    category: IndicatorCategory
    evidence: str = Field(description="The exact detail from the email that proves the point.")
    explanation: str = Field(description="One sentence on why this matters.")


class Feedback(BaseModel):
    headline: str = Field(description="Short, personalized headline (max ~12 words).")
    explanation: str = Field(description="2-4 sentence personalized explanation of the verdict.")
    indicators: list[Indicator] = Field(description="2-5 concrete indicators from the email.")
    prevention_tip: str = Field(description="ONE actionable tip the trainee can apply in the future.")


class SessionSummary(BaseModel):
    overall_assessment: str = Field(description="2-3 sentence executive summary of performance.")
    strengths: list[str] = Field(description="1-4 specific strengths observed.")
    weak_areas: list[str] = Field(description="1-4 specific weak areas or blind spots (may be empty if perfect).")
    prevention_tips: list[str] = Field(
        description="3 to 5 actionable prevention tips tailored to the user's specific mistakes."
    )
    recommended_focus: str = Field(description="One concrete recommendation for the next session.")


class EvaluationResult(BaseModel):
    """What the UI receives after a guess."""

    is_correct: bool
    user_choice: str
    correct_answer: str
    feedback: Feedback
    ai_generated: bool = True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _as_email(email_data: GeneratedEmail | dict[str, Any]) -> GeneratedEmail:
    if isinstance(email_data, GeneratedEmail):
        return email_data
    return GeneratedEmail.model_validate(email_data)


def _email_for_prompt(email: GeneratedEmail, include_truth: bool) -> str:
    data = email.model_dump()
    if not include_truth:
        data.pop("is_phishing", None)
        data.pop("hidden_indicators", None)
    return json.dumps(data, indent=2)


def _generate(
    prompt: str,
    schema: type[BaseModel],
    temperature: float = 0.4,
    on_retry: RetryCallback | None = None,
) -> BaseModel:
    response = generate_content_with_retry(
        get_client(),
        on_retry,
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=BLUE_AGENT_SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=temperature,
        ),
    )
    parsed = response.parsed
    if isinstance(parsed, schema):
        return parsed
    return schema.model_validate_json(response.text or "{}")


def _label(is_phishing: bool) -> str:
    return "Phishing" if is_phishing else "Authentic"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def get_hint(
    email_data: GeneratedEmail | dict[str, Any], on_retry: RetryCallback | None = None
) -> str:
    """Return a short, subtle clue that does not reveal the answer."""
    email = _as_email(email_data)
    prompt = (
        "The trainee is examining the email below and asked for a hint.\n"
        "Give ONE subtle clue about WHERE to look (e.g., sender domain, link "
        "destination, headers, attachment type, tone). Do NOT state or imply "
        "the verdict, do NOT use the words 'phishing', 'legitimate', 'safe', "
        "'fake' or 'authentic'. Phrase it as a question or nudge.\n\n"
        f"Email (JSON):\n{_email_for_prompt(email, include_truth=False)}"
    )
    try:
        return _generate(prompt, Hint, temperature=0.7, on_retry=on_retry).hint  # type: ignore[attr-defined]
    except Exception:
        return (
            "Compare the sender's domain with the link's real destination and the "
            "Return-Path in the technical details — do they all tell the same story?"
        )


def evaluate_response(
    email_data: GeneratedEmail | dict[str, Any],
    user_choice: str,
    on_retry: RetryCallback | None = None,
) -> EvaluationResult:
    """
    Evaluate the trainee's guess ("Authentic" or "Phishing") and return
    personalized, evidence-based feedback.
    """
    email = _as_email(email_data)
    user_choice = "Phishing" if user_choice.strip().lower() == "phishing" else "Authentic"
    correct_answer = _label(email.is_phishing)
    is_correct = user_choice == correct_answer

    prompt = (
        "Evaluate the trainee's verdict on this simulated training email.\n\n"
        f"Ground truth: {correct_answer}\n"
        f"Trainee's guess: {user_choice}\n"
        f"Result: {'CORRECT' if is_correct else 'INCORRECT'}\n\n"
        "Write feedback that:\n"
        "1. States clearly whether they were correct or incorrect (in the headline).\n"
        "2. Lists the exact indicators from THIS email that prove the ground "
        "truth (urgency, typosquatting, mismatched URL, SPF/DKIM/DMARC results, "
        "risky attachment, or legitimate traits). Quote the actual values.\n"
        "3. If they were incorrect, gently explain what likely misled them.\n"
        "4. Ends with ONE actionable prevention tip.\n\n"
        f"Email with ground truth (JSON):\n{_email_for_prompt(email, include_truth=True)}"
    )

    try:
        feedback = _generate(prompt, Feedback, on_retry=on_retry)
        ai_generated = True
    except Exception:
        feedback = _fallback_feedback(email, is_correct, correct_answer)
        ai_generated = False

    return EvaluationResult(
        is_correct=is_correct,
        user_choice=user_choice,
        correct_answer=correct_answer,
        feedback=feedback,  # type: ignore[arg-type]
        ai_generated=ai_generated,
    )


def generate_session_summary(
    history: list[dict[str, Any]], difficulty: str, on_retry: RetryCallback | None = None
) -> SessionSummary:
    """
    Produce an AI summary of strengths and weak areas for a completed session.

    ``history`` items contain: scenario, subject, correct_answer, user_choice,
    is_correct, used_hint, indicators.
    """
    total = len(history)
    correct = sum(1 for h in history if h["is_correct"])
    false_positives = sum(
        1 for h in history if h["user_choice"] == "Phishing" and h["correct_answer"] == "Authentic"
    )
    false_negatives = sum(
        1 for h in history if h["user_choice"] == "Authentic" and h["correct_answer"] == "Phishing"
    )

    prompt = (
        f"The trainee finished a {difficulty} phishing-awareness session.\n"
        f"Score: {correct}/{total}. False positives (authentic flagged as phishing): "
        f"{false_positives}. False negatives (phishing marked authentic): {false_negatives}.\n\n"
        "Round-by-round results (JSON):\n"
        f"{json.dumps(history, indent=2)}\n\n"
        "Identify concrete strengths and weak areas based on WHICH tactic_tags and "
        "indicator types they caught or missed (e.g., typosquatted domains, header "
        "failures, mismatched links, risky attachments, over-suspicion of "
        "legitimate emails). Also provide 3 to 5 actionable prevention_tips tailored "
        "to the user's specific mistakes. Be encouraging and specific."
    )
    try:
        return _generate(prompt, SessionSummary, on_retry=on_retry)  # type: ignore[return-value]
    except Exception:
        return _fallback_summary(correct, total, false_positives, false_negatives)


# ---------------------------------------------------------------------------
# Local fallbacks (used only if the API call fails)
# ---------------------------------------------------------------------------
def _fallback_feedback(email: GeneratedEmail, is_correct: bool, correct_answer: str) -> Feedback:
    category: IndicatorCategory = "Sender / Typosquatting" if email.is_phishing else "Legitimate Trait"
    indicators = [
        Indicator(category=category, evidence=item, explanation="Identified by the scenario designer.")
        for item in email.hidden_indicators[:5]
    ] or [
        Indicator(
            category="Email Authentication (SPF/DKIM/DMARC)",
            evidence=f"SPF: {email.headers.spf}; DKIM: {email.headers.dkim}; DMARC: {email.headers.dmarc}",
            explanation="Authentication results reveal whether the sender is who they claim to be.",
        )
    ]
    return Feedback(
        headline=("Correct! " if is_correct else "Not quite. ") + f"This email was {correct_answer}.",
        explanation="(Offline feedback — the Blue Agent could not be reached.) "
        "Review the indicators below that determine this email's classification.",
        indicators=indicators,
        prevention_tip="Always hover over links and check the sender's full domain before acting.",
    )


def _fallback_summary(correct: int, total: int, fp: int, fn: int) -> SessionSummary:
    strengths = ["You completed the full session."]
    weak = []
    if fn:
        weak.append(f"Missed {fn} phishing email(s) — inspect domains and headers more closely.")
    if fp:
        weak.append(f"Flagged {fp} authentic email(s) as phishing — verify before assuming the worst.")
    if not weak:
        strengths.append("No false positives or missed phishing emails.")
    return SessionSummary(
        overall_assessment=f"(Offline summary) You scored {correct}/{total}.",
        strengths=strengths,
        weak_areas=weak,
        prevention_tips=[
            "Inspect the full sender domain for character swaps or extra hyphens before trusting an email.",
            "Hover over links and verify the destination domain matches the official organization.",
            "Check SPF, DKIM, and DMARC headers when an email requests sensitive actions.",
        ],
        recommended_focus="Practice checking the Return-Path and DKIM domain against the From address.",
    )
