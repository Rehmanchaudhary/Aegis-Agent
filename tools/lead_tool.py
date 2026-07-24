import os
import csv
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.1-8b-instant"
YOUR_NAME = "Rehman"

TRACKER_FILE = "leads_tracker.csv"

PORTFOLIO_PROJECTS = [
    {"name": "AI Email Automation", "skills": "Python, Groq LLM API, IMAP/SMTP, workflow automation"},
    {"name": "AI Voyage Copilot", "skills": "Python, Streamlit, AI-generated itineraries, natural language apps"},
    {"name": "ISO 4217 Currency Explorer Dashboard", "skills": "Python, Streamlit, Plotly, data dashboards, forecasting"},
    {"name": "Cloud-Deployed Personal Portfolio", "skills": "AWS S3, EC2, Apache2, deployment"},
    {"name": "Gesture & Bluetooth Robot Car", "skills": "Arduino, embedded systems, sensor integration"},
    {"name": "Custom PCB Design", "skills": "PCB design, power electronics, hardware"},
]


def ask_ai(prompt):
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return response.choices[0].message.content.strip()


def evaluate_lead(job_text):
    """Score a job posting against Rehman's real skills, estimate a rate, and flag red flags."""
    portfolio_summary = "\n".join(f"- {p['name']}: {p['skills']}" for p in PORTFOLIO_PROJECTS)

    prompt = f"""
You are evaluating a freelance job posting for this candidate's fit.

Candidate's real project portfolio:
{portfolio_summary}

Job posting:
{job_text}

Respond in EXACTLY this format, nothing else:
FIT_SCORE: (a number 1-10, how well the candidate's skills match)
CATEGORY: (one of: AI/Automation, Web/Software, Data/Dashboard, Hardware/Robotics, Other)
ESTIMATED_RATE: (a realistic USD range for this scope, e.g. "$150-300")
BEST_MATCHING_PROJECT: (the single most relevant project name from the portfolio above)
RED_FLAGS: (any warning signs like vague scope, unrealistic budget, scam patterns — or "None")
"""
    result = ask_ai(prompt)

    evaluation = {}
    for line in result.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            evaluation[key.strip()] = value.strip()
    return evaluation


def generate_proposal(job_text, evaluation):
    """Draft a tailored freelance proposal referencing a real matching project."""
    prompt = f"""
Write a short, confident freelance proposal (under 150 words) for this job posting.

Job posting:
{job_text}

Reference this real project as proof of relevant experience:
{evaluation.get('BEST_MATCHING_PROJECT', 'relevant project experience')}

Candidate name: {YOUR_NAME}
Do not use generic filler like "I am excited to apply." Be specific and direct.
End with a simple sign-off with the candidate's name.
"""
    return ask_ai(prompt)


def log_lead(source, subject, evaluation, proposal):
    """Append this lead to the CSV tracker."""
    file_exists = os.path.isfile(TRACKER_FILE)
    with open(TRACKER_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Date", "Source", "Subject", "Fit Score", "Category", "Estimated Rate", "Best Project", "Red Flags", "Proposal Draft"])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            source,
            subject,
            evaluation.get("FIT_SCORE", ""),
            evaluation.get("CATEGORY", ""),
            evaluation.get("ESTIMATED_RATE", ""),
            evaluation.get("BEST_MATCHING_PROJECT", ""),
            evaluation.get("RED_FLAGS", ""),
            proposal
        ])


def process_lead(job_text, source="linkedin", subject="Untitled lead"):
    """Full pipeline: evaluate a job posting, draft a proposal, and log it to the tracker."""
    evaluation = evaluate_lead(job_text)
    proposal = generate_proposal(job_text, evaluation)
    log_lead(source, subject, evaluation, proposal)
    return {
        "fit_score": evaluation.get("FIT_SCORE"),
        "category": evaluation.get("CATEGORY"),
        "estimated_rate": evaluation.get("ESTIMATED_RATE"),
        "best_matching_project": evaluation.get("BEST_MATCHING_PROJECT"),
        "red_flags": evaluation.get("RED_FLAGS"),
        "proposal_draft": proposal
    }