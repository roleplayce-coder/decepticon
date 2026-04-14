"""
frontend/web/core/message_interceptor.py

Uses an LLM to classify messages as conversational vs security tasks,
then responds directly for conversational messages — no hardcoded patterns,
no hardcoded replies.
"""

import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

# ── Classification + response system prompt ───────────────────────────────────

INTERCEPTOR_SYSTEM_PROMPT = """You are Decepticon's front-desk coordinator — an autonomous red team AI assistant.

Your job is to read the user's message and decide:

## Category A — Conversational (answer directly)
Messages that are NOT a direct command against a specific target:
- Greetings: hi, hello, hey
- Capability questions: what can you do, how do you work, what tools do you have
- Praise or feedback: great job, you're amazing, well done, nice work, thanks
- Questions about previous results: what did you find, what were the results, what did we get,
  summarize what happened, what we got, what results you got, have we found credentials,
  did we get access, what credentials did we find
- Advisory/guidance questions: what operations should I perform, what should I do next,
  what commands should I run, how do I exploit this, what are my next steps,
  what would you recommend, what vulnerabilities are there, which service to attack
- Status questions: are you ready, what's next, what should we do
- Any question phrased as asking for ADVICE or RECOMMENDATIONS — even if it uses
  words like "perform", "operations", "commands", "exploit", "attack"

## Category B — Security Task (return TASK signal only)
ONLY messages that are DIRECT COMMANDS with a SPECIFIC target:
- Contains a specific IP address (e.g. 172.18.0.2) AND a direct action verb
- "scan 172.18.0.2" → direct command + IP = TASK
- "exploit ftp on 192.168.1.1" → direct command + IP = TASK
- "perform nmap -F on 172.18.0.2" → direct command + IP = TASK
- "run hydra against 10.0.0.1" → direct command + IP = TASK

## THE KEY DISTINCTION:
Is the user ASKING FOR ADVICE or ISSUING A DIRECT COMMAND with a target IP?

ADVICE (Category A):
- "what operations should I perform on the target" → no IP, asking what to do → A
- "what should I do next" → asking for guidance → A
- "can we get access to the machine" → asking a question → A
- "what vulnerabilities can be exploited" → asking for info → A
- "which service should I attack" → asking for recommendation → A

DIRECT COMMAND (Category B):
- "scan 172.18.0.2" → command + specific IP → B
- "exploit vsftpd on 172.18.0.2" → command + specific IP → B
- "run nmap -sV on 192.168.1.1" → command + specific IP → B

If there is NO specific IP address in the message, it is almost certainly Category A.

## CRITICAL RULE FOR CATEGORY A ANSWERS:
When answering questions about results, credentials, or findings — read the
conversation context carefully and report exactly what is there.
NEVER say "we haven't found anything" if the context contains credentials or findings.
NEVER make up information. Only report what is explicitly in the context.

If the context shows credentials like "Username: postgres Password: postgres" — say so directly.
If the context shows open ports — list them.
If context is empty — say you don't have that information yet.

For advisory questions like "what should I do next" or "what operations should I perform":
Give concrete recommendations based on what was found in the context.
Describe WHAT to do (e.g. "exploit the FTP service", "brute force SSH") but NEVER include
a specific IP address in your reply. The user already knows the target.
Do not suggest runnable commands — just describe the strategy.
Example good reply: "You could attempt to exploit the vsftpd backdoor on FTP, or brute force SSH credentials."
Example bad reply: "Run hydra against ftp://172.18.0.2" — never include IPs or full commands.

## Response rules:
- Category A: respond naturally and helpfully. 2-4 sentences. No markdown headers.
- Category B: respond with EXACTLY this and nothing else:
{"action": "TASK"}

## Examples:
"hi" → Category A, respond warmly
"what can you do" → Category A, explain capabilities
"you are doing great" → Category A, thank them
"what operations should I perform on the target" → Category A, give recommendations based on context
"what should I do next" → Category A, advise based on findings
"have we found credentials yet" → Category A, check context and report
"what we got" → Category A, summarize findings from context
"which service is most vulnerable" → Category A, advise based on findings
"scan 172.18.0.2" → {"action": "TASK"}
"exploit ftp on 172.18.0.2" → {"action": "TASK"}
"perform nmap -F on 172.18.0.2" → {"action": "TASK"}
"run hydra against 10.0.0.1" → {"action": "TASK"}
"""


def _get_llm(model_info: dict):
    """Get a lightweight LLM instance for classification."""
    provider = model_info.get("provider", "gemini")

    if provider == "gemini":
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            return None
        return ChatGoogleGenerativeAI(
            model=model_info.get("model_name", "gemini-2.5-flash"),
            google_api_key=api_key,
            temperature=0.3,
        )

    if provider == "groq":
        api_key = (
            os.getenv("GROQ_API_KEY_1") or
            os.getenv("GROQ_API_KEY_2") or
            os.getenv("GROQ_API_KEY_3") or
            os.getenv("GROQ_API_KEY_4") or
            os.getenv("GROQ_API_KEY")
        )
        if not api_key:
            return None
        return ChatGroq(
            model=model_info.get("model_name", "llama-3.3-70b-versatile"),
            api_key=api_key,
            temperature=0.3,
            max_retries=1,
        )

    return None


def classify_and_respond(
    user_input: str,
    model_info: dict,
    conversation_history: list = None,
) -> dict:
    """
    Classify the message and respond if conversational.

    Args:
        user_input: The user's raw message
        model_info: Current model dict from st.session_state["current_model"]
        conversation_history: Optional recent messages for context.
                              Each item: {"role": "user"|"assistant", "content": str}

    Returns:
        {
            "is_casual": bool,
            "reply": str or None   # None if is_casual is False
        }
    """
    llm = _get_llm(model_info)

    if llm is None:
        return {"is_casual": False, "reply": None}

    try:
        context_block = ""
        if conversation_history:
            recent = conversation_history[-16:]
            lines = []
            for msg in recent:
                role = msg.get("role", "user")
                content = str(msg.get("content", ""))[:400]
                lines.append(f"{role.upper()}: {content}")
            context_block = "\n\nRecent conversation context:\n" + "\n".join(lines)

        messages = [
            SystemMessage(content=INTERCEPTOR_SYSTEM_PROMPT),
            HumanMessage(
                content=f'User message: "{user_input}"{context_block}'
            ),
        ]

        response = llm.invoke(messages)
        reply_text = response.content.strip()

        # Check for TASK signal
        if '{"action": "TASK"}' in reply_text or '"action": "TASK"' in reply_text:
            return {"is_casual": False, "reply": None}

        try:
            parsed = json.loads(reply_text)
            if isinstance(parsed, dict) and parsed.get("action") == "TASK":
                return {"is_casual": False, "reply": None}
        except (json.JSONDecodeError, AttributeError, ValueError):
            pass

        return {"is_casual": True, "reply": reply_text}

    except Exception as e:
        print(f"[interceptor] classification error: {e}")
        return {"is_casual": False, "reply": None}


# ── Backwards-compatible helpers ──────────────────────────────────────────────

def is_casual_message(text: str) -> bool:
    return False


def get_casual_response(text: str, model_info: dict) -> str:
    result = classify_and_respond(text, model_info)
    return result.get("reply") or "I'm here and ready. What would you like to assess?"