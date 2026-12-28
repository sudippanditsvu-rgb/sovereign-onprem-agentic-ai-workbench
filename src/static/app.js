const API_BASE = window.location.origin.startsWith("http")
  ? window.location.origin
  : "http://127.0.0.1:8000";

function parseTaskId() {
  const raw = document.getElementById("gen-task-id").value.trim();
  if (!raw) return null;
  const num = Number(raw);
  return Number.isInteger(num) && num > 0 ? num : null;
}

async function copyText(elementId) {
  const text = document.getElementById(elementId).textContent || "";
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Fallback ignored in restricted local contexts
  }
}

async function postJson(path, payload) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail ? JSON.stringify(data.detail) : "Request failed");
  }
  return data;
}

async function checkHealth() {
  const el = document.getElementById("health-status");
  try {
    const res = await fetch(`${API_BASE}/health`);
    const data = await res.json();
    el.textContent = `Health: ${data.status} (${data.mode})`;
  } catch {
    el.textContent = "Health: Offline";
  }
}

async function checkLlmStatus() {
  const el = document.getElementById("llm-status");
  try {
    const res = await fetch(`${API_BASE}/llm/status`);
    const data = await res.json();
    el.textContent = `LLM: ${data.status}`;
  } catch {
    el.textContent = "LLM: Unavailable";
  }
}

function refreshStatuses() {
  checkHealth();
  checkLlmStatus();
}

async function loadTasks() {
  const res = await fetch(`${API_BASE}/tasks`);
  const data = await res.json();
  document.getElementById("tasks-output").textContent = JSON.stringify(data.tasks, null, 2);
}

async function loadAuditLogs() {
  const res = await fetch(`${API_BASE}/audit-logs`);
  const data = await res.json();
  document.getElementById("audit-output").textContent = JSON.stringify(data.audit_logs, null, 2);
}

async function runRoutePreview() {
  const errEl = document.getElementById("gen-error");
  const outEl = document.getElementById("gen-result");
  errEl.textContent = "";
  try {
    const data = await postJson("/route-preview", {
      prompt: document.getElementById("gen-prompt").value.trim(),
      base_url: document.getElementById("llm-base-url").value.trim(),
    });
    outEl.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    errEl.textContent = err.message;
  }
}

async function runGenerate() {
  const errEl = document.getElementById("gen-error");
  const outEl = document.getElementById("gen-result");
  errEl.textContent = "";
  try {
    const data = await postJson("/generate", {
      prompt: document.getElementById("gen-prompt").value.trim(),
      document_text: document.getElementById("gen-doc").value,
      task_id: parseTaskId(),
      base_url: document.getElementById("llm-base-url").value.trim(),
    });
    outEl.textContent = JSON.stringify(data, null, 2);
    await loadAuditLogs();
  } catch (err) {
    errEl.textContent = err.message;
  }
}

async function runAgentStep() {
  const errEl = document.getElementById("agent-error");
  const outEl = document.getElementById("agent-result");
  errEl.textContent = "";
  try {
    const data = await postJson("/agent/run", {
      goal: document.getElementById("agent-goal").value.trim(),
      filename: document.getElementById("agent-file").value.trim(),
      human_approved: document.getElementById("agent-approved").checked,
      task_id: parseTaskId(),
    });
    outEl.textContent = JSON.stringify(data, null, 2);
    await loadAuditLogs();
  } catch (err) {
    errEl.textContent = err.message;
  }
}

async function runDeliverable() {
  const errEl = document.getElementById("deliv-error");
  const outEl = document.getElementById("deliv-result");
  errEl.textContent = "";
  try {
    const data = await postJson("/deliverable", {
      filename: document.getElementById("deliv-file").value.trim(),
      content: document.getElementById("deliv-content").value,
      human_approved: document.getElementById("deliv-approved").checked,
      task_id: parseTaskId(),
    });
    outEl.textContent = JSON.stringify(data, null, 2);
    await loadAuditLogs();
  } catch (err) {
    errEl.textContent = err.message;
  }
}

document.getElementById("preflight-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("submit-btn");
  const errEl = document.getElementById("error-msg");
  const outEl = document.getElementById("preflight-result");

  btn.disabled = true;
  btn.textContent = "Running...";
  errEl.textContent = "";

  try {
    const data = await postJson("/preflight", {
      filename: document.getElementById("filename").value.trim(),
      prompt: document.getElementById("prompt").value.trim(),
      action_name: document.getElementById("action_name").value.trim(),
      human_approved: document.getElementById("human_approved").checked,
    });
    outEl.textContent = JSON.stringify(data, null, 2);
    await loadTasks();
    await loadAuditLogs();
  } catch (err) {
    errEl.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Run Preflight";
  }
});

refreshStatuses();
loadTasks();
loadAuditLogs();