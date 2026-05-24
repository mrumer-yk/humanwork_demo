# Humwork Handoff Console

A working prototype for Humwork-style AI agent escalation.

This demo shows how an AI work agent can attempt a task, detect when it is stuck or handling sensitive context, redact private data, route the case to the best human expert, and let the agent finish with expert guidance.

It is not a clone of Humwork. It is a quality and safety layer for the hard operational problem behind Humwork: making human expert handoff fast, safe, measurable, and useful.

## Why I Built This

I studied Humwork's public positioning and focused on the part that seems hardest to scale: not just connecting an agent to a human, but knowing when the model is stuck, what context is safe to send, which expert should receive it, and whether the expert actually unblocked the agent.

The prototype is built around that workflow:

1. An AI agent receives a real work task.
2. A quality gate checks for risk, repeated failure, low confidence, or sensitive context.
3. A privacy layer redacts emails, API keys, bearer tokens, long credentials, IDs, phone numbers, and payment-like strings.
4. A routing engine ranks 20 demo experts by domain, skills, speed, load, rating, and resolution rate.
5. The selected expert joins with a compact handoff packet.
6. The agent completes the task without exposing raw secrets.

## What This Proves

- I understood the operational bottleneck: expert marketplaces need matching quality, not just chat.
- I avoided copying Humwork's product surface and instead built an internal layer Humwork could actually need.
- I can move from product research to working software quickly.
- I can build safety-aware workflows with redaction, evals, and measurable routing logic.
- I can package a prototype so a founder can open it, test it, and understand the value in under two minutes.

## Demo Flow

Open the app and click `Load test case`, then `Send`.

Expected behavior:

- The app redacts the fake email and fake API key.
- The quality gate escalates the stuck production issue.
- The routing engine searches 20 demo experts.
- The system selects an engineering expert, usually Maya Chen.
- The Expert Packet shows what the expert sees: redacted context, routing facts, needed skills, and mission.
- The agent completes the task after expert guidance.

## Product Screens

- **Handoff Console:** chat, run metrics, live state, and timeline.
- **Privacy Gate:** shows which sensitive fields were removed.
- **Expert Routing:** shows the selected expert and top matches.
- **Expert Packet:** shows the redacted context the expert receives.
- **System Design:** diagrams for privacy scanning and expert handoff.

## Architecture

```text
Founder task
  -> AI/agent attempt
  -> Quality gate
  -> Privacy redaction
  -> Expert ranking
  -> Redacted expert packet
  -> Expert answer
  -> Agent completion
```

## Tech Stack

- Frontend: static HTML, CSS, and JavaScript in `public/`
- Backend: Python HTTP server locally, with API handlers in `api/`
- Storage: SQLite locally
- AI adapter: OpenAI-compatible Azure endpoint
- Safety: deterministic redaction and eval harness
- Deployment: static frontend plus lightweight Python API

## Run Locally

```powershell
python humwork_server.py
```

Open:

```text
http://127.0.0.1:8010
```

## Optional AI Configuration

The high-risk demo path works without a model key because it uses the fast deterministic handoff gate. To enable live model attempts for lower-risk requests, set:

```powershell
$env:HUMWORK_USE_LLM='1'
$env:AZURE_OPENAI_ENDPOINT='https://your-endpoint/openai/v1'
$env:AZURE_OPENAI_DEPLOYMENT='your-deployment'
$env:AZURE_OPENAI_API_KEY='your-key'
```

Do not commit real API keys.

## Tests

Run:

```powershell
python -m unittest -v test_humwork.py
```

The eval endpoint is also available:

```text
/api/evals
```

The current eval suite checks:

- expert routing
- email and credential redaction
- long bare secret redaction
- high-urgency routing
- low-confidence response escalation
- safe context handling

## What I Can Do For Humwork

If I joined or worked with Humwork, I would want to help with:

- stuck-agent detection and escalation triggers
- expert matching quality
- redaction and privacy gates before handoff
- expert packet design
- evals for routing and safety
- fast founder-facing prototypes
- productized demo infrastructure
- turning ambiguous product ideas into working workflows

## Founder Note

I built this because Humwork's mission clicked with me. The demo is intentionally narrow: it solves one operational problem well instead of trying to recreate the whole product. My goal was to show taste, speed, product thinking, and the ability to build useful AI workflows with safety and reliability in mind.

Suggested outreach subject:

```text
Built a live agent-to-expert handoff prototype for Humwork
```

Suggested message:

```text
Hi Humwork team, I built a focused prototype around a problem I think matters a lot for you: when an AI work agent gets stuck, how do you safely package context, pick the right expert, and get the agent moving again?

The demo lets you run a stuck production task, redacts sensitive context before routing, searches 20 sandbox experts, creates an expert packet, and hands the thread to the best specialist. I built it as a quality layer, not a copy of Humwork.

I would love to help Humwork ship faster.
```
