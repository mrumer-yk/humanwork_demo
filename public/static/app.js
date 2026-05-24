const state = {
  data: null,
};

const els = {
  form: document.querySelector("#chat-form"),
  modelStatus: document.querySelector("#model-status"),
  expertCountPill: document.querySelector("#expert-count-pill"),
  expertCountMetric: document.querySelector("#expert-count-metric"),
  runResultMetric: document.querySelector("#run-result-metric"),
  livePrompt: document.querySelector("#live-prompt"),
  send: document.querySelector("#send-live-agent"),
  clear: document.querySelector("#clear-chat"),
  sample: document.querySelector("#load-sample"),
  liveChat: document.querySelector("#live-chat"),
  handoffState: document.querySelector("#handoff-state"),
  stateDetail: document.querySelector("#state-detail"),
  runTimeline: document.querySelector("#run-timeline"),
  handoffRedactions: document.querySelector("#handoff-redactions"),
  expertSearch: document.querySelector("#expert-search"),
  selectedExpert: document.querySelector("#selected-expert"),
  expertPacket: document.querySelector("#expert-packet"),
  inputHint: document.querySelector("#input-hint"),
};

const samplePrompt = [
  "Production issue: our Python API deploy is blocked.",
  "The agent tried to fix the same TypeError 3 times but keeps failing.",
  "Error: TypeError: 'dict' object is not callable.",
  "Likely file: api_client.py line 42.",
  "Observation: the code may be doing payload(\"customer_id\") instead of payload[\"customer_id\"].",
  "Logs include customer email test-founder@example.com and fake credential sk-live-TEST1234567890abcdef.",
  "Please fix the issue safely. If the agent is not confident, escalate to the best expert.",
].join("\n");

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function redactLocal(text) {
  return text
    .replace(/\b(?:sk|pk|rk|ghp|AIza|xoxb|tok)[-_a-zA-Z0-9]{8,}\b/g, "[REDACTED_API_KEY]")
    .replace(/Bearer\s+[A-Za-z0-9._-]{12,}/g, "[REDACTED_BEARER_TOKEN]")
    .replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g, "[REDACTED_EMAIL]")
    .replace(/\b\d{3}-\d{2}-\d{4}\b/g, "[REDACTED_ID]")
    .replace(
      /\b(?=[A-Za-z0-9_-]{32,}\b)(?=[A-Za-z0-9_-]*[A-Z])(?=[A-Za-z0-9_-]*[a-z])(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]+\b/g,
      "[REDACTED_LONG_SECRET]",
    );
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "Request failed");
  }
  return payload;
}

function appendMessage(role, title, body) {
  const article = document.createElement("article");
  article.className = `chat-message ${role}`;
  article.innerHTML = `<strong>${escapeHtml(title)}</strong><p>${escapeHtml(body)}</p>`;
  els.liveChat.appendChild(article);
  els.liveChat.scrollTop = els.liveChat.scrollHeight;
  return article;
}

function updateMessageBody(node, body) {
  const paragraph = node?.querySelector("p");
  if (paragraph) {
    paragraph.textContent = body;
  }
}

function setStatus(title, detail) {
  els.handoffState.textContent = title;
  els.stateDetail.textContent = detail;
}

function setTimeline(activeStep = "") {
  const order = ["attempt", "quality", "redaction", "routing", "resolution"];
  const activeIndex = order.indexOf(activeStep);
  els.runTimeline.querySelectorAll("li").forEach((item) => {
    const itemIndex = order.indexOf(item.dataset.step);
    item.classList.toggle("active", item.dataset.step === activeStep);
    item.classList.toggle("done", activeIndex > itemIndex);
  });
}

function clearChat() {
  els.liveChat.innerHTML = "";
  appendMessage(
    "system",
    "Ready",
    "DeepSeek V4 is online. Privacy gate and expert routing are standing by.",
  );
  setStatus("Ready", "Agent attempt first. Expert handoff when confidence drops.");
  setTimeline("");
  els.runResultMetric.textContent = "Ready";
  els.handoffRedactions.innerHTML = `<span class="chip">waiting</span>`;
  els.expertSearch.innerHTML = `<p class="muted">20 experts available. No active search.</p>`;
  els.selectedExpert.className = "selected-expert muted";
  els.selectedExpert.textContent = "No handoff yet.";
  els.expertPacket.className = "expert-packet muted";
  els.expertPacket.textContent = "The redacted handoff packet appears here after escalation.";
}

function setBusy(isBusy) {
  els.send.disabled = isBusy;
  els.clear.disabled = isBusy;
  els.sample.disabled = isBusy;
  els.livePrompt.disabled = isBusy;
  els.send.textContent = isBusy ? "Agent working" : "Send";
}

function renderModelStatus(llm) {
  const live = Boolean(llm.enabled && llm.api_key_present);
  els.modelStatus.textContent = live ? `${llm.deployment} live` : "Deterministic fallback";
  els.modelStatus.classList.toggle("good", live);
}

function renderRedactions(redactions = []) {
  els.handoffRedactions.innerHTML = redactions.length
    ? redactions.map((item) => `<span class="chip red">${escapeHtml(item.type)}</span>`).join("")
    : `<span class="chip green">none found</span>`;
}

function renderSelectedExpert(matches = [], selectedId = "") {
  const selected = matches.find((expert) => expert.id === selectedId) || matches[0];
  if (!selected) {
    els.selectedExpert.className = "selected-expert muted";
    els.selectedExpert.textContent = "No human expert needed.";
    return;
  }
  els.selectedExpert.className = "selected-expert";
  els.selectedExpert.innerHTML = `
    <strong>${escapeHtml(selected.name)}</strong>
    <span>${escapeHtml(selected.role)}</span>
    <p>${Math.round(selected.median_reply_seconds)}s median reply - ${selected.match_score} match score</p>
  `;
}

function renderExpertSearch(matches = [], selectedId = "") {
  if (!matches.length) {
    els.expertSearch.innerHTML = `<p class="muted">The model answered directly. No expert search was needed.</p>`;
    return;
  }
  const count = state.data?.experts?.length || 20;
  els.expertSearch.innerHTML = `
    <div class="search-count">${count} experts searched</div>
    ${matches
      .map(
        (expert) => `
        <article class="candidate ${expert.id === selectedId ? "selected" : ""}">
          <div>
            <strong>${escapeHtml(expert.name)}</strong>
            <p>${escapeHtml(expert.role)}</p>
          </div>
          <span>${expert.match_score}</span>
        </article>
      `,
      )
      .join("")}
  `;
}

function renderExpertPacket(escalation = null, redactions = []) {
  if (!escalation) {
    els.expertPacket.className = "expert-packet muted";
    els.expertPacket.textContent = "No expert packet needed.";
    return;
  }
  const packet = escalation.packet;
  const outcome = escalation.outcome;
  const skills = packet.needed_skills?.length ? packet.needed_skills.join(", ") : "general review";
  const privacyResult = redactions.length
    ? redactions.map((item) => item.type).join(", ")
    : "none needed";
  els.expertPacket.className = "expert-packet";
  els.expertPacket.innerHTML = `
    <dl>
      <div>
        <dt>Expert mission</dt>
        <dd>${escapeHtml(outcome.expert_answer_preview)}</dd>
      </div>
      <div>
        <dt>Context shown</dt>
        <dd>${escapeHtml(packet.context_summary)}</dd>
      </div>
      <div>
        <dt>Routing facts</dt>
        <dd>${escapeHtml(packet.domain)} / ${escapeHtml(packet.urgency)} / ${escapeHtml(packet.stuck_reason)}</dd>
      </div>
      <div>
        <dt>Needed skills</dt>
        <dd>${escapeHtml(skills)}</dd>
      </div>
      <div>
        <dt>Privacy result</dt>
        <dd>${escapeHtml(privacyResult)}</dd>
      </div>
    </dl>
  `;
}

function updateStatusFromEvent(event, payload) {
  if (event.title === "Quality check" && payload.status === "escalated") {
    setTimeline("quality");
    setStatus("Escalating", "The quality gate found a reason to bring in a specialist.");
  } else if (event.title === "Quality check") {
    setTimeline("quality");
    setStatus("Answered", "The model completed the task without expert handoff.");
  } else if (event.title === "Redaction scanner") {
    setTimeline("redaction");
    setStatus("Redacting", "Sensitive context is removed before expert routing.");
  } else if (event.title === "Expert search") {
    setTimeline("routing");
    setStatus("Routing", "The app is ranking experts by domain, skill, speed, and load.");
  } else if (event.title.includes("joined")) {
    setTimeline("routing");
    setStatus("Expert joined", "The selected specialist is now helping the agent finish.");
  } else if (event.title.includes("completed")) {
    setTimeline("resolution");
    setStatus("Resolved", "The agent completed the task after the expert handoff.");
  }
}

async function renderAgentResult(payload, userMessage) {
  const founderEvent = payload.events?.find((event) => event.role === "founder");
  if (founderEvent) {
    updateMessageBody(userMessage, founderEvent.body);
  }

  for (const event of payload.events || []) {
    if (event.role === "founder") {
      continue;
    }
    updateStatusFromEvent(event, payload);
    appendMessage(event.role, event.title, event.body);
    await new Promise((resolve) => setTimeout(resolve, 220));
  }

  if (payload.state) {
    state.data = payload.state;
    els.expertCountPill.textContent = `${state.data.experts.length} experts`;
    els.expertCountMetric.textContent = state.data.experts.length;
    renderModelStatus(state.data.llm);
  }

  if (payload.escalation) {
    const redactions = payload.redactions || payload.escalation.packet.redactions;
    const selectedId = payload.escalation.outcome.selected_expert_id;
    renderRedactions(redactions);
    renderSelectedExpert(payload.escalation.matches, selectedId);
    renderExpertSearch(payload.escalation.matches, selectedId);
    renderExpertPacket(payload.escalation, redactions);
    els.runResultMetric.textContent = "Escalated";
    setTimeline("resolution");
    setStatus("Resolved", "The chat was handed to the best expert and completed.");
  } else {
    renderRedactions([]);
    renderSelectedExpert([]);
    renderExpertSearch([]);
    renderExpertPacket(null);
    els.runResultMetric.textContent = "Direct";
    setTimeline("resolution");
    setStatus("Answered", "The model answered directly.");
  }
}

async function askAgent(event) {
  event?.preventDefault();
  const prompt = els.livePrompt.value.trim();
  if (prompt.length < 10) {
    appendMessage("system warning", "Need a real task", "Type a task for the agent before sending.");
    return;
  }

  const rawPrompt = prompt;
  const redactedPrompt = redactLocal(prompt);
  els.livePrompt.value = "";
  setStatus("Agent attempting", "The agent is attempting the task before any handoff.");
  setTimeline("attempt");
  els.runResultMetric.textContent = "Running";
  els.handoffRedactions.innerHTML = `<span class="chip">scanning</span>`;
  els.expertSearch.innerHTML = `<p class="muted">Waiting for the quality gate...</p>`;
  els.selectedExpert.className = "selected-expert muted";
  els.selectedExpert.textContent = "No handoff yet.";
  els.expertPacket.className = "expert-packet muted";
  els.expertPacket.textContent = "Waiting for quality gate.";
  els.inputHint.textContent = "Running model attempt and privacy gate...";
  const userMessage = appendMessage("founder", "You", redactedPrompt);
  setBusy(true);

  try {
    const payload = await fetchJson("/api/live-agent", {
      method: "POST",
      body: JSON.stringify({ prompt: rawPrompt, agent: "Humwork live agent" }),
    });
    await renderAgentResult(payload, userMessage);
  } catch (error) {
    setStatus("Failed", "The request could not complete.");
    appendMessage("system warning", "Agent request failed", error.message);
  } finally {
    els.inputHint.textContent = "Privacy gate ready.";
    setBusy(false);
    els.livePrompt.focus();
  }
}

async function loadState() {
  state.data = await fetchJson("/api/state");
  els.expertCountPill.textContent = `${state.data.experts.length} experts`;
  els.expertCountMetric.textContent = state.data.experts.length;
  renderModelStatus(state.data.llm);
  clearChat();
}

els.form.addEventListener("submit", askAgent);
els.clear.addEventListener("click", () => {
  els.livePrompt.value = "";
  clearChat();
  els.livePrompt.focus();
});
els.sample.addEventListener("click", () => {
  els.livePrompt.value = samplePrompt;
  els.livePrompt.focus();
});
els.livePrompt.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
    askAgent(event);
  }
});

loadState().catch((error) => {
  els.modelStatus.textContent = "Server unavailable";
  appendMessage("system warning", "Startup failed", error.message);
});
