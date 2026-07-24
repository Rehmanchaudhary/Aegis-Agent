import os
import email
import smtplib
from email.utils import parseaddr
from email.mime.text import MIMEText
from dotenv import load_dotenv
from groq import Groq
from imapclient import IMAPClient

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(api_key=GROQ_API_KEY)
MODEL = "llama-3.3-70b-versatile"
YOUR_NAME = "Rehman"

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465


def fetch_latest_unread_email():
    with IMAPClient(IMAP_HOST, ssl=True) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.select_folder("INBOX")
        messages = server.search(["UNSEEN"])
        if not messages:
            return None
        latest_uid = messages[-1]
        raw_message = server.fetch([latest_uid], ["RFC822"])[latest_uid][b"RFC822"]
        msg = email.message_from_bytes(raw_message)
        sender_name, sender_email = parseaddr(msg.get("From", ""))
        if not sender_email:
            return None
        if not sender_name:
            sender_name = sender_email.split("@")[0]
        subject = msg.get("Subject", "(no subject)")
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")).lower():
                    charset = part.get_content_charset() or "utf-8"
                    payload = part.get_payload(decode=True)
                    if payload:
                        body = payload.decode(charset, errors="replace")
                    break
        else:
            charset = msg.get_content_charset() or "utf-8"
            payload = msg.get_payload(decode=True)
            if payload:
                body = payload.decode(charset, errors="replace")
        body = body.strip() or "(No readable plain-text content found.)"
        return {"uid": latest_uid, "sender_name": sender_name, "sender_email": sender_email, "subject": subject, "body": body}


def ask_ai(prompt):
    response = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.3)
    return response.choices[0].message.content.strip()


def classify_email(text):
    return ask_ai(f"Classify this email into exactly ONE category:\nOrder Issue\nComplaint\nGeneral Inquiry\nSupport Request\nSpam/Irrelevant\nRespond with ONLY the category name.\n\nEmail:\n{text}")


def detect_urgency(text):
    return ask_ai(f"Rate this email as exactly ONE:\nHigh\nMedium\nLow\nRespond with ONLY the urgency level.\n\nEmail:\n{text}")


def generate_reply(text, sender_name):
    return ask_ai(f"You are a professional email assistant.\nWrite a short, natural, professional reply to this email.\nThe sender's name is:\n{sender_name}\nStart with:\nDear {sender_name},\nEnd with exactly:\nBest regards,\n{YOUR_NAME}\nDo not use placeholders.\n\nEmail:\n{text}")


def check_inbox():
    """Fetch the latest unread email, classify it, detect urgency, and draft a reply. Does NOT send anything."""
    email_data = fetch_latest_unread_email()
    if email_data is None:
        return {"status": "empty", "message": "No new unread emails."}

    category = classify_email(email_data["body"])
    urgency = detect_urgency(email_data["body"])
    draft = generate_reply(email_data["body"], email_data["sender_name"])

    return {
        "status": "found",
        "sender_name": email_data["sender_name"],
        "sender_email": email_data["sender_email"],
        "subject": email_data["subject"],
        "category": category,
        "urgency": urgency,
        "draft_reply": draft
    }


def send_reply(to_address, subject, body):
    """Send an email reply. Only call this when the user has explicitly approved sending."""
    message = MIMEText(body)
    message["From"] = GMAIL_ADDRESS
    message["To"] = to_address
    message["Subject"] = f"Re: {subject}"
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_ADDRESS, [to_address], message.as_string())
    return {"status": "sent", "to": to_address}