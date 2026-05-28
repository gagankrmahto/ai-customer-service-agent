import os
import json
import re
import sys
import warnings
from typing import Dict, Any, List, Union, Iterator, Optional

import requests
from dotenv import load_dotenv

from tools import kb, tickets, http_tool

load_dotenv()

MODEL_API = os.environ.get("MODEL_API", "").strip()
MODEL_ID = os.environ.get("MODEL_ID", "").strip()
USER_KEY = os.environ.get("USER_KEY", "").strip()

MODEL_PROVIDER = os.environ.get("MODEL_PROVIDER", "").lower()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash-exp")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMMA_MODEL = os.environ.get("GEMMA_MODEL", "gemma:latest")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL_TIMEOUT = int(os.environ.get("MODEL_TIMEOUT", "120"))
MODEL_CA_BUNDLE = os.environ.get("MODEL_CA_BUNDLE", "").strip()
MODEL_SSL_VERIFY = os.environ.get("MODEL_SSL_VERIFY", "true").lower() not in (
    "0",
    "false",
    "no",
)
_use_system_ca = os.environ.get("MODEL_USE_SYSTEM_CA", "").lower()
if _use_system_ca in ("1", "true", "yes"):
    MODEL_USE_SYSTEM_CA = True
elif _use_system_ca in ("0", "false", "no"):
    MODEL_USE_SYSTEM_CA = False
else:
    MODEL_USE_SYSTEM_CA = sys.platform == "darwin"


def _resolve_ssl_verify() -> Union[bool, str]:
    if not MODEL_SSL_VERIFY:
        warnings.filterwarnings("ignore", message="Unverified HTTPS request")
        return False

    if MODEL_CA_BUNDLE:
        path = os.path.expanduser(MODEL_CA_BUNDLE)
        if not os.path.isfile(path):
            raise RuntimeError(f"MODEL_CA_BUNDLE file not found: {path}")
        return path

    if MODEL_USE_SYSTEM_CA:
        try:
            import truststore

            truststore.inject_into_ssl()
        except ImportError:
            raise RuntimeError(
                "MODEL_USE_SYSTEM_CA is enabled but truststore is not installed. "
                "Run: pip install truststore"
            ) from None

    return True


MODEL_SSL_VERIFY_SETTING = _resolve_ssl_verify()

if not MODEL_PROVIDER:
    if MODEL_API and MODEL_ID and USER_KEY:
        MODEL_PROVIDER = "custom"
    else:
        MODEL_PROVIDER = "gemini"

client = None


def _custom_endpoint_configured() -> bool:
    return bool(MODEL_API and MODEL_ID and USER_KEY)


def _normalize_model_api(url: str) -> str:
    url = url.strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    if url.endswith(":443"):
        url = url[:-4]
    return url


def _custom_chat_url() -> str:
    base = _normalize_model_api(MODEL_API)
    path = os.environ.get(
        "MODEL_API_PATH", "/v1beta/openai/chat/completions"
    ).strip()
    if not path.startswith("/"):
        path = "/" + path
    return f"{base}{path}"


def _extract_openai_chat_text(payload: dict) -> str:
    choices = payload.get("choices") or []
    if not choices:
        raise RuntimeError(f"Model returned no choices: {payload}")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if content is None:
        raise RuntimeError(f"Model returned no message content: {payload}")
    return content


def _custom_chat_body(prompt: str, stream: bool = False) -> dict:
    body = {
        "model": MODEL_ID,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": float(os.environ.get("MODEL_TEMPERATURE", "0")),
        "stream": stream,
    }
    max_tokens = os.environ.get("MODEL_MAX_TOKENS", "").strip()
    if max_tokens:
        body["max_tokens"] = int(max_tokens)
    return body


def _custom_chat_headers() -> dict:
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {USER_KEY}",
    }


def _raise_for_custom_response_error(response: requests.Response) -> None:
    if response.status_code in (401, 403):
        raise RuntimeError(
            "Model gateway returned authentication error. "
            "Use Authorization: Bearer with USER_KEY (APIcast token)."
        )
    if not response.ok:
        raise RuntimeError(
            f"Model request failed ({response.status_code}): {response.text[:500]}"
        )


def _custom_post(prompt: str, *, stream: bool = False) -> requests.Response:
    url = _custom_chat_url()
    try:
        return requests.post(
            url,
            json=_custom_chat_body(prompt, stream=stream),
            headers=_custom_chat_headers(),
            timeout=MODEL_TIMEOUT,
            verify=MODEL_SSL_VERIFY_SETTING,
            stream=stream,
        )
    except requests.exceptions.SSLError as exc:
        raise RuntimeError(
            "SSL verification failed for MODEL_API. "
            "If you added certs to the macOS Keychain, set MODEL_USE_SYSTEM_CA=true "
            "(uses truststore) or export CAs to a .pem and set MODEL_CA_BUNDLE=/path/to/bundle.pem. "
            "As a last resort, set MODEL_SSL_VERIFY=false."
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            f"Model request timed out after {MODEL_TIMEOUT}s ({url})"
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Could not reach model endpoint ({url}): {exc}") from exc


def _iter_openai_sse_tokens(response: requests.Response) -> Iterator[str]:
    for line in response.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue
        payload = line[6:].strip()
        if payload == "[DONE]":
            break
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            continue
        choices = data.get("choices") or []
        if not choices:
            continue
        delta = choices[0].get("delta") or {}
        content = delta.get("content")
        if content:
            yield content


def _custom_stream_text(prompt: str) -> Iterator[str]:
    response = _custom_post(prompt, stream=True)
    _raise_for_custom_response_error(response)
    yield from _iter_openai_sse_tokens(response)


def _custom_generate_text(prompt: str) -> str:
    response = _custom_post(prompt, stream=False)
    _raise_for_custom_response_error(response)
    return _extract_openai_chat_text(response.json())


def _gemini_generate_text(prompt: str) -> str:
    response = client.generate_content(prompt)
    return response.text


def _init_model_client():
    global client

    if MODEL_PROVIDER == "gemma":
        try:
            requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
            print(f"Using Gemma model: {GEMMA_MODEL} via Ollama at {OLLAMA_BASE_URL}")
        except requests.exceptions.RequestException:
            raise RuntimeError(
                f"Cannot connect to Ollama server at {OLLAMA_BASE_URL}. "
                "Make sure Ollama is running: ollama serve"
            )
        client = None
        return

    if MODEL_PROVIDER == "custom":
        if not _custom_endpoint_configured():
            raise RuntimeError(
                "Custom model endpoint requires MODEL_API, MODEL_ID, and USER_KEY"
            )
        endpoint = _normalize_model_api(MODEL_API)
        print(f"Using custom model: {MODEL_ID} at {endpoint} (OpenAI chat API)")
        if MODEL_SSL_VERIFY_SETTING is False:
            print("MODEL_SSL_VERIFY=false (TLS certificate verification disabled)")
        elif isinstance(MODEL_SSL_VERIFY_SETTING, str):
            print(f"TLS verify using CA bundle: {MODEL_SSL_VERIFY_SETTING}")
        elif MODEL_USE_SYSTEM_CA:
            print("TLS verify using system trust store (Keychain on macOS)")
        client = None
        return

    if MODEL_PROVIDER == "gemini":
        import google.generativeai as genai

        if not GEMINI_API_KEY:
            raise RuntimeError("Set GEMINI_API_KEY environment variable for Gemini provider")
        genai.configure(api_key=GEMINI_API_KEY)
        client = genai.GenerativeModel(GEMINI_MODEL)
        print(f"Using Gemini model: {GEMINI_MODEL}")
        return

    raise RuntimeError(
        f"Unknown MODEL_PROVIDER: {MODEL_PROVIDER}. "
        "Options: 'custom' (MODEL_API/MODEL_ID/USER_KEY), 'gemini', or 'gemma'"
    )


_init_model_client()

TOOLS = {
    "search_kb": {
        "description": "Search local knowledge-base. Input: a query string. Returns: list of kb items.",
        "args": {"query": "string", "top_k": "int"},
    },
    "create_ticket": {
        "description": "Create a support ticket ONLY for escalation. Input: customer_name, customer_email, subject, body. Returns ticket_id."
    },
    "http_get": {
        "description": "Make a HTTP GET request to an external API when needed."
    },
}

SUPPORT_PERSONA = """You are a real customer support agent chatting with a customer.
Write naturally in first person (I/we). Be warm, concise, and helpful.
Answer the customer's actual question directly — do not describe how you processed their message,
do not mention tools, traces, systems, JSON, or internal steps, and do not use formal letter
sign-offs like "Best regards, The Support Team"."""


def _format_trace_context(trace: List[Dict[str, Any]]) -> str:
    lines = []
    for entry in trace:
        action = entry.get("action")
        result = entry.get("result")
        if action == "search_kb" and result:
            for item in result:
                title = item.get("title", "Article")
                content = (item.get("content") or "").strip()
                lines.append(f"Knowledge base — {title}:\n{content}")
        elif action == "create_ticket" and result:
            ticket_id = result.get("ticket_id")
            if ticket_id:
                lines.append(f"A support ticket was created (reference #{ticket_id}).")
        elif action == "http_get" and result:
            lines.append(f"External lookup result: {json.dumps(result)[:800]}")
    return "\n\n".join(lines) if lines else "No knowledge base articles matched."


def _ticket_ids_from_trace(trace: List[Dict[str, Any]]) -> List[int]:
    ids: List[int] = []
    for entry in trace:
        if entry.get("action") != "create_ticket":
            continue
        tid = (entry.get("result") or {}).get("ticket_id")
        if tid is not None and tid not in ids:
            ids.append(tid)
    return ids


def _reply_mentions_ticket_id(reply: str, ticket_id: int) -> bool:
    tid = re.escape(str(ticket_id))
    patterns = (
        rf"#\s*{tid}\b",
        rf"\bticket\s*(?:id|number|#:?)?\s*#?\s*{tid}\b",
        rf"\b(?:case|reference)\s*(?:number\s+is\s+)?#?\s*{tid}\b",
        rf"\breference\s+number\s+is\s+{tid}\b",
    )
    return any(re.search(pat, reply, re.I) for pat in patterns)


def _user_requests_new_ticket(message: str) -> bool:
    """Detect when the customer explicitly wants a separate new ticket."""
    if not message:
        return False
    patterns = (
        r"\banother\s+ticket\b",
        r"\bnew\s+ticket\b",
        r"\bsecond\s+ticket\b",
        r"\bone\s+more\s+ticket\b",
        r"\bseparate\s+ticket\b",
        r"\bopen\s+(?:a\s+)?(?:new|another)\s+(?:ticket|case)\b",
        r"\bcreate\s+(?:me\s+)?(?:a\s+)?(?:new|another)\s+ticket\b",
    )
    lower = message.lower()
    return any(re.search(p, lower) for p in patterns)


def _replace_ticket_placeholders(text: str, ticket_ids: List[int]) -> str:
    """Replace unresolved ticket template placeholders with concrete IDs."""
    if not text:
        return ""

    ref = f"#{ticket_ids[0]}" if len(ticket_ids) == 1 else ""
    placeholder_pattern = re.compile(
        r"\{\{\s*(?:create_ticket(?:\.result)?\.)?ticket_id\s*\}\}"
        r"|\{\s*(?:create_ticket(?:\.result)?\.)?ticket_id\s*\}",
        re.I,
    )

    if ref:
        text = placeholder_pattern.sub(ref, text)
    else:
        text = placeholder_pattern.sub("", text)

    text = re.sub(r"\{\{[^{}]*ticket[^{}]*\}\}", "", text, flags=re.I)
    text = re.sub(r"\{[^{}]*ticket[^{}]*\}", "", text, flags=re.I)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _ensure_ticket_ids_in_reply(
    reply: Optional[str], trace: List[Dict[str, Any]]
) -> str:
    """Guarantee created ticket IDs appear in the customer-visible reply."""
    ticket_ids = _ticket_ids_from_trace(trace)
    if not ticket_ids:
        return (reply or "").strip()

    text = _replace_ticket_placeholders((reply or "").strip(), ticket_ids)
    missing = [tid for tid in ticket_ids if not _reply_mentions_ticket_id(text, tid)]
    if not missing:
        return text

    if len(missing) == 1:
        note = (
            f"Your support ticket reference is #{missing[0]}. "
            "We'll follow up using the email on file."
        )
    else:
        refs = ", ".join(f"#{tid}" for tid in missing)
        note = f"Your support ticket references are {refs}."

    if not text:
        return f"I've opened a support ticket for you. {note}"

    return f"{text}\n\n{note}"


def _generate_text(prompt: str) -> str:
    if MODEL_PROVIDER == "gemma":
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": GEMMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        response.raise_for_status()
        return response.json()["response"]

    if MODEL_PROVIDER == "custom":
        return _custom_generate_text(prompt)

    return _gemini_generate_text(prompt)


def _generate_text_stream(prompt: str) -> Iterator[str]:
    if MODEL_PROVIDER == "custom":
        yield from _custom_stream_text(prompt)
        return

    text = _generate_text(prompt)
    if text:
        yield text


def _status_message_for_action(action: str) -> str:
    return {
        "search_kb": "Searching the knowledge base…",
        "create_ticket": "Creating a support ticket…",
        "http_get": "Fetching external information…",
        "respond": "Preparing your reply…",
    }.get(action, f"Running {action}…")


def _parse_planner_json(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\})", text, re.S)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        raise RuntimeError("Planner produced non-JSON response: " + text)


def call_planner(user_message: str, context: Dict[str, Any] = None) -> dict:
    meta = context or {}
    customer_name = meta.get("customer_name") or "Customer"
    customer_email = meta.get("customer_email") or "customer@example.com"
    prompt = f"""
{SUPPORT_PERSONA}

You are planning how to help a customer. Output ONLY valid JSON with a "plan" array.

Each step: {{ "action": "...", "args": {{...}}, "reason": "internal note only" }}

Actions:
- search_kb: use for policy, product, account, or how-to questions (args: query, top_k)
- create_ticket: ONLY if the customer explicitly asks for a human, escalation, or to open a case (args: customer_name, customer_email, subject, body)
- http_get: rarely needed (args: url)
- respond: end with this when you can answer directly in args.text (must be the full customer-ready message)

Rules:
- Use at most ONE create_ticket step per plan (never call it twice in the same response).
- If the customer asks for another/new/separate ticket, you MUST create_ticket (they want a new case, not the old one).
- Never put template placeholders in respond text (no {{{{ticket_id}}}} or {{ticket_id}}, or similar).
- If the plan includes create_ticket, the customer-facing message (respond or synthesis) MUST include the ticket number once the ticket exists.
- For greetings or small talk, use a single respond step only — never search_kb or create_ticket.
- For factual or policy questions, search_kb first, then respond OR omit respond and let synthesis run.
- Do NOT create_ticket for questions you can answer from the knowledge base (returns, shipping, account, order tracking how-to).
- Do NOT invent placeholder names like "John Doe"; use customer_name="{customer_name}" and customer_email="{customer_email}" if you must create_ticket.
- args.text on respond must read like a real support agent message, never mention plans, tools, or traces.

Customer message: {user_message}
Customer context: name={customer_name}, email={customer_email}
Available tools: {json.dumps(TOOLS, indent=0)}
"""
    return _parse_planner_json(_generate_text(prompt))


def _run_plan_step(
    step: Dict[str, Any],
    metadata: Optional[Dict[str, Any]] = None,
    active_ticket_id: Optional[int] = None,
) -> Dict[str, Any]:
    action = step.get("action")
    args = dict(step.get("args", {}))
    reason = step.get("reason", "")
    entry = {"action": action, "reason": reason, "args": args, "result": None}
    meta = metadata or {}

    if action == "search_kb":
        entry["result"] = kb.search_kb(args.get("query"), top_k=args.get("top_k", 5))
    elif action == "create_ticket":
        force_new = bool(meta.get("force_new_ticket"))
        if active_ticket_id is not None and not force_new:
            entry["result"] = {"ticket_id": active_ticket_id, "reused": True}
        else:
            name = args.get("customer_name") or meta.get("customer_name") or "Customer"
            email = args.get("customer_email") or meta.get("customer_email") or "unknown@example.com"
            if name.lower() in ("unknown", "john doe") and meta.get("customer_name"):
                name = meta.get("customer_name")
            if email in ("unknown", "unknown@example.com") and meta.get("customer_email"):
                email = meta.get("customer_email")
            cid = tickets.create_ticket(
                name,
                email,
                args.get("subject", "Support request"),
                args.get("body", ""),
                force_new=force_new,
            )
            entry["result"] = {"ticket_id": cid, "force_new": force_new}
    elif action == "http_get":
        entry["result"] = http_tool.http_get(args.get("url"))
    elif action == "respond":
        entry["result"] = {"delivered_text": args.get("text")}
    else:
        entry["result"] = {"error": f"unknown action {action}"}

    return entry


def _ticket_id_from_step_entry(entry: Dict[str, Any]) -> Optional[int]:
    if entry.get("action") != "create_ticket":
        return None
    return (entry.get("result") or {}).get("ticket_id")


def _execute_plan_steps(
    plan: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Run plan steps; at most one new ticket is created per customer message."""
    trace: List[Dict[str, Any]] = []
    active_ticket_id: Optional[int] = None

    for step in plan:
        entry = _run_plan_step(step, metadata, active_ticket_id=active_ticket_id)
        trace.append(entry)
        tid = _ticket_id_from_step_entry(entry)
        if tid is not None and active_ticket_id is None:
            active_ticket_id = tid

    return trace


def _synthesis_prompt(
    user_message: str,
    trace: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None,
) -> str:
    customer_name = (metadata or {}).get("customer_name") or "there"
    context_block = _format_trace_context(trace)
    return f"""
{SUPPORT_PERSONA}

The customer ({customer_name}) wrote:
\"\"\"{user_message}\"\"\"

Use the internal notes below to answer them. Reply in plain text as if you are typing in live chat.
Start with the helpful answer — not a summary of what happened behind the scenes.
If a support ticket was created, you MUST tell the customer the ticket number (e.g. "Your ticket is #42").

Internal notes (for your eyes only — do not reference these labels):
{context_block}
"""


def execute_plan(
    plan: List[Dict[str, Any]],
    user_message: str,
    metadata: Optional[Dict[str, Any]] = None,
):
    trace = []
    final_text = None
    for step in plan:
        if step.get("action") == "respond":
            final_text = step.get("args", {}).get("text")

    trace = _execute_plan_steps(plan, metadata)

    if not final_text:
        final_text = _generate_text(_synthesis_prompt(user_message, trace, metadata))
        trace.append({"action": "synthesize_reply", "result": final_text})

    final_text = _ensure_ticket_ids_in_reply(final_text, trace)
    return {"final_text": final_text, "trace": trace}


def _enrich_metadata(user_message: str, metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    meta = dict(metadata or {})
    meta["force_new_ticket"] = _user_requests_new_ticket(user_message)
    return meta


def handle_user_message(user_message: str, metadata: Dict[str, Any] = None):
    meta = _enrich_metadata(user_message, metadata)
    planner_out = call_planner(user_message, meta)
    plan = planner_out.get("plan", [])
    return execute_plan(plan, user_message, meta)


def handle_user_message_stream(
    user_message: str, metadata: Optional[Dict[str, Any]] = None
) -> Iterator[Dict[str, Any]]:
    """Yield SSE-friendly event dicts: status, token, done, error."""
    meta = _enrich_metadata(user_message, metadata)
    yield {"event": "status", "message": "Planning your request…"}

    try:
        planner_out = call_planner(user_message, meta)
    except Exception as exc:
        yield {"event": "error", "message": str(exc)}
        return

    plan = planner_out.get("plan", [])
    final_text = None
    for step in plan:
        if step.get("action") == "respond":
            final_text = step.get("args", {}).get("text")

    trace: List[Dict[str, Any]] = []
    active_ticket_id: Optional[int] = None
    for step in plan:
        action = step.get("action")
        yield {"event": "status", "message": _status_message_for_action(action)}
        entry = _run_plan_step(step, meta, active_ticket_id=active_ticket_id)
        trace.append(entry)
        tid = _ticket_id_from_step_entry(entry)
        if tid is not None and active_ticket_id is None:
            active_ticket_id = tid

    if final_text:
        final_text = _ensure_ticket_ids_in_reply(final_text, trace)
        yield {"event": "token", "content": final_text}
        yield {"event": "done", "reply": final_text, "trace": trace}
        return

    yield {"event": "status", "message": "Composing your reply…"}
    prompt = _synthesis_prompt(user_message, trace, meta)
    parts = []

    try:
        for chunk in _generate_text_stream(prompt):
            parts.append(chunk)
            yield {"event": "token", "content": chunk}
        final_text = _ensure_ticket_ids_in_reply("".join(parts), trace)
        trace.append({"action": "synthesize_reply", "result": final_text})
        yield {"event": "done", "reply": final_text, "trace": trace}
    except Exception as exc:
        yield {"event": "error", "message": str(exc)}
