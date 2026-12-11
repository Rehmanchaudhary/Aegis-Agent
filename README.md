# Aegis — Personal Autonomous AI Agent

An extensible AI agent that takes a plain-English goal, decides on its own which tools to use, and completes multi-step tasks — built on real LLM tool-calling, not a fixed script. Freelance lead evaluation is the first capability built on top of this core; the architecture is designed so new tools (web scraping, spreadsheet automation, document generation) plug in without touching the agent's core logic.

## Core capability (v1): Freelance Lead Intelligence

- **Check inbox** — scans Gmail for unread emails
- **Evaluate a lead** — scores any freelance opportunity (from email or pasted text) against a real project portfolio, estimates a fair rate, flags red flags (vague scope, scam patterns), and picks the most relevant past project as evidence
- **Draft a proposal** — writes a tailored, non-generic pitch referencing real experience
- **Log to tracker** — every evaluated lead is saved locally to `leads_tracker.csv` (git-ignored; see `leads_tracker.sample.csv` for the format) with fit score, rate, category, and full proposal draft
- **Send replies** — only with explicit human approval; never sends autonomously

## Architecture

User goal (plain English)
↓
agent.py (the core reasoning engine)
↓
decides which tool(s) to call, in what order, using real results at each step
↓
tools/email_tool.py → check inbox, send replies
tools/lead_tool.py → evaluate leads, draft proposals, log to CSV
↓
result fed back to the LLM
↓
final answer to the user


Built on Groq's structured tool-calling (`llama-3.3-70b-versatile`) in a retry-safe loop — it calls one tool, waits for the real result, then decides its next move, chaining tools together for a single instruction instead of running one fixed path. New tools are added by writing a function in `tools/`, describing it in the schema, and registering it — the core loop doesn't change.

## Setup

```bash
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

Create a `.env` file:

GROQ_API_KEY=your_key
GMAIL_ADDRESS=your_email
GMAIL_APP_PASSWORD=your_app_password


## Run it

```bash
python src/agent.py
```

Example prompts:
- `"Check my inbox for freelance leads and log any you find."`
- `"Evaluate this lead: [paste job posting text]. Log it as source linkedin."`

## Safety

- Never sends emails without explicit confirmation
- Automated/system emails are recognized and skipped, not treated as leads
- All API keys stored in `.env`, excluded from version control via `.gitignore`

## Roadmap

- Web scraping tool (client research, lead sourcing from public job boards)
- Spreadsheet automation tool
- Document/resume generation tool

## Built with

Python · Groq API (Llama 3.3 70B) · IMAP/SMTP · CSV-based tracking

## Example output

```text
What do you want the agent to do? Evaluate this lead: [job posting text]. Log it as source linkedin.
Calling tool: process_lead(...)
Agent response: Fit score 8/10, category AI/Automation, estimated rate $150-300.
Best matching project: AI Email Automation. Red flags: None.
A tailored proposal draft was generated and the lead was logged locally.
```

This is an illustrative example of the output shape, not a recorded client lead.

## Privacy

Real lead data is local only. `leads_tracker.csv` is listed in `.gitignore`; only `leads_tracker.sample.csv`, containing a clearly labelled fake example row, is committed. Never commit a real tracker, inbox contents, or `.env` values.

## Licence

MIT — see [LICENSE](LICENSE).
