import { getJson, postJson } from "../shared/api.js";
import { badgeClass, formatDuration } from "../shared/utils.js";

const FALLBACK_PROTECTED_CONTAINERS = new Set(["groq-orchestrator", "database"]);

export class ContainersPage {
  constructor({ confirmAction, onActionCompleted }) {
    this.confirmAction = confirmAction;
    this.onActionCompleted = onActionCompleted;

    this.panel = document.getElementById("containersPanel");
    this.meta = document.getElementById("containersMeta");
    this.list = document.getElementById("containersList");
    this.error = document.getElementById("containersError");
    this.refreshBtn = document.getElementById("btnRefreshContainers");

    this.lastData = null;
    this.pendingActions = {};
    this.polling = null;
    this.ticker = null;
  }

  init() {
    this.refreshBtn?.addEventListener("click", () => this.load());
    this.list?.addEventListener("click", async (e) => {
      const btn = e.target.closest(".btn-action");
      if (!btn) return;
      const containerName = btn.getAttribute("data-container");
      const action = btn.getAttribute("data-action");
      if (!containerName || !action) return;
      const item = Array.isArray(this.lastData?.containers)
        ? this.lastData.containers.find((entry) => entry.name === containerName)
        : null;
      const isProtected = item ? Boolean(item.protected) : FALLBACK_PROTECTED_CONTAINERS.has(containerName);
      if (isProtected) return;
      const ok = await this.confirmAction(this.actionConfirmationMessage(containerName, action));
      if (!ok) return;
      await this.runAction(containerName, action, btn);
    });
  }

  activate() {
    this.panel.classList.add("visible");
    this.panel.setAttribute("aria-hidden", "false");
    this.load();
    if (!this.polling) this.polling = setInterval(() => this.load(), 5000);
    if (!this.ticker) this.ticker = setInterval(() => this.tick(), 1000);
  }

  deactivate() {
    this.panel.classList.remove("visible");
    this.panel.setAttribute("aria-hidden", "true");
    if (this.polling) {
      clearInterval(this.polling);
      this.polling = null;
    }
    if (this.ticker) {
      clearInterval(this.ticker);
      this.ticker = null;
    }
  }

  actionConfirmationMessage(containerName, action) {
    if (action === "stop") return "Stop container '" + containerName + "'?";
    if (action === "restart") return "Restart container '" + containerName + "'?";
    if (action === "start") return "Start container '" + containerName + "'?";
    return "Run action '" + action + "' on container '" + containerName + "'?";
  }

  actionButtonHtml(action, name, disabled) {
    const label = action.charAt(0).toUpperCase() + action.slice(1);
    return '<button type="button" class="btn-action" data-action="' + action + '" data-container="' + name + '"' + (disabled ? " disabled" : "") + ">" + label + "</button>";
  }

  getVisualState(item) {
    const name = item.name || "unknown";
    const pendingAction = this.pendingActions[name] || null;
    if (pendingAction === "restart") return "restarting";
    if (pendingAction === "start") return "deploying";
    if (pendingAction === "stop") return "exiting";
    return item.state || "unknown";
  }

  render(data) {
    this.list.innerHTML = "";
    this.error.style.display = "none";
    this.error.textContent = "";

    const checkedAt = data?.checked_at ? new Date(data.checked_at) : null;
    this.meta.textContent =
      checkedAt && !isNaN(checkedAt.getTime())
        ? "Last updated: " + checkedAt.toLocaleString()
        : "Last updated: n/a";

    if (data?.error) {
      this.error.style.display = "block";
      this.error.textContent = data.error;
    }

    const items = Array.isArray(data?.containers) ? data.containers : [];
    if (!items.length) {
      this.list.innerHTML = '<div class="container-item"><span class="container-name">No containers found.</span></div>';
      return;
    }

    items.forEach((item) => {
      const name = item.name || "unknown";
      const state = this.getVisualState(item);
      const health = item.health || null;
      const isProtected = Boolean(item.protected) || FALLBACK_PROTECTED_CONTAINERS.has(name);
      const isRunning = String(state).toLowerCase() === "running";
      const cooldownRemaining = Math.max(0, Number(item.cooldown_remaining_seconds || 0));
      const cooldownActive = cooldownRemaining > 0;
      const restartCount = Number(item.restart_count || 0);
      const uptimeText = formatDuration(item.uptime_seconds);

      let controlsHtml = "";
      if (isProtected) {
        controlsHtml = '<span class="badge protected">protected</span>';
      } else if (state === "deploying" || state === "restarting" || state === "exiting") {
        controlsHtml = "";
      } else if (state === "stopped" || state === "exited" || state === "dead" || state === "not_found") {
        controlsHtml = this.actionButtonHtml("start", name, cooldownActive);
      } else if (isRunning) {
        controlsHtml = this.actionButtonHtml("restart", name, cooldownActive) + this.actionButtonHtml("stop", name, cooldownActive);
      } else {
        controlsHtml = this.actionButtonHtml("start", name, cooldownActive) + this.actionButtonHtml("restart", name, cooldownActive);
      }

      const div = document.createElement("div");
      div.className = "container-item";
      div.innerHTML =
        '<span class="container-info">' +
          '<span class="container-name">' + name + "</span>" +
          '<span class="container-meta-line">uptime: ' + uptimeText + " | restarts: " + restartCount + "</span>" +
        "</span>" +
        '<span class="container-controls">' +
          controlsHtml +
          '<span class="container-badges">' +
            (cooldownActive ? '<span class="badge cooldown">cooldown ' + cooldownRemaining + "s</span>" : "") +
            (health ? '<span class="badge ' + badgeClass(health) + '">health: ' + health + "</span>" : "") +
            '<span class="badge ' + badgeClass(state) + '">' + state + "</span>" +
          "</span>" +
        "</span>";
      this.list.appendChild(div);
    });
  }

  tick() {
    if (!this.lastData || !this.panel.classList.contains("visible")) return;
    const items = Array.isArray(this.lastData.containers) ? this.lastData.containers : [];
    let changed = false;
    items.forEach((item) => {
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
    if (changed) this.render(this.lastData);
  }

  async load() {
    this.meta.textContent = "Loading...";
    try {
      const data = await getJson("/api/containers/status");
      this.lastData = data;
      this.render(data);
    } catch (err) {
      this.lastData = {
        checked_at: new Date().toISOString(),
        containers: [],
        error: "Could not load container status: " + (err.message || "unknown error"),
      };
      this.render(this.lastData);
    }
  }

  async runAction(containerName, action, buttonEl) {
    const previousMeta = this.meta.textContent;
    Array.from(this.list.querySelectorAll(".btn-action")).forEach((btn) => { btn.disabled = true; });
    this.pendingActions[containerName] = action;
    if (this.lastData) this.render(this.lastData);
    this.meta.textContent = "Applying action: " + action + " on " + containerName + "...";
    this.error.style.display = "none";
    this.error.textContent = "";

    try {
      await postJson("/api/containers/" + encodeURIComponent(containerName) + "/action", { action });
      delete this.pendingActions[containerName];
      this.meta.textContent = "Action applied: " + action + " on " + containerName;
      await this.load();
      if (this.onActionCompleted) await this.onActionCompleted();
    } catch (err) {
      delete this.pendingActions[containerName];
      if (this.lastData) this.render(this.lastData);
      this.meta.textContent = previousMeta || "Last updated: n/a";
      this.error.style.display = "block";
      this.error.textContent = "Action failed: " + (err.message || "unknown error");
      if (this.onActionCompleted) await this.onActionCompleted();
    } finally {
      if (buttonEl) buttonEl.disabled = false;
    }
  }
}
