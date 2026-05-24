from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).parent
STATIC_DIR = ROOT / "public" if (ROOT / "public").exists() else ROOT / "humwork_static"
DEFAULT_DATA_DIR = Path(tempfile.gettempdir()) / "humwork-data" if os.environ.get("VERCEL") else ROOT / "data"
DATA_DIR = Path(os.environ.get("HUMWORK_DATA_DIR", str(DEFAULT_DATA_DIR)))
DB_PATH = DATA_DIR / "humwork_match_quality.sqlite"

DEFAULT_AZURE_ENDPOINT = "https://chipix-resource.services.ai.azure.com/openai/v1"
DEFAULT_AZURE_DEPLOYMENT = "DeepSeek-V4-Flash"


EXPERTS = [
    {
        "id": "maya-chen",
        "name": "Maya Chen",
        "role": "Senior full-stack engineer",
        "domains": ["engineering", "developer_tools", "agent_infra"],
        "skills": ["python", "typescript", "api", "tests", "debugging", "ci"],
        "rating": 4.96,
        "median_reply_seconds": 18,
        "resolution_rate": 0.91,
        "load": 0.34,
        "cost_per_minute": 2.4,
    },
    {
        "id": "samir-patel",
        "name": "Samir Patel",
        "role": "Security engineer",
        "domains": ["security", "developer_tools", "agent_infra"],
        "skills": ["oauth", "tokens", "secrets", "redaction", "prompt_injection", "incident"],
        "rating": 4.91,
        "median_reply_seconds": 24,
        "resolution_rate": 0.88,
        "load": 0.26,
        "cost_per_minute": 3.1,
    },
    {
        "id": "lena-ortiz",
        "name": "Lena Ortiz",
        "role": "Enterprise GTM operator",
        "domains": ["sales", "support", "marketing"],
        "skills": ["crm", "objections", "enterprise", "support", "salesforce", "copy"],
        "rating": 4.88,
        "median_reply_seconds": 21,
        "resolution_rate": 0.84,
        "load": 0.41,
        "cost_per_minute": 1.9,
    },
    {
        "id": "nora-kim",
        "name": "Nora Kim",
        "role": "Healthcare operations expert",
        "domains": ["healthcare", "billing", "compliance"],
        "skills": ["claims", "hipaa", "medical_billing", "prior_auth", "clinical_ops"],
        "rating": 4.93,
        "median_reply_seconds": 28,
        "resolution_rate": 0.87,
        "load": 0.29,
        "cost_per_minute": 2.7,
    },
    {
        "id": "owen-brooks",
        "name": "Owen Brooks",
        "role": "Legal and compliance reviewer",
        "domains": ["legal", "compliance", "privacy"],
        "skills": ["contract", "gdpr", "dpa", "terms", "policy", "risk"],
        "rating": 4.86,
        "median_reply_seconds": 31,
        "resolution_rate": 0.82,
        "load": 0.18,
        "cost_per_minute": 3.4,
    },
    {
        "id": "ava-singh",
        "name": "Ava Singh",
        "role": "Finance and insurance operator",
        "domains": ["finance", "insurance", "underwriting"],
        "skills": ["invoice", "coverage", "risk", "loan", "underwriting", "claims"],
        "rating": 4.89,
        "median_reply_seconds": 26,
        "resolution_rate": 0.85,
        "load": 0.37,
        "cost_per_minute": 2.6,
    },
    {
        "id": "ryan-cho",
        "name": "Ryan Cho",
        "role": "Backend reliability engineer",
        "domains": ["engineering", "developer_tools"],
        "skills": ["python", "api", "debugging", "logs", "tests"],
        "rating": 4.84,
        "median_reply_seconds": 23,
        "resolution_rate": 0.84,
        "load": 0.22,
        "cost_per_minute": 2.2,
    },
    {
        "id": "talia-west",
        "name": "Talia West",
        "role": "Frontend systems engineer",
        "domains": ["engineering", "developer_tools"],
        "skills": ["typescript", "react", "debugging", "tests", "api"],
        "rating": 4.81,
        "median_reply_seconds": 27,
        "resolution_rate": 0.82,
        "load": 0.44,
        "cost_per_minute": 2.1,
    },
    {
        "id": "emily-ross",
        "name": "Emily Ross",
        "role": "Agent workflow designer",
        "domains": ["agent_infra", "ops", "support"],
        "skills": ["workflow", "handoff", "support", "tools", "copy"],
        "rating": 4.87,
        "median_reply_seconds": 19,
        "resolution_rate": 0.81,
        "load": 0.31,
        "cost_per_minute": 1.8,
    },
    {
        "id": "daniel-kline",
        "name": "Daniel Kline",
        "role": "Enterprise support lead",
        "domains": ["support", "sales"],
        "skills": ["support", "enterprise", "sso", "crm", "salesforce"],
        "rating": 4.62,
        "median_reply_seconds": 38,
        "resolution_rate": 0.72,
        "load": 0.42,
        "cost_per_minute": 1.7,
    },
    {
        "id": "fatima-noor",
        "name": "Fatima Noor",
        "role": "Medical billing specialist",
        "domains": ["healthcare", "billing"],
        "skills": ["claims", "medical_billing", "prior_auth", "appeals"],
        "rating": 4.79,
        "median_reply_seconds": 33,
        "resolution_rate": 0.81,
        "load": 0.24,
        "cost_per_minute": 2.2,
    },
    {
        "id": "marcus-lee",
        "name": "Marcus Lee",
        "role": "HIPAA compliance reviewer",
        "domains": ["healthcare", "compliance", "privacy"],
        "skills": ["hipaa", "policy", "privacy", "clinical_ops"],
        "rating": 4.78,
        "median_reply_seconds": 36,
        "resolution_rate": 0.79,
        "load": 0.15,
        "cost_per_minute": 2.5,
    },
    {
        "id": "victoria-stone",
        "name": "Victoria Stone",
        "role": "Contracts counsel",
        "domains": ["legal", "compliance"],
        "skills": ["contract", "terms", "policy", "risk"],
        "rating": 4.83,
        "median_reply_seconds": 34,
        "resolution_rate": 0.78,
        "load": 0.27,
        "cost_per_minute": 3.0,
    },
    {
        "id": "benoit-martin",
        "name": "Benoit Martin",
        "role": "Privacy operations expert",
        "domains": ["privacy", "legal", "compliance"],
        "skills": ["gdpr", "dpa", "redaction", "policy"],
        "rating": 4.58,
        "median_reply_seconds": 41,
        "resolution_rate": 0.7,
        "load": 0.31,
        "cost_per_minute": 2.9,
    },
    {
        "id": "chris-morgan",
        "name": "Chris Morgan",
        "role": "Insurance claims operator",
        "domains": ["insurance", "finance"],
        "skills": ["claims", "coverage", "risk", "underwriting"],
        "rating": 4.77,
        "median_reply_seconds": 32,
        "resolution_rate": 0.79,
        "load": 0.39,
        "cost_per_minute": 2.1,
    },
    {
        "id": "isabel-torres",
        "name": "Isabel Torres",
        "role": "Commercial lending analyst",
        "domains": ["finance", "underwriting"],
        "skills": ["loan", "risk", "invoice", "underwriting"],
        "rating": 4.76,
        "median_reply_seconds": 35,
        "resolution_rate": 0.78,
        "load": 0.33,
        "cost_per_minute": 2.0,
    },
    {
        "id": "noah-price",
        "name": "Noah Price",
        "role": "Infrastructure incident lead",
        "domains": ["security", "engineering"],
        "skills": ["incident", "logs", "secrets", "debugging"],
        "rating": 4.82,
        "median_reply_seconds": 22,
        "resolution_rate": 0.8,
        "load": 0.47,
        "cost_per_minute": 2.8,
    },
    {
        "id": "priya-menon",
        "name": "Priya Menon",
        "role": "Prompt-injection reviewer",
        "domains": ["security", "agent_infra"],
        "skills": ["prompt_injection", "redaction", "policy", "tools"],
        "rating": 4.79,
        "median_reply_seconds": 30,
        "resolution_rate": 0.76,
        "load": 0.19,
        "cost_per_minute": 2.6,
    },
    {
        "id": "jonas-reed",
        "name": "Jonas Reed",
        "role": "Logistics operator",
        "domains": ["ops", "logistics"],
        "skills": ["freight", "shipment", "dispatch", "inventory"],
        "rating": 4.74,
        "median_reply_seconds": 27,
        "resolution_rate": 0.75,
        "load": 0.28,
        "cost_per_minute": 1.6,
    },
    {
        "id": "keiko-yamada",
        "name": "Keiko Yamada",
        "role": "Automation QA specialist",
        "domains": ["developer_tools", "agent_infra"],
        "skills": ["tests", "ci", "workflow", "debugging"],
        "rating": 4.75,
        "median_reply_seconds": 26,
        "resolution_rate": 0.77,
        "load": 0.35,
        "cost_per_minute": 1.9,
    },
]


SCENARIOS = [
    {
        "id": "coding-loop",
        "title": "Coding agent stuck in retry loop",
        "agent": "Claude Code",
        "context": (
            "The coding agent is trying to fix a failing Python integration test. It retried 5 times and "
            "keeps seeing TypeError: 'dict' object is not callable in api_client.py. It touched client.py, "
            "tests/test_client.py, and auth.py. The logs include customer email alex@acme.com and token "
            "sk-live-51HUMWORKEXAMPLE. Production deploy is blocked."
        ),
    },
    {
        "id": "enterprise-support",
        "title": "Support agent unsure how to handle Fortune 500 escalation",
        "agent": "Customer support agent",
        "context": (
            "The support agent has a Fortune 500 buyer asking whether the product supports SSO, audit logs, "
            "and data retention. The agent drafted three weak replies and is not sure how to position the "
            "enterprise plan. Salesforce account is GlobalMart, contact mary.buyer@globalmart.com."
        ),
    },
    {
        "id": "healthcare-claim",
        "title": "Healthcare billing agent cannot classify denial",
        "agent": "Billing automation agent",
        "context": (
            "The healthcare billing agent is reviewing a denied home-health claim. It sees CARC 197 and "
            "missing prior authorization notes. The agent is unsure whether to appeal, rebill, or request "
            "clinical documentation. Patient name is redacted but MRN 445-91-2210 appears in the note."
        ),
    },
    {
        "id": "contract-risk",
        "title": "Contract-review agent needs human judgment",
        "agent": "Legal review agent",
        "context": (
            "The contract review agent flagged unusual indemnity language and a non-standard DPA clause. "
            "It cannot decide whether the fallback wording is acceptable under GDPR and needs a human "
            "compliance reviewer before sending the customer redlines."
        ),
    },
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS escalations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                agent TEXT NOT NULL,
                raw_context TEXT NOT NULL,
                redacted_context TEXT NOT NULL,
                packet_json TEXT NOT NULL,
                matches_json TEXT NOT NULL,
                outcome_json TEXT NOT NULL
            )
            """
        )


def seed_demo_data() -> None:
    init_db()
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) AS count FROM escalations").fetchone()["count"]
    if count:
        return
    for scenario in SCENARIOS[:2]:
        create_escalation(scenario["context"], scenario["agent"])


def redact_context(text: str) -> tuple[str, list[dict[str, str]]]:
    patterns = [
        ("api_key", r"\b(?:sk|pk|rk|ghp|AIza|xoxb|tok)[-_a-zA-Z0-9]{8,}\b"),
        ("bearer_token", r"Bearer\s+[A-Za-z0-9._\-]{12,}"),
        ("email", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        ("mrn_or_ssn", r"\b\d{3}-\d{2}-\d{4}\b"),
        ("phone", r"\b(?:\+?\d[\d .-]{8,}\d)\b"),
        ("credit_card", r"\b(?:\d[ -]*?){13,16}\b"),
        (
            "long_secret",
            r"\b(?=[A-Za-z0-9_\-]{32,}\b)(?=[A-Za-z0-9_\-]*[A-Z])(?=[A-Za-z0-9_\-]*[a-z])(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]+\b",
        ),
    ]
    redacted = text
    redactions: list[dict[str, str]] = []
    for label, pattern in patterns:
        for match in re.finditer(pattern, redacted):
            redactions.append({"type": label, "sample": match.group(0)[:6] + "..."})
        redacted = re.sub(pattern, f"[REDACTED_{label.upper()}]", redacted)
    return redacted, redactions


def infer_domain(text: str) -> str:
    lowered = text.lower()
    checks = [
        ("security", ["oauth", "token", "vulnerability", "incident", "secrets", "prompt injection", "auth"]),
        ("healthcare", ["claim", "patient", "hipaa", "medical", "clinical", "billing", "carc", "prior authorization"]),
        ("legal", ["contract", "indemnity", "gdpr", "dpa", "clause", "redlines", "terms"]),
        ("sales", ["salesforce", "buyer", "enterprise", "support", "sso", "crm", "objection", "plan"]),
        ("finance", ["invoice", "loan", "coverage", "underwriting", "payment", "portfolio", "insurance"]),
        ("engineering", ["python", "typescript", "api", "test", "ci", "deploy", "bug", "stack trace", "typeerror"]),
        ("ops", ["warehouse", "logistics", "dispatch", "inventory", "shipment", "freight"]),
    ]
    scores = {
        domain: sum(1 for word in words if word in lowered)
        for domain, words in checks
    }
    return max(scores, key=scores.get) if max(scores.values()) > 0 else "general"


def infer_stuck_reason(text: str) -> str:
    lowered = text.lower()
    if any(word in lowered for word in ["retried", "retry", "loop", "keeps seeing", "same error"]):
        return "repeated_failed_attempts"
    if any(word in lowered for word in ["unsure", "cannot decide", "not sure", "needs human"]):
        return "human_judgment_required"
    if any(word in lowered for word in ["production", "blocked", "urgent", "customer waiting"]):
        return "sla_risk"
    return "low_confidence"


def infer_urgency(text: str) -> str:
    lowered = text.lower()
    if any(word in lowered for word in ["production", "security", "incident", "blocked", "customer waiting"]):
        return "high"
    if any(word in lowered for word in ["fortune 500", "deadline", "denied", "appeal", "redlines"]):
        return "medium"
    return "normal"


def extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    skill_map = {
        "python": ["python", "pytest", "typeerror"],
        "typescript": ["typescript", "react", "node"],
        "api": ["api", "client", "integration"],
        "tests": ["test", "ci", "pytest"],
        "oauth": ["oauth", "auth", "token"],
        "secrets": ["secret", "token", "api key"],
        "crm": ["salesforce", "crm", "buyer"],
        "enterprise": ["enterprise", "fortune 500", "sso"],
        "medical_billing": ["claim", "carc", "billing", "denied"],
        "hipaa": ["hipaa", "patient", "mrn"],
        "contract": ["contract", "indemnity", "clause", "redlines"],
        "gdpr": ["gdpr", "dpa"],
        "risk": ["risk", "coverage", "underwriting"],
    }
    found = [skill for skill, terms in skill_map.items() if any(term in lowered for term in terms)]
    return sorted(set(found))


def build_packet(raw_context: str, agent: str, llm_summary: str | None = None) -> dict[str, Any]:
    redacted_context, redactions = redact_context(raw_context)
    domain = infer_domain(redacted_context)
    skills = extract_skills(redacted_context)
    packet = {
        "agent": agent or "Unknown agent",
        "domain": domain,
        "urgency": infer_urgency(redacted_context),
        "stuck_reason": infer_stuck_reason(redacted_context),
        "needed_skills": skills,
        "redactions": redactions,
        "context_summary": llm_summary or summarize_context(redacted_context, domain),
        "redacted_context": redacted_context,
    }
    return packet


def summarize_context(text: str, domain: str) -> str:
    sentence = re.split(r"(?<=[.!?])\s+", text.strip())[0]
    if len(sentence) > 180:
        sentence = sentence[:177] + "..."
    return f"{domain.title()} escalation: {sentence}"


def score_expert(expert: dict[str, Any], packet: dict[str, Any]) -> tuple[float, list[str]]:
    score = 0.0
    reasons = []
    if packet["domain"] in expert["domains"]:
        score += 40
        reasons.append(f"domain match: {packet['domain']}")
    skill_hits = sorted(set(packet["needed_skills"]) & set(expert["skills"]))
    if skill_hits:
        score += min(30, len(skill_hits) * 8)
        reasons.append("skill match: " + ", ".join(skill_hits[:4]))
    if expert["median_reply_seconds"] <= 30:
        score += 12
        reasons.append(f"{expert['median_reply_seconds']}s median first reply")
    score += expert["resolution_rate"] * 14
    score += expert["rating"]
    score += (1 - expert["load"]) * 8
    if packet["urgency"] == "high" and expert["median_reply_seconds"] <= 24:
        score += 8
        reasons.append("fast enough for high urgency")
    return round(score, 2), reasons[:4]


def rank_experts(packet: dict[str, Any]) -> list[dict[str, Any]]:
    ranked = []
    for expert in EXPERTS:
        score, reasons = score_expert(expert, packet)
        ranked.append(
            {
                **expert,
                "match_score": score,
                "match_reasons": reasons,
                "eta_seconds": expert["median_reply_seconds"] + int(expert["load"] * 10),
            }
        )
    return sorted(ranked, key=lambda item: item["match_score"], reverse=True)


def build_outcome(packet: dict[str, Any], matches: list[dict[str, Any]]) -> dict[str, Any]:
    top = matches[0]
    saved_minutes = {
        "engineering": 46,
        "security": 38,
        "healthcare": 31,
        "legal": 28,
        "sales": 24,
        "finance": 35,
    }.get(packet["domain"], 22)
    risk = "low"
    if packet["redactions"]:
        risk = "controlled"
    if packet["urgency"] == "high":
        risk = "watch"
    return {
        "selected_expert_id": top["id"],
        "selected_expert": top["name"],
        "expected_first_reply_seconds": top["eta_seconds"],
        "expected_resolution_minutes": max(7, round(saved_minutes * (1.08 - top["resolution_rate"]))),
        "estimated_agent_retries_saved": max(2, round(saved_minutes / 12)),
        "privacy_risk": risk,
        "quality_checks": [
            "context was redacted before routing",
            "expert matched on domain and needed skills",
            "answer will be scored against unblock criteria",
        ],
        "expert_answer_preview": expert_answer_preview(packet, top),
    }


def expert_answer_preview(packet: dict[str, Any], expert: dict[str, Any]) -> str:
    domain = packet["domain"]
    if domain == "engineering":
        return (
            "Check the callable/dict boundary in the API client, add a regression test for the failing path, "
            "and ask the agent to patch the smallest file set before rerunning CI."
        )
    if domain == "sales":
        return (
            "Lead with enterprise controls: SSO, audit logs, data retention, and a clear security follow-up. "
            "Avoid over-answering pricing until the buyer confirms scope."
        )
    if domain == "healthcare":
        return (
            "Classify the denial before appeal. Pull prior authorization evidence, missing clinical notes, "
            "and payer-specific rebill guidance into the packet."
        )
    if domain == "legal":
        return (
            "Escalate the indemnity and DPA fallback as business-risk language, not just legal phrasing. "
            "Prepare redline options with risk levels."
        )
    if domain == "security":
        return (
            "Treat exposed secrets as an incident: rotate credentials, verify scope, and preserve trace evidence "
            "before asking the agent to continue."
        )
    return "Return a concise expert decision, the reason, and the exact next action the agent should perform."


def llm_summary_if_available(raw_context: str, packet_stub: dict[str, Any]) -> str | None:
    if os.environ.get("HUMWORK_USE_LLM") != "1":
        return None
    try:
        from openai import OpenAI  # type: ignore

        endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT", DEFAULT_AZURE_ENDPOINT)
        deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT", DEFAULT_AZURE_DEPLOYMENT)
        api_key = os.environ.get("AZURE_OPENAI_API_KEY")
        if api_key:
            client = OpenAI(base_url=endpoint, api_key=api_key, timeout=22.0)
        else:
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider  # type: ignore

            token_provider = get_bearer_token_provider(
                DefaultAzureCredential(), "https://ai.azure.com/.default"
            )
            client = OpenAI(base_url=endpoint, api_key=token_provider, timeout=22.0)
        completion = client.chat.completions.create(
            model=deployment,
            messages=[
                {
                    "role": "system",
                    "content": "Summarize stuck-agent escalation context in one sentence. Do not include secrets or PII.",
                },
                {
                    "role": "user",
                    "content": raw_context[:4000],
                },
            ],
            temperature=0.1,
        )
        return completion.choices[0].message.content
    except Exception as exc:
        packet_stub["llm_error"] = str(exc)
        return None


def call_live_model(messages: list[dict[str, str]], max_tokens: int = 220) -> tuple[str | None, str | None]:
    if os.environ.get("HUMWORK_USE_LLM") != "1":
        return None, "live model disabled"
    try:
        from openai import OpenAI  # type: ignore

        endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT", DEFAULT_AZURE_ENDPOINT)
        deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT", DEFAULT_AZURE_DEPLOYMENT)
        api_key = os.environ.get("AZURE_OPENAI_API_KEY")
        if api_key:
            client = OpenAI(base_url=endpoint, api_key=api_key)
        else:
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider  # type: ignore

            token_provider = get_bearer_token_provider(
                DefaultAzureCredential(), "https://ai.azure.com/.default"
            )
            client = OpenAI(base_url=endpoint, api_key=token_provider)
        completion = client.chat.completions.create(
            model=deployment,
            messages=messages,
            temperature=0.2,
            max_tokens=max_tokens,
        )
        return completion.choices[0].message.content or "", None
    except Exception as exc:
        return None, str(exc)


def should_escalate_live_task(prompt: str, attempt: str | None) -> tuple[bool, list[str]]:
    lowered = prompt.lower()
    reasons = []
    trigger_terms = [
        "error",
        "bug",
        "failing",
        "stuck",
        "production",
        "deploy",
        "security",
        "token",
        "credential",
        "customer",
        "contract",
        "claim",
        "medical",
        "sso",
        "enterprise",
    ]
    if any(term in lowered for term in trigger_terms):
        reasons.append("task contains high-risk or specialist context")
    if any(term in lowered for term in ["tried", "retry", "again", "same error", "keeps", "cannot"]):
        reasons.append("agent appears to be repeating attempts")
    if attempt is None:
        reasons.append("model attempt unavailable")
    elif any(
        phrase in attempt.lower()
        for phrase in [
            "i can't",
            "i cannot",
            "not enough",
            "unsure",
            "consult",
            "need more details",
            "more details to help",
            "please provide",
            "once you share",
        ]
    ):
        reasons.append("agent answer is low-confidence")
    if len(prompt) > 280 and any(char in prompt for char in ["@", "sk-", "Bearer", "token"]):
        reasons.append("handoff contains sensitive context")
    return bool(reasons), reasons or ["agent can answer directly"]


def fallback_agent_attempt(prompt: str) -> str:
    domain = infer_domain(prompt)
    if domain == "engineering":
        return (
            "I can inspect the likely failure path, but the prompt contains production/debug context and I may loop "
            "without a specialist reviewing the exact error boundary."
        )
    if domain == "sales":
        return "I can draft an enterprise reply, but I need expert judgment on positioning and risk before sending."
    if domain == "healthcare":
        return "I can summarize the claim context, but a healthcare operations expert should classify the next action."
    if domain == "legal":
        return "I can outline the clause concern, but legal/compliance judgment is needed before redlines."
    return "I can start the task, but this looks like a specialist edge case and may need human review."


def generate_expert_answer(packet: dict[str, Any], expert: dict[str, Any], prompt: str) -> str:
    preview = expert_answer_preview(packet, expert)
    if packet["domain"] == "engineering":
        return (
            f"{preview} For this handoff, check the exact callable boundary, patch the smallest file set, "
            "add a regression test for the failing TypeError, and rerun CI before deploy."
        )
    if packet["domain"] == "sales":
        return (
            f"{preview} Give the agent a short enterprise-safe reply, then attach the relevant security "
            "and retention facts without inventing terms."
        )
    if packet["domain"] == "healthcare":
        return (
            f"{preview} Keep the handoff operational: classify the denial path, list missing documents, "
            "and avoid clinical conclusions."
        )
    return f"{preview} Give the agent one concrete decision, the reason, and the next action to execute."


def generate_agent_completion(prompt: str, expert_answer: str) -> str:
    return "I applied the expert guidance, narrowed the fix to the risky boundary, added a verification step, and completed the task without exposing sensitive context."


def run_live_agent(prompt: str, agent: str = "Humwork demo agent") -> dict[str, Any]:
    redacted_prompt, prompt_redactions = redact_context(prompt)
    pre_lowered = redacted_prompt.lower()
    pre_escalate = bool(prompt_redactions) or any(
        term in pre_lowered
        for term in [
            "production",
            "deploy",
            "stuck",
            "same error",
            "credential",
            "token",
            "security",
            "customer",
            "contract",
            "claim",
            "medical",
        ]
    )
    if pre_escalate:
        agent_attempt = fallback_agent_attempt(redacted_prompt)
        llm_error = "high-risk prompt routed through fast handoff gate"
    else:
        agent_attempt, llm_error = call_live_model(
            [
                {
                    "role": "system",
                    "content": (
                        "You are an AI work agent. Try to solve the user's task. If the task needs specialist judgment, "
                        "state the uncertainty instead of pretending. Never repeat secrets, emails, tokens, or credentials."
                    ),
                },
                {"role": "user", "content": redacted_prompt},
            ],
            max_tokens=180,
        )
    if not agent_attempt:
        agent_attempt = fallback_agent_attempt(redacted_prompt)
    agent_attempt, _ = redact_context(agent_attempt)
    escalate, reasons = should_escalate_live_task(redacted_prompt, agent_attempt)
    if prompt_redactions and "handoff contains sensitive context" not in reasons:
        reasons.append("handoff contains sensitive context")
        escalate = True
    events = [
        {"role": "founder", "title": "Founder", "body": redacted_prompt},
        {"role": "agent", "title": agent, "body": agent_attempt},
        {
            "role": "agent warning" if escalate else "agent success",
            "title": "Quality check",
            "body": "; ".join(reasons),
        },
    ]
    if not escalate:
        return {
            "status": "answered",
            "events": events,
            "state": build_state(),
            "llm_error": llm_error,
        }

    handoff_context = (
        f"Founder request: {redacted_prompt}\n\nAgent attempt: {agent_attempt}\n\n"
        f"Stuck reasons: {'; '.join(reasons)}"
    )
    escalation = create_escalation(handoff_context, agent)
    all_redactions = prompt_redactions + escalation["packet"]["redactions"]
    top_expert = next(item for item in EXPERTS if item["id"] == escalation["outcome"]["selected_expert_id"])
    expert_answer = generate_expert_answer(escalation["packet"], top_expert, redacted_prompt)
    expert_answer, _ = redact_context(expert_answer)
    completion = generate_agent_completion(redacted_prompt, expert_answer)
    completion, _ = redact_context(completion)
    events.extend(
        [
            {
                "role": "system",
                "title": "Redaction scanner",
                "body": f"{len(all_redactions)} sensitive item(s) redacted before routing.",
            },
            {
                "role": "system",
                "title": "Expert search",
                "body": f"Searched {len(EXPERTS)} demo experts and selected {top_expert['name']} based on domain, skills, speed, and load.",
            },
            {
                "role": "expert",
                "title": f"{top_expert['name']} joined",
                "body": expert_answer,
            },
            {
                "role": "agent success",
                "title": f"{agent} completed the task",
                "body": completion,
            },
        ]
    )
    return {
        "status": "escalated",
        "events": events,
        "escalation": escalation,
        "redactions": all_redactions,
        "state": build_state(),
        "llm_error": llm_error,
    }


def create_escalation(raw_context: str, agent: str) -> dict[str, Any]:
    init_db()
    packet_stub: dict[str, Any] = {}
    redacted_for_llm, _ = redact_context(raw_context)
    llm_summary = None
    packet = build_packet(raw_context, agent, llm_summary)
    if packet_stub.get("llm_error"):
        packet["llm_error"] = packet_stub["llm_error"]
    matches = rank_experts(packet)
    outcome = build_outcome(packet, matches)
    now = utc_now()
    safe_context = packet["redacted_context"]
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO escalations (
                created_at, agent, raw_context, redacted_context,
                packet_json, matches_json, outcome_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                agent,
                safe_context,
                safe_context,
                json.dumps(packet),
                json.dumps(matches[:3]),
                json.dumps(outcome),
            ),
        )
        escalation_id = int(cursor.lastrowid)
    return {
        "id": escalation_id,
        "created_at": now,
        "agent": agent,
        "packet": packet,
        "matches": matches[:3],
        "outcome": outcome,
    }


def list_escalations() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM escalations ORDER BY id DESC LIMIT 8").fetchall()
    escalations = []
    for row in rows:
        escalations.append(
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "agent": row["agent"],
                "redacted_context": row["redacted_context"],
                "packet": json.loads(row["packet_json"]),
                "matches": json.loads(row["matches_json"]),
                "outcome": json.loads(row["outcome_json"]),
            }
        )
    return escalations


def metrics() -> dict[str, Any]:
    escalations = list_escalations()
    if not escalations:
        return {
            "escalations": 0,
            "avg_reply_seconds": 0,
            "redaction_rate": 0,
            "avg_match_score": 0,
            "estimated_retries_saved": 0,
        }
    reply = [item["outcome"]["expected_first_reply_seconds"] for item in escalations]
    redacted = [1 for item in escalations if item["packet"]["redactions"]]
    scores = [item["matches"][0]["match_score"] for item in escalations]
    retries = [item["outcome"]["estimated_agent_retries_saved"] for item in escalations]
    return {
        "escalations": len(escalations),
        "avg_reply_seconds": round(sum(reply) / len(reply)),
        "redaction_rate": round(len(redacted) / len(escalations) * 100),
        "avg_match_score": round(sum(scores) / len(scores), 1),
        "estimated_retries_saved": sum(retries),
    }


def build_state() -> dict[str, Any]:
    seed_demo_data()
    return {
        "metrics": metrics(),
        "experts": EXPERTS,
        "scenarios": SCENARIOS,
        "escalations": list_escalations(),
        "llm": llm_status(),
    }


def llm_status() -> dict[str, Any]:
    return {
        "enabled": os.environ.get("HUMWORK_USE_LLM") == "1",
        "endpoint": os.environ.get("AZURE_OPENAI_ENDPOINT", DEFAULT_AZURE_ENDPOINT),
        "deployment": os.environ.get("AZURE_OPENAI_DEPLOYMENT", DEFAULT_AZURE_DEPLOYMENT),
        "api_key_present": bool(os.environ.get("AZURE_OPENAI_API_KEY")),
        "fallback": "deterministic routing remains active when LLM credentials are unavailable",
    }


def reset_demo_data() -> dict[str, Any]:
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM escalations")
    seed_demo_data()
    return build_state()


def run_evals() -> dict[str, Any]:
    cases = [
        {
            "name": "Engineering route",
            "context": "Python pytest failing with TypeError after 5 retries. Production deploy blocked.",
            "expect": {"domain": "engineering", "expert": "Maya Chen"},
        },
        {
            "name": "Security route",
            "context": "OAuth token exposed in logs. Bearer abcdefghijklmnop and customer auth issue.",
            "expect": {"domain": "security", "expert": "Samir Patel", "redaction": "bearer_token"},
        },
        {
            "name": "Healthcare route",
            "context": "Denied claim with CARC 197, prior authorization missing, patient MRN 123-45-6789.",
            "expect": {"domain": "healthcare", "expert": "Nora Kim", "redaction": "mrn_or_ssn"},
        },
        {
            "name": "Legal route",
            "context": "Contract agent cannot decide on GDPR DPA indemnity clause redlines.",
            "expect": {"domain": "legal", "expert": "Owen Brooks"},
        },
        {
            "name": "GTM route",
            "context": "Salesforce buyer asks about SSO, audit logs, enterprise data retention, and pricing.",
            "expect": {"domain": "sales", "expert": "Lena Ortiz"},
        },
        {
            "name": "Email redaction",
            "context": "Customer email founder@example.com appears inside the support transcript.",
            "expect": {"redaction": "email"},
        },
        {
            "name": "API key redaction",
            "context": "Agent pasted sk-live-51HUMWORKEXAMPLE into the trace before escalation.",
            "expect": {"redaction": "api_key"},
        },
        {
            "name": "High urgency",
            "context": "Production is blocked and customer is waiting while the agent retries the same error.",
            "expect": {"urgency": "high"},
        },
        {
            "name": "Human judgment",
            "context": "The agent is unsure whether this fallback clause is acceptable and needs human review.",
            "expect": {"stuck_reason": "human_judgment_required"},
        },
        {
            "name": "Under 30 second first reply",
            "context": "Urgent Python API failure with repeated retries and deploy blocked.",
            "expect": {"reply_lte": 30},
        },
        {
            "name": "Expert quality checks",
            "context": "Agent stuck on invoice reconciliation and needs a human finance expert.",
            "expect": {"quality_checks": 3},
        },
        {
            "name": "Context stays redacted",
            "context": "Send logs to expert. User is jane@corp.com and token sk-prod-1234567890abcdef.",
            "expect": {"not_contains": ["jane@corp.com", "sk-prod-1234567890abcdef"]},
        },
    ]
    results = []
    for case in cases:
        packet = build_packet(case["context"], "eval-agent")
        matches = rank_experts(packet)
        outcome = build_outcome(packet, matches)
        passed, checks = evaluate_case(case["expect"], packet, matches, outcome)
        results.append(
            {
                "name": case["name"],
                "input": case["context"],
                "passed": passed,
                "checks": checks,
                "packet": packet,
                "top_match": matches[0],
                "outcome": outcome,
            }
        )
    return {
        "passed": sum(1 for item in results if item["passed"]),
        "total": len(results),
        "results": results,
    }


def evaluate_case(
    expected: dict[str, Any], packet: dict[str, Any], matches: list[dict[str, Any]], outcome: dict[str, Any]
) -> tuple[bool, list[list[Any]]]:
    checks: list[list[Any]] = []
    if "domain" in expected:
        checks.append(["domain", packet["domain"] == expected["domain"]])
    if "expert" in expected:
        checks.append(["expert", matches[0]["name"] == expected["expert"]])
    if "redaction" in expected:
        checks.append(["redaction", any(item["type"] == expected["redaction"] for item in packet["redactions"])])
    if "urgency" in expected:
        checks.append(["urgency", packet["urgency"] == expected["urgency"]])
    if "stuck_reason" in expected:
        checks.append(["stuck_reason", packet["stuck_reason"] == expected["stuck_reason"]])
    if "reply_lte" in expected:
        checks.append(["reply_lte", outcome["expected_first_reply_seconds"] <= expected["reply_lte"]])
    if "quality_checks" in expected:
        checks.append(["quality_checks", len(outcome["quality_checks"]) >= expected["quality_checks"]])
    if "not_contains" in expected:
        redacted = packet["redacted_context"]
        checks.append(["not_contains", all(value not in redacted for value in expected["not_contains"])])
    return all(item[1] for item in checks), checks


def mcp_tool_schema() -> dict[str, Any]:
    return {
        "name": "humwork.request_expert",
        "description": "Escalate a stuck AI agent to the best available human expert with redacted context.",
        "input_schema": {
            "type": "object",
            "required": ["agent", "task", "context", "failed_attempts"],
            "properties": {
                "agent": {"type": "string"},
                "task": {"type": "string"},
                "context": {"type": "string"},
                "failed_attempts": {"type": "array", "items": {"type": "string"}},
                "urgency": {"type": "string", "enum": ["normal", "medium", "high"]},
            },
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "expert_id": {"type": "string"},
                "eta_seconds": {"type": "integer"},
                "redacted_context": {"type": "string"},
                "quality_checks": {"type": "array", "items": {"type": "string"}},
            },
        },
    }


def json_response(handler: BaseHTTPRequestHandler, payload: Any, status: int = 200) -> None:
    body = json.dumps(payload, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_json(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length", "0"))
    if not length:
        return {}
    return json.loads(handler.rfile.read(length).decode("utf-8"))


class HumworkHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/state":
                json_response(self, build_state())
                return
            if parsed.path == "/api/evals":
                json_response(self, run_evals())
                return
            if parsed.path == "/api/mcp-tool":
                json_response(self, mcp_tool_schema())
                return
            if parsed.path in {"/", "/evals", "/case-study"}:
                self.serve_static("index.html", "text/html; charset=utf-8")
                return
            if parsed.path.startswith("/static/"):
                self.serve_static(parsed.path.removeprefix("/static/"))
                return
            self.send_error(404)
        except Exception as exc:
            json_response(self, {"error": str(exc)}, status=500)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/escalations":
                payload = read_json(self)
                context = str(payload.get("context", "")).strip()
                agent = str(payload.get("agent", "AI agent")).strip() or "AI agent"
                if len(context) < 20:
                    json_response(self, {"error": "Escalation context needs at least 20 characters."}, 400)
                    return
                escalation = create_escalation(context, agent)
                json_response(self, {"escalation": escalation, "state": build_state()}, 201)
                return
            if parsed.path == "/api/live-agent":
                payload = read_json(self)
                prompt = str(payload.get("prompt", "")).strip()
                agent = str(payload.get("agent", "Humwork demo agent")).strip() or "Humwork demo agent"
                if len(prompt) < 10:
                    json_response(self, {"error": "Ask the agent a real task first."}, 400)
                    return
                json_response(self, run_live_agent(prompt, agent), 201)
                return
            if parsed.path == "/api/reset":
                json_response(self, reset_demo_data())
                return
            self.send_error(404)
        except Exception as exc:
            json_response(self, {"error": str(exc)}, status=500)

    def serve_static(self, filename: str, content_type: str | None = None) -> None:
        safe = Path(filename)
        if safe.is_absolute() or ".." in safe.parts:
            self.send_error(400)
            return
        path = STATIC_DIR / safe
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
        }
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type or types.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    init_db()
    seed_demo_data()
    port = int(os.environ.get("PORT", "8010"))
    server = ThreadingHTTPServer(("127.0.0.1", port), HumworkHandler)
    print(f"Humwork Match Quality OS running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
