import os
import json
from dotenv import load_dotenv
from groq import Groq

import sys
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "tools"))

from email_tool import check_inbox, send_reply
from lead_tool import process_lead

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"

tools = [
    {
        "type": "function",
        "function": {
            "name": "check_inbox",
            "description": "Check Gmail for the latest unread email. Returns sender, subject, body, category, urgency, and a draft reply. Does NOT send anything.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "process_lead",
            "description": "Evaluate a freelance job posting (from email or pasted text) against the candidate's real skills, estimate a rate, draft a tailored proposal, and log it to the tracker.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_text": {"type": "string", "description": "The full text of the job posting or lead"},
                    "source": {"type": "string", "description": "Where this lead came from, e.g. 'email' or 'linkedin'"},
                    "subject": {"type": "string", "description": "A short title/subject for this lead"}
                },
                "required": ["job_text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_reply",
            "description": "Send an email reply. Only call this when the user has explicitly approved sending, with the exact to_address, subject, and body.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to_address": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"}
                },
                "required": ["to_address", "subject", "body"]
            }
        }
    }
]

available_functions = {
    "check_inbox": lambda **kwargs: check_inbox(),
    "process_lead": lambda **kwargs: process_lead(**kwargs),
    "send_reply": lambda **kwargs: send_reply(**kwargs),
}


def run_agent(user_goal, max_steps=5):
    messages = [
        {"role": "system", "content": (
            "You are Rehman's personal freelance automation agent. "
            "You can check his inbox, evaluate freelance leads and draft proposals, "
            "and send email replies (only with explicit approval). "
            "You must use the provided tools to take real actions — never invent your own "
            "tool names or write fake tool calls as text. Only use the exact tools given to you. "
            "CRITICAL: Call only ONE tool at a time. Never call a tool using guessed or placeholder "
            "data — always wait for a tool's real result before deciding your next step. "
            "If check_inbox returns status 'empty', stop immediately and tell the user there are "
            "no new emails — do not call check_inbox again in the same run. "
            "If check_inbox finds an email from an automated/no-reply sender or a system notification "
            "(like a Google security alert), do NOT treat it as a freelance lead — tell the user it's "
            "not a real opportunity and stop. "
            "When calling process_lead after check_inbox found a genuine lead, use the EXACT subject and "
            "body text that check_inbox actually returned, never placeholder text."
        )},
        {"role": "user", "content": user_goal}
    ]

    for step in range(max_steps):
        message = None
        last_error = None

        for attempt in range(3):
            try:
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )
                message = response.choices[0].message
                break
            except Exception as e:
                last_error = e
                print(f"⚠️ Tool-call generation failed (attempt {attempt + 1}/3), retrying...")

        if message is None:
            return f"Agent failed after 3 retries. Last error: {last_error}"

        print("DEBUG tool_calls:", message.tool_calls)

        if not message.tool_calls:
            return message.content

        messages.append(message)

        tool_call = message.tool_calls[0]
        func_name = tool_call.function.name

        raw_args = tool_call.function.arguments
        args = json.loads(raw_args) if raw_args else {}
        if args is None:
            args = {}

        print(f"\n🔧 Calling tool: {func_name}({args})")

        try:
            result = available_functions[func_name](**args)
        except Exception as e:
            result = {"error": str(e)}

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "name": func_name,
            "content": json.dumps(result, default=str)
        })

        if func_name == "check_inbox" and isinstance(result, dict) and result.get("status") == "empty":
            return "Checked your inbox — no new unread emails found."

    return "Reached step limit — task may be incomplete."


if __name__ == "__main__":
    goal = input("What do you want the agent to do? ")
    answer = run_agent(goal)
    print("\nAgent response:", answer)