import { getJson } from "../shared/api.js";
import { formatTimestamp, stateTextClass } from "../shared/utils.js";

export class AuditPage {
  constructor() {
    this.panel = document.getElementById("auditPanel");
    this.meta = document.getElementById("auditMeta");
    this.list = document.getElementById("auditList");
    this.refreshBtn = document.getElementById("btnRefreshAudit");
    this.polling = null;
  }

  init() {
    this.refreshBtn?.addEventListener("click", () => this.load());
  }

  activate() {
    this.panel.classList.add("visible");
    this.panel.setAttribute("aria-hidden", "false");
    this.load();
    if (!this.polling) {
      this.polling = setInterval(() => this.load(), 5000);
    }
  }

  deactivate() {
    this.panel.classList.remove("visible");
    this.panel.setAttribute("aria-hidden", "true");
    if (this.polling) {
      clearInterval(this.polling);
      this.polling = null;
    }
  }

  async refreshNow() {
    await this.load();
  }

  render(data) {
    const generatedAt = data?.generated_at ? formatTimestamp(data.generated_at) : "n/a";
    this.meta.textContent = "Updated: " + generatedAt;
    const items = Array.isArray(data?.items) ? data.items : [];
    if (!items.length) {
      this.list.innerHTML = '<div class="audit-item"><div class="audit-line"><strong>No actions recorded yet.</strong></div></div>';
      return;
    }

    this.list.innerHTML = "";
    items.forEach((item) => {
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
      this.list.appendChild(div);
    });
  }

  async load() {
    this.meta.textContent = "Loading...";
    try {
      const data = await getJson("/api/containers/audit?limit=200");
      this.render(data);
    } catch (err) {
      this.render({
        generated_at: new Date().toISOString(),
        items: [{
          container: "system",
          action: "fetch_audit",
          result: "failed",
          detail: err.message || "unknown error",
          state_before: "unknown",
          state_after: "unknown",
          timestamp: new Date().toISOString(),
        }],
      });
    }
  }
}
