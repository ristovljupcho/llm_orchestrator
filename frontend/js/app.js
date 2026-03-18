const FRAGMENT_PATHS = {
  navbar: "/fragments/navbar.html",
  home: "/fragments/home.html",
  docs: "/fragments/docs.html",
  containers: "/fragments/containers.html",
  audit: "/fragments/audit.html",
  modal: "/fragments/modal.html",
};

async function loadFragment(path) {
  const res = await fetch(path);
  if (!res.ok) {
    throw new Error("Failed to load fragment: " + path + " (" + res.status + ")");
  }
  return res.text();
}

async function bootstrap() {
  const root = document.getElementById("appRoot");
  if (!root) {
    throw new Error("Missing #appRoot mount element");
  }

  const [navbar, home, docs, containers, audit, modal] = await Promise.all([
    loadFragment(FRAGMENT_PATHS.navbar),
    loadFragment(FRAGMENT_PATHS.home),
    loadFragment(FRAGMENT_PATHS.docs),
    loadFragment(FRAGMENT_PATHS.containers),
    loadFragment(FRAGMENT_PATHS.audit),
    loadFragment(FRAGMENT_PATHS.modal),
  ]);

  root.innerHTML =
    '<div class="app">' +
      navbar +
      home +
      docs +
      containers +
      audit +
    '</div>' +
    modal;


    const promptEl = document.getElementById("prompt");
    const btnGenerate = document.getElementById("btnGenerate");
    const statusEl = document.getElementById("status");
    const resultsSection = document.getElementById("resultsSection");
    const resultsNav = document.getElementById("resultsNav");
    const langfuseBar = document.getElementById("langfuseBar");
    const langfuseLink = document.getElementById("langfuseLink");
    const navHome = document.getElementById("navHome");
    const navDocs = document.getElementById("navDocs");
    const navContainers = document.getElementById("navContainers");
    const navAudit = document.getElementById("navAudit");
    const docsPanel = document.getElementById("docsPanel");
    const docsContent = document.getElementById("docsContent");
    const docsLoading = document.getElementById("docsLoading");
    const docsClose = document.getElementById("docsClose");
    const containersPanel = document.getElementById("containersPanel");
    const containersMeta = document.getElementById("containersMeta");
    const containersList = document.getElementById("containersList");
    const containersError = document.getElementById("containersError");
    const btnRefreshContainers = document.getElementById("btnRefreshContainers");
    const auditPanel = document.getElementById("auditPanel");
    const auditMeta = document.getElementById("auditMeta");
    const auditList = document.getElementById("auditList");
    const btnRefreshAudit = document.getElementById("btnRefreshAudit");
    const actionModal = document.getElementById("actionModal");
    const actionModalMessage = document.getElementById("actionModalMessage");
    const actionModalConfirm = document.getElementById("actionModalConfirm");
    const actionModalCancel = document.getElementById("actionModalCancel");
    const mainPage = document.getElementById("mainPage");
    const revisionResult = document.getElementById("revisionResult");
    const revisionEmpty = document.getElementById("revisionEmpty");
    const revisionContent = document.getElementById("revisionContent");
    const resultsEl = document.getElementById("results");
    const emptyState = document.getElementById("emptyState");
    const stagesEl = document.getElementById("stages");
    const PROTECTED_CONTAINERS = new Set(["groq-orchestrator"]);
    const pendingContainerActions = {};
    let lastContainerStatusData = null;
    let containersPolling = null;
    let containersLiveTicker = null;
    let auditPolling = null;

    resultsNav.addEventListener("click", function (e) {
      const tab = e.target.closest(".nav-tab");
      if (!tab || !tab.dataset.panel) return;
      const panelId = tab.dataset.panel;
      resultsNav.querySelectorAll(".nav-tab").forEach(function (t) { t.classList.remove("active"); });
      tab.classList.add("active");
      resultsSection.querySelectorAll(".result-panel").forEach(function (p) {
        p.classList.toggle("active", p.dataset.panel === panelId);
      });
    });

    const STAGES = [
      { key: "expert_technical", label: "Expert 1 (Primary)" },
      { key: "expert_alternative", label: "Expert 2 (Edge-case)" },
      { key: "critic_1", label: "Critic 1 (Factual)" },
      { key: "critic_2", label: "Critic 2 (Completeness)" },
      { key: "revised_answer", label: "Revision" },
      { key: "summary", label: "Summary" },
    ];

    function setStatus(msg, type = "") {
      if (type === "loading") {
        statusEl.innerHTML = msg + '<span class="status-dots"><span></span><span></span><span></span></span>';
      } else {
        statusEl.textContent = msg;
      }
      statusEl.className = "status " + type;
    }

    function renderMarkdown(text) {
      if (!text) return "";
      return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/^### (.*)$/gm, "<h3>$1</h3>")
        .replace(/^## (.*)$/gm, "<h2>$1</h2>")
        .replace(/^# (.*)$/gm, "<h1>$1</h1>")
        .replace(/^\s*[-*] (.*)$/gm, "<li>$1</li>")
        .replace(/(<li>.*<\/li>)/s, "<ul>$1</ul>")
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\n\n/g, "</p><p>")
        .replace(/\n/g, "<br>")
        .replace(/^/, "<p>")
        .replace(/$/, "</p>");
    }

    function renderDocsMarkdown(text) {
      if (!text) return "";
      var s = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
      s = s.replace(/```(\w*)\n([\s\S]*?)```/g, function (_, lang, code) {
        return "<pre><code>" + code.replace(/^\n|^\r/g, "").trim() + "</code></pre>";
      });
      s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
      s = s.replace(/^### (.*)$/gm, "<h3>$1</h3>")
        .replace(/^## (.*)$/gm, "<h2>$1</h2>")
        .replace(/^# (.*)$/gm, "<h1>$1</h1>");
      s = s.replace(/^\s*[-*] (.*)$/gm, "<li>$1</li>");
      s = s.replace(/(<li>.*?<\/li>)(\n(?=<li>)|$)/gs, "<ul>$1</ul>");
      s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
      s = s.replace(/\n\n/g, "</p><p>").replace(/\n/g, "<br>");
      s = s.replace(/^/, "<p>").replace(/$/, "</p>");
      return s;
    }

    function badgeClass(state) {
      if (!state) return "unknown";
      const normalized = String(state).toLowerCase();
      if (normalized === "deploying") return "deploying";
      if (normalized === "running") return "running";
      if (normalized === "created" || normalized === "restarting" || normalized === "paused" || normalized === "exiting") return normalized;
      if (normalized === "exited" || normalized === "stopped" || normalized === "dead" || normalized === "not_found") return normalized;
      return "unknown";
    }

    function formatDuration(totalSeconds) {
      if (totalSeconds === null || totalSeconds === undefined || isNaN(totalSeconds)) return "n/a";
      const secs = Math.max(0, Math.floor(Number(totalSeconds)));
      const d = Math.floor(secs / 86400);
      const h = Math.floor((secs % 86400) / 3600);
      const m = Math.floor((secs % 3600) / 60);
      const s = secs % 60;
      if (d > 0) return d + "d " + h + "h " + m + "m";
      if (h > 0) return h + "h " + m + "m " + s + "s";
      if (m > 0) return m + "m " + s + "s";
      return s + "s";
    }

    function formatTimestamp(ts) {
      if (!ts) return "n/a";
      const d = new Date(ts);
      if (isNaN(d.getTime())) return "n/a";
      return d.toLocaleString();
    }

    function actionButtonHtml(action, name, disabled) {
      const label = action.charAt(0).toUpperCase() + action.slice(1);
      return '<button type="button" class="btn-action" data-action="' + action + '" data-container="' + name + '"' + (disabled ? " disabled" : "") + ">" + label + "</button>";
    }

    function stateTextClass(state) {
      return "state-text " + badgeClass(state);
    }

    function renderContainerStates(data) {
      containersList.innerHTML = "";
      containersError.style.display = "none";
      containersError.textContent = "";

      const checkedAt = data && data.checked_at ? new Date(data.checked_at) : null;
      containersMeta.textContent = checkedAt && !isNaN(checkedAt.getTime())
        ? ("Last updated: " + checkedAt.toLocaleString())
        : "Last updated: n/a";

      if (data && data.error) {
        containersError.style.display = "block";
        containersError.textContent = data.error;
      }

      const items = (data && Array.isArray(data.containers)) ? data.containers : [];
      if (!items.length) {
        containersList.innerHTML = '<div class="container-item"><span class="container-name">No containers found.</span></div>';
        return;
      }

      items.forEach(function (item) {
        const name = item.name || "unknown";
        const pendingAction = pendingContainerActions[name] || null;
        const state = pendingAction === "restart"
          ? "restarting"
          : (pendingAction === "start"
            ? "deploying"
            : (pendingAction === "stop" ? "exiting" : (item.state || "unknown")));
        const health = item.health || null;
        const isProtected = PROTECTED_CONTAINERS.has(name);
        const isRunning = String(state).toLowerCase() === "running";
        const cooldownRemaining = Math.max(0, Number(item.cooldown_remaining_seconds || 0));
        const cooldownActive = cooldownRemaining > 0;
        const restartCount = Number(item.restart_count || 0);
        const uptimeText = formatDuration(item.uptime_seconds);
        const div = document.createElement("div");
        div.className = "container-item";
        let controlsHtml = "";
        if (isProtected) {
          controlsHtml = '<span class="badge protected">protected</span>';
        } else if (state === "deploying") {
          controlsHtml = "";
        } else if (state === "exiting") {
          controlsHtml = "";
        } else if (state === "restarting") {
          controlsHtml = "";
        } else if (state === "stopped" || state === "exited" || state === "dead") {
          controlsHtml = actionButtonHtml("start", name, cooldownActive);
        } else if (state === "not_found") {
          controlsHtml = actionButtonHtml("start", name, cooldownActive);
        } else if (isRunning) {
          controlsHtml = actionButtonHtml("restart", name, cooldownActive) + actionButtonHtml("stop", name, cooldownActive);
        } else {
          controlsHtml = actionButtonHtml("start", name, cooldownActive) + actionButtonHtml("restart", name, cooldownActive);
        }
        div.innerHTML =
          '<span class="container-info">' +
            '<span class="container-name">' + name + "</span>" +
            '<span class="container-meta-line">uptime: ' + uptimeText + ' | restarts: ' + restartCount + "</span>" +
          "</span>" +
          '<span class="container-controls">' +
            controlsHtml +
            '<span class="container-badges">' +
              (cooldownActive ? '<span class="badge cooldown">cooldown ' + cooldownRemaining + "s</span>" : "") +
              (health ? '<span class="badge ' + badgeClass(health) + '">health: ' + health + "</span>" : "") +
              '<span class="badge ' + badgeClass(state) + '">' + state + "</span>" +
            "</span>" +
          "</span>";
        containersList.appendChild(div);
      });
    }

    async function runContainerAction(containerName, action, buttonEl) {
      const previousMeta = containersMeta.textContent;
      const buttons = Array.from(containersList.querySelectorAll(".btn-action"));
      buttons.forEach(function (btn) { btn.disabled = true; });
      pendingContainerActions[containerName] = action;
      if (lastContainerStatusData) {
        renderContainerStates(lastContainerStatusData);
      }
      containersMeta.textContent = "Applying action: " + action + " on " + containerName + "...";
      containersError.style.display = "none";
      containersError.textContent = "";

      try {
        const res = await fetch("/api/containers/" + encodeURIComponent(containerName) + "/action", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: action }),
        });
        const data = await res.json().catch(function () { return {}; });
        if (!res.ok) {
          throw new Error(data.detail || ("Error " + res.status));
        }
        delete pendingContainerActions[containerName];
        containersMeta.textContent = "Action applied: " + action + " on " + containerName;
        await loadContainerStates();
        await loadAuditLog();
      } catch (err) {
        delete pendingContainerActions[containerName];
        if (lastContainerStatusData) {
          renderContainerStates(lastContainerStatusData);
        }
        containersMeta.textContent = previousMeta || "Last updated: n/a";
        containersError.style.display = "block";
        containersError.textContent = "Action failed: " + (err.message || "unknown error");
        await loadAuditLog();
      } finally {
        if (buttonEl) {
          buttonEl.disabled = false;
        }
      }
    }

    function actionConfirmationMessage(containerName, action) {
      if (action === "stop") {
        return "Stop container '" + containerName + "'?";
      }
      if (action === "restart") {
        return "Restart container '" + containerName + "'?";
      }
      if (action === "start") {
        return "Start container '" + containerName + "'?";
      }
      return "Run action '" + action + "' on container '" + containerName + "'?";
    }

    function confirmContainerAction(message) {
      return new Promise(function (resolve) {
        actionModalMessage.textContent = message;
        actionModal.classList.add("visible");
        actionModal.setAttribute("aria-hidden", "false");

        function cleanup(result) {
          actionModal.classList.remove("visible");
          actionModal.setAttribute("aria-hidden", "true");
          actionModalConfirm.removeEventListener("click", onConfirm);
          actionModalCancel.removeEventListener("click", onCancel);
          actionModal.removeEventListener("click", onBackdrop);
          document.removeEventListener("keydown", onKeydown);
          resolve(result);
        }
        function onConfirm() { cleanup(true); }
        function onCancel() { cleanup(false); }
        function onBackdrop(e) { if (e.target === actionModal) cleanup(false); }
        function onKeydown(e) { if (e.key === "Escape") cleanup(false); }

        actionModalConfirm.addEventListener("click", onConfirm);
        actionModalCancel.addEventListener("click", onCancel);
        actionModal.addEventListener("click", onBackdrop);
        document.addEventListener("keydown", onKeydown);
      });
    }

    async function loadContainerStates() {
      containersMeta.textContent = "Loading...";
      try {
        const res = await fetch("/api/containers/status");
        const data = await res.json().catch(function () { return {}; });
        if (!res.ok) {
          throw new Error(data.detail || ("Error " + res.status));
        }
        lastContainerStatusData = data;
        renderContainerStates(data);
      } catch (err) {
        const fallbackData = {
          checked_at: new Date().toISOString(),
          containers: [],
          error: "Could not load container status: " + (err.message || "unknown error"),
        };
        lastContainerStatusData = fallbackData;
        renderContainerStates(fallbackData);
      }
    }

    function tickContainerLiveCounters() {
      if (!lastContainerStatusData || !containersPanel.classList.contains("visible")) return;
      const items = Array.isArray(lastContainerStatusData.containers) ? lastContainerStatusData.containers : [];
      if (!items.length) return;

      let changed = false;
      items.forEach(function (item) {
        if (typeof item.cooldown_remaining_seconds === "number" && item.cooldown_remaining_seconds > 0) {
          item.cooldown_remaining_seconds -= 1;
          if (item.cooldown_remaining_seconds < 0) item.cooldown_remaining_seconds = 0;
          changed = true;
        }
        const state = String(item.state || "").toLowerCase();
        if (state === "running" && typeof item.uptime_seconds === "number") {
          item.uptime_seconds += 1;
          changed = true;
        }
      });

      if (changed) {
        renderContainerStates(lastContainerStatusData);
      }
    }

    function renderAuditLog(data) {
      const generatedAt = data && data.generated_at ? formatTimestamp(data.generated_at) : "n/a";
      auditMeta.textContent = "Updated: " + generatedAt;
      const items = data && Array.isArray(data.items) ? data.items : [];
      if (!items.length) {
        auditList.innerHTML = '<div class="audit-item"><div class="audit-line"><strong>No actions recorded yet.</strong></div></div>';
        return;
      }
      auditList.innerHTML = "";
      items.forEach(function (item) {
        const div = document.createElement("div");
        div.className = "audit-item";
        const resultClass = String(item.result || "rejected").toLowerCase();
        const detail = item.detail ? String(item.detail) : "";
        const beforeState = item.state_before || "unknown";
        const afterState = item.state_after || "unknown";
        div.innerHTML =
          '<div class="audit-line"><strong>' + (item.container || "unknown") + '</strong><span class="audit-result ' + resultClass + '">' + (item.result || "unknown") + "</span></div>" +
          '<div class="audit-line"><span><span class="audit-label">Action:</span><span class="audit-action">' + (item.action || "action") + '</span></span><span class="audit-state">' +
            '<span class="' + stateTextClass(beforeState) + '">' + beforeState + '</span>' +
            '<span style="color: var(--text-muted)">-></span>' +
            '<span class="' + stateTextClass(afterState) + '">' + afterState + '</span>' +
          "</span></div>" +
          '<div class="audit-line"><span class="audit-detail">' + (detail || "detail: none") + '</span><span class="audit-time">' + formatTimestamp(item.timestamp) + "</span></div>";
        auditList.appendChild(div);
      });
    }

    async function loadAuditLog() {
      auditMeta.textContent = "Loading...";
      try {
        const res = await fetch("/api/containers/audit?limit=200");
        const data = await res.json().catch(function () { return {}; });
        if (!res.ok) {
          throw new Error(data.detail || ("Error " + res.status));
        }
        renderAuditLog(data);
      } catch (err) {
        renderAuditLog({
          generated_at: new Date().toISOString(),
          items: [{
            container: "system",
            action: "fetch_audit",
            result: "failed",
            detail: err.message || "unknown error",
            timestamp: new Date().toISOString(),
          }],
        });
      }
    }

    function startContainerPolling() {
      if (containersPolling) return;
      containersPolling = setInterval(loadContainerStates, 5000);
      if (!containersLiveTicker) {
        containersLiveTicker = setInterval(tickContainerLiveCounters, 1000);
      }
    }

    function stopContainerPolling() {
      if (containersPolling) {
        clearInterval(containersPolling);
        containersPolling = null;
      }
      if (containersLiveTicker) {
        clearInterval(containersLiveTicker);
        containersLiveTicker = null;
      }
    }

    function startAuditPolling() {
      if (auditPolling) return;
      auditPolling = setInterval(loadAuditLog, 5000);
    }

    function stopAuditPolling() {
      if (!auditPolling) return;
      clearInterval(auditPolling);
      auditPolling = null;
    }

    function setActiveNav(active) {
      navHome.classList.toggle("active", active === "home");
      navDocs.classList.toggle("active", active === "docs");
      navContainers.classList.toggle("active", active === "containers");
      navAudit.classList.toggle("active", active === "audit");
    }

    function showDocs() {
      mainPage.style.display = "none";
      containersPanel.classList.remove("visible");
      containersPanel.setAttribute("aria-hidden", "true");
      auditPanel.classList.remove("visible");
      auditPanel.setAttribute("aria-hidden", "true");
      stopContainerPolling();
      stopAuditPolling();
      docsPanel.classList.add("visible");
      docsPanel.setAttribute("aria-hidden", "false");
      mainPage.setAttribute("aria-hidden", "true");
      setActiveNav("docs");
      if (window.history && window.history.replaceState) window.history.replaceState(null, "", "#docs");
      docsLoading.style.display = "block";
      docsContent.innerHTML = "";
      fetch("/api/docs")
        .then(function (r) {
          if (!r.ok) throw new Error(r.statusText || "Failed to load documentation");
          return r.json();
        })
        .then(function (data) {
          docsLoading.style.display = "none";
          docsContent.innerHTML = renderDocsMarkdown(data.content || "");
        })
        .catch(function (err) {
          docsLoading.style.display = "none";
          docsContent.innerHTML = '<p class="docs-error">Could not load documentation: ' + (err.message || "Unknown error") + "</p>";
        });
    }

    function showHome() {
      mainPage.style.display = "";
      containersPanel.classList.remove("visible");
      containersPanel.setAttribute("aria-hidden", "true");
      stopContainerPolling();
      auditPanel.classList.remove("visible");
      auditPanel.setAttribute("aria-hidden", "true");
      stopAuditPolling();
      docsPanel.classList.remove("visible");
      docsPanel.setAttribute("aria-hidden", "true");
      mainPage.removeAttribute("aria-hidden");
      setActiveNav("home");
      if (window.history && window.history.replaceState) window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }

    async function showContainers() {
      mainPage.style.display = "none";
      docsPanel.classList.remove("visible");
      docsPanel.setAttribute("aria-hidden", "true");
      auditPanel.classList.remove("visible");
      auditPanel.setAttribute("aria-hidden", "true");
      stopAuditPolling();
      containersPanel.classList.add("visible");
      containersPanel.setAttribute("aria-hidden", "false");
      mainPage.setAttribute("aria-hidden", "true");
      setActiveNav("containers");
      if (window.history && window.history.replaceState) window.history.replaceState(null, "", "#containers");
      await loadContainerStates();
      startContainerPolling();
    }

    async function showAudit() {
      mainPage.style.display = "none";
      docsPanel.classList.remove("visible");
      docsPanel.setAttribute("aria-hidden", "true");
      containersPanel.classList.remove("visible");
      containersPanel.setAttribute("aria-hidden", "true");
      stopContainerPolling();
      auditPanel.classList.add("visible");
      auditPanel.setAttribute("aria-hidden", "false");
      mainPage.setAttribute("aria-hidden", "true");
      setActiveNav("audit");
      if (window.history && window.history.replaceState) window.history.replaceState(null, "", "#audit");
      await loadAuditLog();
      startAuditPolling();
    }

    navDocs.addEventListener("click", function (e) {
      e.preventDefault();
      showDocs();
    });
    navContainers.addEventListener("click", function (e) {
      e.preventDefault();
      showContainers();
    });
    navAudit.addEventListener("click", function (e) {
      e.preventDefault();
      showAudit();
    });
    btnRefreshContainers.addEventListener("click", function () {
      loadContainerStates();
    });
    btnRefreshAudit.addEventListener("click", function () {
      loadAuditLog();
    });
    containersList.addEventListener("click", async function (e) {
      const btn = e.target.closest(".btn-action");
      if (!btn) return;
      const containerName = btn.getAttribute("data-container");
      const action = btn.getAttribute("data-action");
      if (!containerName || !action) return;
      if (PROTECTED_CONTAINERS.has(containerName)) return;
      const confirmed = await confirmContainerAction(actionConfirmationMessage(containerName, action));
      if (!confirmed) return;
      runContainerAction(containerName, action, btn);
    });
    navHome.addEventListener("click", function (e) {
      e.preventDefault();
      showHome();
    });
    if (window.location.hash === "#docs") showDocs();
    if (window.location.hash === "#containers") showContainers();
    if (window.location.hash === "#audit") showAudit();
    window.addEventListener("hashchange", function () {
      if (window.location.hash === "#docs") showDocs();
      else if (window.location.hash === "#containers") showContainers();
      else if (window.location.hash === "#audit") showAudit();
      else showHome();
    });

    function showPipeline(data) {
      const summary = data.summary || "";

      revisionEmpty.style.display = summary ? "none" : "block";
      revisionContent.style.display = summary ? "block" : "none";
      revisionContent.innerHTML = renderMarkdown(summary);

      emptyState.style.display = "none";
      stagesEl.style.display = "block";
      stagesEl.innerHTML = "";

      STAGES.forEach((s, i) => {
        const value = data[s.key] || "";
        const div = document.createElement("div");
        div.className = "stage";
        div.style.animationDelay = (i * 0.06) + "s";
        div.innerHTML =
          '<div class="stage-header"><span class="num">' + (i + 1) + "</span>" + s.label + "</div>" +
          '<div class="stage-content markdown">' + renderMarkdown(value) + "</div>";
        stagesEl.appendChild(div);
      });

      if (data.trace_url || data.trace_id) {
        langfuseBar.style.display = "block";
        langfuseLink.href = data.trace_url || ("https://cloud.langfuse.com/traces/" + data.trace_id);
        langfuseLink.textContent = "View in Langfuse";
      } else {
        langfuseBar.style.display = "none";
      }

      resultsSection.classList.add("visible");
    }

    async function runPipeline() {
      const question = promptEl.value.trim();
      if (!question) {
        setStatus("Enter a prompt.", "error");
        return;
      }

      btnGenerate.disabled = true;
      btnGenerate.classList.add("loading");
      setStatus("Running pipeline…", "loading");

      const url = "/pipeline";
      try {
        const res = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question }),
        });

        const data = await res.json().catch(() => ({}));

        if (!res.ok) {
          setStatus(data.detail || "Error " + res.status, "error");
          return;
        }

        setStatus("Done.", "success");
        showPipeline(data);
        setTimeout(function () {
          statusEl.classList.remove("success");
          setStatus("Done.", "");
        }, 600);
      } catch (err) {
        setStatus("Request failed: " + (err.message || "network error"), "error");
      } finally {
        btnGenerate.disabled = false;
        btnGenerate.classList.remove("loading");
      }
    }

    btnGenerate.addEventListener("click", runPipeline);
  

}

bootstrap().catch(function (err) {
  const root = document.getElementById("appRoot");
  if (root) {
    root.innerHTML = '<div style="padding:1rem;color:#f87171">Failed to load frontend modules: ' + (err.message || "unknown error") + '</div>';
  }
  console.error(err);
});
