/* global fetch */

const $ = (id) => document.getElementById(id);

const el = {
  backendUrl: $("backendUrl"),
  checkHealth: $("checkHealth"),
  healthBadge: $("healthBadge"),
  question: $("question"),
  run: $("run"),
  clear: $("clear"),
  status: $("status"),
  results: $("results"),
  expert_technical: $("expert_technical"),
  expert_alternative: $("expert_alternative"),
  critic_1: $("critic_1"),
  critic_2: $("critic_2"),
  revised_answer: $("revised_answer"),
  summary: $("summary"),
  raw: $("raw"),
};

function defaultBackendUrl() {
  // When served from http://localhost:8001, default backend is http://localhost:8000
  const host = window.location.hostname || "localhost";
  return `http://${host}:8000`;
}

function normalizeBaseUrl(url) {
  const trimmed = String(url || "").trim();
  if (!trimmed) return "";
  return trimmed.replace(/\/+$/, "");
}

function setStatus(text) {
  el.status.textContent = text || "";
}

function setBadge(state, text) {
  el.healthBadge.classList.remove("ok", "bad");
  if (state) el.healthBadge.classList.add(state);
  el.healthBadge.textContent = text;
}

function setBusy(isBusy) {
  el.run.disabled = isBusy;
  el.checkHealth.disabled = isBusy;
  el.clear.disabled = isBusy;
  el.backendUrl.disabled = isBusy;
  el.question.disabled = isBusy;
}

async function checkHealth() {
  const base = normalizeBaseUrl(el.backendUrl.value);
  if (!base) {
    setBadge("bad", "Backend URL missing");
    return;
  }

  setBadge(null, "Checking backend...");

  try {
    const res = await fetch(`${base}/health`, { method: "GET" });
    if (!res.ok) {
      setBadge("bad", `Health: HTTP ${res.status}`);
      return;
    }

    const json = await res.json().catch(() => ({}));
    const ok = json && (json.status === "ok" || Object.keys(json).length > 0);
    setBadge(ok ? "ok" : null, ok ? "Backend: OK" : "Backend reachable");
  } catch (err) {
    setBadge("bad", "Backend: unreachable");
  }
}

function renderResult(key, value) {
  if (!Object.prototype.hasOwnProperty.call(el, key)) return;
  el[key].textContent = value == null ? "" : String(value);
}

function clearResults() {
  el.results.hidden = true;
  for (const k of [
    "expert_technical",
    "expert_alternative",
    "critic_1",
    "critic_2",
    "revised_answer",
    "summary",
    "raw",
  ]) {
    renderResult(k, "");
  }
  setStatus("");
}

async function runPipeline() {
  const base = normalizeBaseUrl(el.backendUrl.value);
  const question = String(el.question.value || "").trim();

  if (!base) {
    setStatus("Please set a backend URL first.");
    return;
  }

  if (!question) {
    setStatus("Please enter a question.");
    return;
  }

  setBusy(true);
  setStatus("Running pipeline...");
  clearResults();

  const startedAt = performance.now();

  try {
    const res = await fetch(`${base}/pipeline`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    const elapsed = Math.round(performance.now() - startedAt);

    const text = await res.text();
    let json;
    try {
      json = text ? JSON.parse(text) : null;
    } catch {
      json = null;
    }

    if (!res.ok) {
      const detail =
        json && typeof json === "object" && json.detail
          ? String(json.detail)
          : text || `HTTP ${res.status}`;
      setStatus(`Error: ${detail} (${elapsed}ms)`);
      setBadge("bad", `Pipeline: HTTP ${res.status}`);
      return;
    }

    if (!json || typeof json !== "object") {
      setStatus(`Unexpected response (${elapsed}ms)`);
      setBadge("bad", "Pipeline: invalid JSON");
      return;
    }

    for (const k of [
      "expert_technical",
      "expert_alternative",
      "critic_1",
      "critic_2",
      "revised_answer",
      "summary",
    ]) {
      renderResult(k, json[k]);
    }

    renderResult("raw", JSON.stringify(json, null, 2));

    el.results.hidden = false;
    setStatus(`Done (${elapsed}ms)`);
    setBadge("ok", "Backend: OK");
  } catch (err) {
    setStatus("Request failed (is the API running, and is CORS enabled?)");
    setBadge("bad", "Pipeline: failed");
  } finally {
    setBusy(false);
  }
}

function init() {
  el.backendUrl.value = defaultBackendUrl();

  el.checkHealth.addEventListener("click", () => {
    checkHealth();
  });

  el.run.addEventListener("click", () => {
    runPipeline();
  });

  el.clear.addEventListener("click", () => {
    clearResults();
  });

  el.question.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      runPipeline();
    }
  });

  // initial health check
  checkHealth();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
