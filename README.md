# AI-Driven Phishing Training Environment (NexaMail Security Workbench)

An interactive, local cybersecurity awareness and phishing triage training platform powered by a **Dual-Agent AI Architecture** using Python, Streamlit, and the Google Gemini API (`gemini-3.5-flash-lite`).

---

## Group Members
* **Muhammad Zain Tariq**
* **Abdullah Saleem**

---

## Project Overview
Phishing remains one of the most effective social engineering attack vectors, and traditional static training quickly becomes outdated. This project addresses that challenge by using two specialized AI agents working together in a simulated corporate webmail environment:

1. **The Red Agent (AI Email Generator):** Dynamically generates realistic, simulated emails (both phishing and authentic) across multiple difficulty levels (`Easy`, `Medium`, `Hard`) with structured metadata, simulated links, attachments, and email authentication headers (`SPF`, `DKIM`, `DMARC`).
2. **The Blue Agent (AI Security Trainer):** Evaluates the trainee's classification (`Authentic` vs. `Phishing`) in real time, provides subtle hints on request, explains exact red flags or legitimate indicators, and delivers actionable prevention advice.

---

## Key Features
* **Split-Screen Corporate Inbox Workbench:** A realistic webmail reading pane paired side-by-side with a live Technical Header Inspector and Blue Agent coaching panel.
* **Adaptive Red Agent (Weakness Targeting):** Tracks which phishing tactics the user misses (e.g., *False Urgency*, *Spoofed Domain*, *Mismatched URL*, *Failed Headers*, *Risky Attachment*) and dynamically tailors upcoming phishing simulations to reinforce those weak areas.
* **Technical Header Inspection:** Allows trainees to inspect simulated `From`, `Return-Path`, `SPF`, `DKIM`, `DMARC`, and actual destination URLs before making a decision.
* **Interactive Blue Agent Hints & Feedback:** Instant verdict banners, indicator breakdowns, and tailored coaching after every email.
* **Downloadable End-of-Session Security Reports:** Exports a complete performance report in both **PDF** and **Markdown** formats, including Accuracy %, False Positive Rate, False Negative Rate, Strengths, Weaknesses, and a round-by-round log.
* **Resilient API Handling:** Built-in automatic retry with exponential backoff for temporary API load spikes (`503 UNAVAILABLE` / `429 RESOURCE_EXHAUSTED`).

---

## Tech Stack
* **Language:** Python 3.10+
* **Frontend / UI:** Streamlit (Custom Split-Screen Corporate Light Workbench)
* **AI / LLM:** Google Gemini API (`google-genai` SDK — `gemini-3.5-flash-lite`)
* **Data Validation:** Pydantic (Structured JSON outputs)
* **Reporting:** `fpdf2` (PDF export) & Markdown
* **Environment Management:** `python-dotenv`

---

## Project Structure
```text
├── app.py                 # Main Streamlit Split-Screen UI & session state controller
├── red_agent.py           # Red Agent: Dynamic & adaptive email generator
├── blue_agent.py          # Blue Agent: Hint generator, evaluator & security coach
├── scenarios.py           # Fictional phishing/authentic scenarios & difficulty configs
├── report_generator.py    # End-of-session PDF & Markdown security report builder
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── .gitignore             # Git ignore rules (.env, venv, cache)
└── README.md              # Project documentation