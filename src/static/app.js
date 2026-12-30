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


let tasksCache = [];
let auditLogsCache = [];

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function outcomeBadgeClass(status) {
  const s = String(status || "").toLowerCase();
  if (s === "ok" || s === "written" || s === "executed" || s === "ready_for_execution") {
    return "badge ok";
  }
  if (s.includes("pending") || s.includes("unavailable") || s.includes("stub")) {
    return "badge warn";
  }
  if (s.includes("blocked") || s.includes("error") || s.includes("rejected")) {
    return "badge err";
  }
  return "badge";
}

function renderTasksTable() {
  const query = (document.getElementById("task-search")?.value || "").trim().toLowerCase();
  const statusFilter = (document.getElementById("task-status-filter")?.value || "").trim();

  const filtered = tasksCache.filter((t) => {
    const matchesStatus = !statusFilter || t.status === statusFilter;
    const blob = `${t.id ?? ""} ${t.filename ?? ""} ${t.prompt ?? ""} ${t.task_type ?? ""}`.toLowerCase();
    const matchesQuery = !query || blob.includes(query);
    return matchesStatus && matchesQuery;
  });

  const tbody = document.getElementById("tasks-tbody");
  if (!tbody) return;

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="4">No matching tasks.</td></tr>`;
  } else {
    tbody.innerHTML = filtered
      .map(
        (t) => `
          <tr>
            <td>${escapeHtml(t.id)}</td>
            <td>${escapeHtml(t.filename)}</td>
            <td>${escapeHtml(t.task_type)}</td>
            <td><span class="${outcomeBadgeClass(t.status)}">${escapeHtml(t.status)}</span></td>
          </tr>
        `
      )
      .join("");
  }

  const rawEl = document.getElementById("tasks-output");
  if (rawEl) {
    rawEl.textContent = JSON.stringify(filtered, null, 2);
  }
}

function renderAuditLogsTable() {
  const tbody = document.getElementById("audit-tbody");
  if (!tbody) return;

  if (!auditLogsCache.length) {
    tbody.innerHTML = `<tr><td colspan="5">No matching audit logs.</td></tr>`;
  } else {
    tbody.innerHTML = auditLogsCache
      .map(
        (row) => `
          <tr>
            <td>${escapeHtml(row.id)}</td>
            <td>${escapeHtml(row.task_id ?? "-")}</td>
            <td>${escapeHtml(row.event_type)}</td>
            <td><span class="${outcomeBadgeClass(row.outcome)}">${escapeHtml(row.outcome)}</span></td>
            <td>${escapeHtml(row.details)}</td>
          </tr>
        `
      )
      .join("");
  }

  const rawEl = document.getElementById("audit-output");
  if (rawEl) {
    rawEl.textContent = JSON.stringify(auditLogsCache, null, 2);
  }
}

async function loadTasks() {
  const tbody = document.getElementById("tasks-tbody");
  if (tbody) {
    tbody.innerHTML = `<tr><td colspan="4">Loading tasks...</td></tr>`;
  }

  try {
    const res = await fetch(`${API_BASE}/tasks`);
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    tasksCache = Array.isArray(data.tasks) ? data.tasks : [];
    renderTasksTable();
  } catch (err) {
    tasksCache = [];
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="4">Failed to load tasks: ${escapeHtml(err.message)}</td></tr>`;
    }
  }
}

async function loadAuditLogs() {
  const tbody = document.getElementById("audit-tbody");
  if (tbody) {
    tbody.innerHTML = `<tr><td colspan="5">Loading audit logs...</td></tr>`;
  }

  const params = new URLSearchParams({ limit: "50" });
  const taskId = document.getElementById("audit-task-id")?.value.trim();
  const eventType = document.getElementById("audit-event-filter")?.value || "";
  const outcome = document.getElementById("audit-outcome-filter")?.value || "";

  if (taskId) params.set("task_id", taskId);
  if (eventType) params.set("event_type", eventType);
  if (outcome) params.set("outcome", outcome);

  try {
    const res = await fetch(`${API_BASE}/audit-logs?${params.toString()}`);
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    auditLogsCache = Array.isArray(data.audit_logs) ? data.audit_logs : [];
    renderAuditLogsTable();
  } catch (err) {
    auditLogsCache = [];
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="5">Failed to load audit logs: ${escapeHtml(err.message)}</td></tr>`;
    }
  }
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

async function uploadOcrFile() {
  const errEl = document.getElementById("gen-error");
  const outEl = document.getElementById("gen-result");
  const fileInput = document.getElementById("ocr-file");
  errEl.textContent = "";

  if (!fileInput.files || fileInput.files.length === 0) {
    errEl.textContent = "Please choose a file first.";
    return;
  }

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);

  try {
    const taskId = parseTaskId();
    const url = taskId ? `${API_BASE}/ocr/upload?task_id=${taskId}` : `${API_BASE}/ocr/upload`;
    const res = await fetch(url, {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail ? JSON.stringify(data.detail) : "Upload failed");
    }

    outEl.textContent = JSON.stringify(data, null, 2);
    if (data.extracted_text) {
      document.getElementById("gen-doc").value = data.extracted_text;
    }
    await loadAuditLogs();
  } catch (err) {
    errEl.textContent = err.message;
  }
}