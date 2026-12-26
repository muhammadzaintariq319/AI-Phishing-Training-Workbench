from __future__ import annotations

import random
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Categories & standardized phishing tactics
# ---------------------------------------------------------------------------
PHISHING = "PHISHING"
AUTHENTIC = "AUTHENTIC"

PHISHING_TACTICS: list[str] = [
    "False Urgency",
    "Spoofed Domain / Typosquatting",
    "Mismatched URL",
    "Risky Attachment",
    "Failed Email Headers (SPF/DKIM/DMARC)",
    "Authority Impersonation",
]

# ---------------------------------------------------------------------------
# Fictional entities (the ONLY entities the agents are allowed to use)
# ---------------------------------------------------------------------------
FICTIONAL_ORGANIZATIONS: dict[str, str] = {
    "CloudNova 365": "cloudnova-demo.example",
    "NexaCorp HR": "nexacorp-internal.example",
    "NexaCorp": "nexacorp-internal.example",
    "FinTrust Demo Bank": "fintrust-demo.example",
    "Veloce IT Helpdesk": "veloce-it.example",
    "Orbitline Logistics": "orbitline-logistics.example",
    "Brightpath Payroll": "brightpath-payroll.example",
    "Quillstone Docs": "quillstone-docs.example",
}

FICTIONAL_NAMES: list[str] = [
    "Alex Mercer",
    "Jordan Lee",
    "Samira Vance",
    "Priya Castellan",
    "Marcus Hale",
    "Elena Duarte",
    "Theo Ramsay",
    "Nadia Kowal",
    "Riley Okafor",
    "Grant Whitlock",
]

# The trainee's fictional identity, used as the email recipient.
TRAINEE_NAME = "Jamie Rivera"
TRAINEE_EMAIL = "jamie.rivera@nexacorp-internal.example"


# ---------------------------------------------------------------------------
# Scenario model
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Scenario:
    """A single training scenario that the Red Agent turns into an email."""

    id: str
    title: str
    category: str  # PHISHING or AUTHENTIC
    organization: str
    legit_domain: str
    sender_persona: str
    description: str
    spoof_domain_examples: list[str] = field(default_factory=list)
    suggested_attachment: str | None = None
    suggested_link_purpose: str | None = None

    @property
    def is_phishing(self) -> bool:
        return self.category == PHISHING


# ---------------------------------------------------------------------------
# Phishing scenarios
# ---------------------------------------------------------------------------
PHISHING_SCENARIOS: list[Scenario] = [
    Scenario(
        id="phish_cloudnova_lock",
        title="CloudNova 365 Account Lock",
        category=PHISHING,
        organization="CloudNova 365",
        legit_domain="cloudnova-demo.example",
        sender_persona="CloudNova 365 Account Security Team",
        description=(
            "Claims the recipient's CloudNova 365 mailbox has been locked due to "
            "'unusual sign-in activity' and must be verified within 24 hours or "
            "all data will be deleted."
        ),
        spoof_domain_examples=["c1oudnova-verify.example", "cloudnova-security-alerts.example"],
        suggested_link_purpose="'Verify my account' login page",
    ),
    Scenario(
        id="phish_urgent_invoice",
        title="Urgent Invoice Payment",
        category=PHISHING,
        organization="Orbitline Logistics",
        legit_domain="orbitline-logistics.example",
        sender_persona="Accounts Receivable clerk at a vendor",
        description=(
            "A vendor demands immediate payment of an overdue invoice, threatens "
            "late fees and service suspension, and asks to open the attached invoice."
        ),
        spoof_domain_examples=["orbitline-logistic.example", "orbitIine-billing.example"],
        suggested_attachment="Invoice_2026_0457.pdf.exe",
    ),
    Scenario(
        id="phish_it_password_reset",
        title="IT Helpdesk Password Reset",
        category=PHISHING,
        organization="Veloce IT Helpdesk",
        legit_domain="veloce-it.example",
        sender_persona="IT Helpdesk technician",
        description=(
            "States the recipient's password expires today and they must 'keep "
            "the same password' by entering current credentials on a portal."
        ),
        spoof_domain_examples=["veloce-it-support.example", "ve1oce-it.example"],
        suggested_link_purpose="'Keep current password' portal",
    ),
    Scenario(
        id="phish_ceo_gift_cards",
        title="CEO Gift Card Request",
        category=PHISHING,
        organization="NexaCorp",
        legit_domain="nexacorp-internal.example",
        sender_persona="NexaCorp CEO (impersonated, e.g., 'Grant Whitlock')",
        description=(
            "The 'CEO' writes from a personal-looking address, says they are in a "
            "meeting, and urgently asks the recipient to buy gift cards for a "
            "client and reply with the codes — confidentially."
        ),
        spoof_domain_examples=["nexacorp-exec.example", "mail-nexacorp.example"],
    ),
    Scenario(
        id="phish_bank_security_alert",
        title="FinTrust Bank Security Alert",
        category=PHISHING,
        organization="FinTrust Demo Bank",
        legit_domain="fintrust-demo.example",
        sender_persona="FinTrust Demo Bank Fraud Prevention",
        description=(
            "Warns of a suspicious transaction and asks the recipient to 'confirm "
            "their identity' including card number and PIN via a link."
        ),
        spoof_domain_examples=["fintrust-dem0.example", "fintrust-secure-login.example"],
        suggested_link_purpose="'Review transaction' page",
    ),
    Scenario(
        id="phish_payroll_update",
        title="Payroll Direct Deposit Change",
        category=PHISHING,
        organization="Brightpath Payroll",
        legit_domain="brightpath-payroll.example",
        sender_persona="Payroll administrator",
        description=(
            "Says a payroll system migration requires the employee to re-enter "
            "their bank details before Friday or their salary will be delayed."
        ),
        spoof_domain_examples=["brightpath-payrol.example", "brightpath-hr-update.example"],
        suggested_link_purpose="'Update direct deposit' form",
    ),
    Scenario(
        id="phish_shared_document",
        title="Shared Document Notification",
        category=PHISHING,
        organization="Quillstone Docs",
        legit_domain="quillstone-docs.example",
        sender_persona="Automated document-sharing notification",
        description=(
            "A fake 'document shared with you' notice for a file named something "
            "enticing like 'Q4 Salary Adjustments', requiring sign-in to view."
        ),
        spoof_domain_examples=["quillstone-docs-share.example", "qui11stone.example"],
        suggested_attachment="Q4_Salary_Adjustments.html",
        suggested_link_purpose="'Open document' button",
    ),
]

# ---------------------------------------------------------------------------
# Authentic scenarios
# ---------------------------------------------------------------------------
AUTHENTIC_SCENARIOS: list[Scenario] = [
    Scenario(
        id="auth_hr_holiday_newsletter",
        title="Internal HR Holiday Newsletter",
        category=AUTHENTIC,
        organization="NexaCorp HR",
        legit_domain="nexacorp-internal.example",
        sender_persona="NexaCorp HR Communications",
        description=(
            "A friendly internal newsletter announcing the holiday office "
            "schedule, a team potluck, and a reminder about the wellness program."
        ),
        suggested_attachment="Holiday_Schedule_2026.pdf",
    ),
    Scenario(
        id="auth_team_meeting_update",
        title="Team Meeting Update",
        category=AUTHENTIC,
        organization="NexaCorp",
        legit_domain="nexacorp-internal.example",
        sender_persona="A project manager colleague (e.g., 'Samira Vance')",
        description=(
            "A colleague moves the weekly project sync to a new time and room "
            "and shares the agenda. No requests for credentials or money."
        ),
    ),
    Scenario(
        id="auth_it_maintenance",
        title="Scheduled IT Maintenance Notice",
        category=AUTHENTIC,
        organization="Veloce IT Helpdesk",
        legit_domain="veloce-it.example",
        sender_persona="Veloce IT Helpdesk Operations",
        description=(
            "Announces planned maintenance on the VPN this weekend, explains "
            "expected downtime, and tells users no action is required. Points to "
            "the known internal status page."
        ),
        suggested_link_purpose="internal IT status page",
    ),
    Scenario(
        id="auth_bank_statement",
        title="FinTrust Monthly Statement Ready",
        category=AUTHENTIC,
        organization="FinTrust Demo Bank",
        legit_domain="fintrust-demo.example",
        sender_persona="FinTrust Demo Bank e-Statements",
        description=(
            "Notifies that a monthly statement is available and advises the "
            "customer to sign in through the official app or by typing the "
            "bank's address directly. Never asks for credentials in email."
        ),
    ),
    Scenario(
        id="auth_cloudnova_feature",
        title="CloudNova 365 Feature Announcement",
        category=AUTHENTIC,
        organization="CloudNova 365",
        legit_domain="cloudnova-demo.example",
        sender_persona="CloudNova 365 Product Updates",
        description=(
            "A product newsletter describing new calendar features, with an "
            "unsubscribe link and the real company domain throughout."
        ),
        suggested_link_purpose="'Read the release notes' link",
    ),
    Scenario(
        id="auth_vendor_invoice",
        title="Expected Vendor Invoice",
        category=AUTHENTIC,
        organization="Orbitline Logistics",
        legit_domain="orbitline-logistics.example",
        sender_persona="Known account manager at a vendor (e.g., 'Jordan Lee')",
        description=(
            "A routine monthly invoice referencing a valid PO number, standard "
            "30-day payment terms, and no change to bank details."
        ),
        suggested_attachment="Orbitline_Invoice_PO-88213.pdf",
    ),
    Scenario(
        id="auth_training_reminder",
        title="Security Awareness Training Reminder",
        category=AUTHENTIC,
        organization="NexaCorp",
        legit_domain="nexacorp-internal.example",
        sender_persona="NexaCorp Information Security Team",
        description=(
            "Reminds employees that annual security training is due by month "
            "end and directs them to the intranet learning portal."
        ),
        suggested_link_purpose="intranet learning portal",
    ),
]

ALL_SCENARIOS: list[Scenario] = PHISHING_SCENARIOS + AUTHENTIC_SCENARIOS
SCENARIOS_BY_ID: dict[str, Scenario] = {s.id: s for s in ALL_SCENARIOS}


# ---------------------------------------------------------------------------
# Difficulty levels
# ---------------------------------------------------------------------------
DIFFICULTY_LEVELS: dict[str, dict[str, str]] = {
    "Easy": {
        "label": "Easy",
        "summary": "Obvious red flags — great for beginners.",
        "phishing_guidance": (
            "Make the phishing indicators OBVIOUS. Use a clearly fake or "
            "misspelled sender domain, a generic greeting ('Dear Customer'), "
            "spelling/grammar mistakes, extreme urgency or threats, a link whose "
            "display text clearly differs from the actual URL, and headers where "
            "SPF, DKIM and DMARC all FAIL. Include at least 4 clear red flags."
        ),
        "authentic_guidance": (
            "Make the authentic email clearly legitimate: correct official "
            "domain, personalized greeting, professional tone, no pressure, "
            "matching links, and SPF/DKIM/DMARC all PASS."
        ),
    },
    "Medium": {
        "label": "Medium",
        "summary": "Believable emails with a few noticeable clues.",
        "phishing_guidance": (
            "Make the phishing email fairly convincing with professional tone "
            "and mostly correct grammar. Use a lookalike/typosquatted domain "
            "(e.g., a hyphenated variant or one swapped character), moderate "
            "urgency, and a link mismatch that requires inspection. Headers "
            "should show at least one failure (e.g., SPF softfail or DMARC fail) "
            "and a Return-Path that differs from the From domain. Include 2-3 "
            "red flags that require attention to notice."
        ),
        "authentic_guidance": (
            "Make the authentic email realistic. It may contain mild urgency "
            "or a deadline (legitimate emails sometimes do) to avoid making it "
            "too easy, but sender domain, links and headers must all be "
            "consistent and SPF/DKIM/DMARC PASS."
        ),
    },
    "Hard": {
        "label": "Hard",
        "summary": "Highly targeted spear-phishing with subtle tells.",
        "phishing_guidance": (
            "Make the phishing email HIGHLY convincing spear-phishing: perfect "
            "grammar, correct branding, personalized details (recipient's name, "
            "plausible project names), calm tone. The ONLY tells should be "
            "subtle: a single-character homoglyph in the domain (e.g., '1' for "
            "'l', '0' for 'o', 'rn' for 'm'), a link whose actual URL differs "
            "only in a subtle way, a Return-Path mismatch, or a DKIM/DMARC "
            "failure visible only in headers. Include 1-2 subtle red flags."
        ),
        "authentic_guidance": (
            "Make the authentic email look slightly 'suspicious' on the surface "
            "(e.g., an unexpected request, a deadline, an attachment, or a "
            "link) so the trainee must verify technical details — but the "
            "domain, links and headers must be fully consistent and PASS."
        ),
    },
}

DIFFICULTY_NAMES: list[str] = list(DIFFICULTY_LEVELS.keys())


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_scenario(scenario_id: str) -> Scenario:
    """Return a scenario by its id."""
    return SCENARIOS_BY_ID[scenario_id]


def build_session_plan(num_emails: int, seed: int | None = None) -> list[str]:
    """
    Build a shuffled list of scenario ids for one training session.

    Roughly half phishing and half authentic, with no repeats where possible.
    """
    rng = random.Random(seed)
    num_phishing = num_emails // 2 + rng.randint(0, num_emails % 2)
    num_authentic = num_emails - num_phishing

    def pick(pool: list[Scenario], count: int) -> list[str]:
        ids = [s.id for s in pool]
        rng.shuffle(ids)
        # Repeat the pool if more emails are requested than scenarios exist.
        while len(ids) < count:
            extra = [s.id for s in pool]
            rng.shuffle(extra)
            ids.extend(extra)
        return ids[:count]

    plan = pick(PHISHING_SCENARIOS, num_phishing) + pick(AUTHENTIC_SCENARIOS, num_authentic)
    rng.shuffle(plan)
    return plan
