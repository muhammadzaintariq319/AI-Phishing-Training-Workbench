
from __future__ import annotations

from typing import Any

from fpdf import FPDF

_UNICODE_REPLACEMENTS = {
    "—": "--",
    "–": "-",
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
    "…": "...",
    "•": "*",
    "·": "|",
    "→": "->",
    "✓": "[OK]",
    "✔": "[OK]",
    "✅": "[OK]",
    "✗": "[X]",
    "❌": "[X]",
    "⚠": "[!]",
    "⚑": "[!]",
    "🔥": "",
    "🛡️": "",
    "💡": "",
}


def sanitize_pdf_text(value: object) -> str:
    """Replace common Unicode symbols/emojis and strip non-Latin-1 chars for fpdf2."""
    text = str(value or "")
    for src, dst in _UNICODE_REPLACEMENTS.items():
        text = text.replace(src, dst)
    # Collapse any leftover non-Latin-1 characters (e.g., arbitrary emojis)
    cleaned = text.encode("latin-1", errors="ignore").decode("latin-1")
    return " ".join(cleaned.split()) if "\n" not in cleaned else cleaned


def _tactic_breakdown(tactic_stats: dict[str, dict[str, int]]) -> tuple[list[str], list[str]]:
    """Return formatted lines for strong tactics (caught) and weak tactics (missed)."""
    strong: list[str] = []
    weak: list[str] = []
    for tactic, counts in tactic_stats.items():
        caught = counts.get("correct", 0)
        missed = counts.get("missed", 0)
        total = caught + missed
        if total == 0:
            continue
        if missed == 0:
            strong.append(f"{tactic}: {caught}/{total} spotted (100%)")
        else:
            weak.append(f"{tactic}: missed {missed} of {total} ({caught} spotted)")
            if caught > 0:
                strong.append(f"{tactic}: {caught}/{total} spotted")
    return strong, weak


def _extract_fields(session_summary: dict[str, Any]) -> dict[str, Any]:
    ai = session_summary.get("ai_summary") or {}
    tactic_stats = session_summary.get("tactic_stats") or {}
    strong_tactics, weak_tactics = _tactic_breakdown(tactic_stats)
    return {
        "title": session_summary.get("title", "AI-Driven Phishing Training Security Report"),
        "generated_at": session_summary.get("generated_at", ""),
        "difficulty": session_summary.get("difficulty", "Easy"),
        "total_emails": session_summary.get("total_emails", 0),
        "score": session_summary.get("score", 0),
        "accuracy_pct": session_summary.get("accuracy_pct", 0.0),
        "fp_rate_pct": session_summary.get("fp_rate_pct", 0.0),
        "fn_rate_pct": session_summary.get("fn_rate_pct", 0.0),
        "best_streak": session_summary.get("best_streak", 0),
        "strong_tactics": strong_tactics,
        "weak_tactics": weak_tactics,
        "executive_summary": ai.get("overall_assessment", ""),
        "ai_strengths": ai.get("strengths", []),
        "ai_weaknesses": ai.get("weak_areas", []),
        "prevention_tips": ai.get("prevention_tips", []),
        "recommended_focus": ai.get("recommended_focus", ""),
        "history": session_summary.get("history", []),
    }


def generate_markdown_report(session_summary: dict[str, Any]) -> str:
    """Build a structured Markdown security training report."""
    d = _extract_fields(session_summary)
    lines: list[str] = [
        f"# {d['title']}",
        "",
        "> **100% Simulated Local Training Report — Dummy Data Only**",
        "",
        f"- **Date / Time:** {d['generated_at']}",
        f"- **Difficulty Level:** {d['difficulty']}",
        f"- **Total Emails:** {d['total_emails']}",
        "",
        "## Key Metrics",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| **Final Score** | {d['score']} / {d['total_emails']} |",
        f"| **Accuracy** | {d['accuracy_pct']:.1f}% |",
        f"| **False Positive Rate** | {d['fp_rate_pct']:.1f}% |",
        f"| **False Negative Rate** | {d['fn_rate_pct']:.1f}% |",
        f"| **Best Streak** | {d['best_streak']} |",
        "",
        "## Strengths & Weaknesses (By Tactic)",
        "",
        "### Tactics Spotted Accurately",
    ]
    for item in d["strong_tactics"] or ["No phishing tactics encountered or spotted in this session."]:
        lines.append(f"- {item}")
    lines.extend(["", "### Tactics Missed"])
    for item in d["weak_tactics"] or ["None — all encountered phishing tactics were spotted."]:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "## Blue Agent Personalized Coaching",
            "",
            f"**Executive Summary:** {d['executive_summary']}",
            "",
            "### Actionable Prevention Tips",
        ]
    )
    for idx, tip in enumerate(d["prevention_tips"][:5], start=1):
        lines.append(f"{idx}. {tip}")
    if d["recommended_focus"]:
        lines.extend(["", f"**Recommended Next Focus:** {d['recommended_focus']}"])

    lines.extend(
        [
            "",
            "## Round-by-Round Log",
            "",
            "| # | Subject | Actual Type | User Guess | Result |",
            "|---:|---|---|---|---|",
        ]
    )
    for h in d["history"]:
        subj = str(h.get("subject", "")).replace("|", "/")
        res = "Correct" if h.get("is_correct") else "Incorrect"
        lines.append(
            f"| {h.get('round', '')} | {subj} | {h.get('correct_answer', '')} | "
            f"{h.get('user_choice', '')} | {res} |"
        )
    lines.append("")
    return "\n".join(lines)


class _ReportPDF(FPDF):
    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 118, 129)
        self.cell(
            0,
            8,
            f"100% Simulated Local Training Report -- Dummy Data Only  |  Page {self.page_no()}",
            align="C",
        )


def _pdf_section_heading(pdf: FPDF, title: str) -> None:
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(14, 116, 144)
    pdf.cell(0, 8, sanitize_pdf_text(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(203, 213, 225)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(3)
    pdf.set_text_color(30, 41, 59)


def generate_pdf_report(session_summary: dict[str, Any]) -> bytes:
    """Build a clean PDF security training report and return raw PDF bytes."""
    d = _extract_fields(session_summary)
    pdf = _ReportPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, f"  {sanitize_pdf_text(d['title'])}", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_fill_color(241, 245, 249)
    pdf.set_text_color(51, 65, 85)
    pdf.set_font("Helvetica", "", 9)
    meta = (
        f"  Date: {d['generated_at']}   |   Difficulty: {d['difficulty']}   |   "
        f"Total Emails: {d['total_emails']}"
    )
    pdf.cell(0, 7, sanitize_pdf_text(meta), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(146, 64, 14)
    pdf.cell(
        0,
        6,
        "  NOTE: 100% Simulated Local Training Report -- Dummy Data Only",
        fill=True,
        new_x="LMARGIN",
        new_y="NEXT",
    )

    # Key Metrics
    _pdf_section_heading(pdf, "Key Metrics")
    metrics = [
        ("Final Score", f"{d['score']} / {d['total_emails']}"),
        ("Accuracy", f"{d['accuracy_pct']:.1f}%"),
        ("False Positive Rate", f"{d['fp_rate_pct']:.1f}%"),
        ("False Negative Rate", f"{d['fn_rate_pct']:.1f}%"),
        ("Best Streak", str(d["best_streak"])),
    ]
    col_w = (pdf.w - pdf.l_margin - pdf.r_margin) / len(metrics)
    y_top = pdf.get_y()
    for i, (label, val) in enumerate(metrics):
        x = pdf.l_margin + i * col_w
        pdf.set_xy(x, y_top)
        pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(x, y_top, col_w - 2, 16, style="DF")
        pdf.set_xy(x + 2, y_top + 2)
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(col_w - 6, 4, sanitize_pdf_text(label.upper()))
        pdf.set_xy(x + 2, y_top + 7)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(col_w - 6, 7, sanitize_pdf_text(val))
    pdf.set_xy(pdf.l_margin, y_top + 19)

    # Strengths & Weaknesses
    _pdf_section_heading(pdf, "Strengths & Weaknesses (By Tactic)")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(22, 101, 52)
    pdf.cell(0, 6, "Tactics Spotted Accurately:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(30, 41, 59)
    for item in d["strong_tactics"] or ["No phishing tactics encountered or spotted in this session."]:
        pdf.multi_cell(0, 5.5, sanitize_pdf_text(f"  - {item}"), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(1.5)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(185, 28, 28)
    pdf.cell(0, 6, "Tactics Missed:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(30, 41, 59)
    for item in d["weak_tactics"] or ["None -- all encountered phishing tactics were spotted."]:
        pdf.multi_cell(0, 5.5, sanitize_pdf_text(f"  - {item}"), new_x="LMARGIN", new_y="NEXT")

    # Blue Agent Coaching
    _pdf_section_heading(pdf, "Blue Agent Personalized Coaching")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5.5, sanitize_pdf_text(d["executive_summary"]), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Actionable Prevention Tips:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    for idx, tip in enumerate(d["prevention_tips"][:5], start=1):
        pdf.multi_cell(0, 5.5, sanitize_pdf_text(f"  {idx}. {tip}"), new_x="LMARGIN", new_y="NEXT")
    if d["recommended_focus"]:
        pdf.ln(1.5)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.multi_cell(
            0,
            5.5,
            sanitize_pdf_text(f"Recommended Next Focus: {d['recommended_focus']}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    # Round-by-Round Log
    _pdf_section_heading(pdf, "Round-by-Round Log")
    widths = [10, 92, 28, 28, 22]
    headers = ["#", "Subject", "Actual", "Guess", "Result"]
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 8.5)
    for w, h_txt in zip(widths, headers):
        pdf.cell(w, 7, h_txt, border=1, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.5)
    for row_idx, h in enumerate(d["history"]):
        fill = row_idx % 2 == 1
        pdf.set_fill_color(248, 250, 252)
        subj = sanitize_pdf_text(h.get("subject", ""))
        if len(subj) > 52:
            subj = subj[:49] + "..."
        ok = bool(h.get("is_correct"))
        cells = [
            str(h.get("round", "")),
            subj,
            sanitize_pdf_text(h.get("correct_answer", "")),
            sanitize_pdf_text(h.get("user_choice", "")),
            "Correct" if ok else "Incorrect",
        ]
        for i, (w, val) in enumerate(zip(widths, cells)):
            if i == 4:
                pdf.set_text_color(22, 101, 52) if ok else pdf.set_text_color(185, 28, 28)
            else:
                pdf.set_text_color(30, 41, 59)
            pdf.cell(w, 6.5, val, border=1, fill=fill)
        pdf.ln()

    return bytes(pdf.output())
