import { postJson } from "../shared/api.js";
import { renderMarkdown } from "../shared/markdown.js";

export class HomePage {
  constructor() {
    this.mainPage = document.getElementById("mainPage");
    this.promptEl = document.getElementById("prompt");
    this.btnGenerate = document.getElementById("btnGenerate");
    this.statusEl = document.getElementById("status");
    this.resultsSection = document.getElementById("resultsSection");
    this.resultsNav = document.getElementById("resultsNav");
    this.langfuseBar = document.getElementById("langfuseBar");
    this.langfuseLink = document.getElementById("langfuseLink");
    this.revisionEmpty = document.getElementById("revisionEmpty");
    this.revisionContent = document.getElementById("revisionContent");
    this.emptyState = document.getElementById("emptyState");
    this.stagesEl = document.getElementById("stages");

    this.stages = [
      { key: "expert_technical", label: "Expert 1 (Primary)" },
      { key: "expert_alternative", label: "Expert 2 (Edge-case)" },
      { key: "critic_1", label: "Critic 1 (Factual)" },
      { key: "critic_2", label: "Critic 2 (Completeness)" },
      { key: "revised_answer", label: "Revision" },
      { key: "summary", label: "Summary" },
    ];
  }

  init() {
    if (this.resultsNav) {
      this.resultsNav.addEventListener("click", (e) => {
        const tab = e.target.closest(".nav-tab");
        if (!tab || !tab.dataset.panel) return;
        const panelId = tab.dataset.panel;
        this.resultsNav.querySelectorAll(".nav-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        this.resultsSection.querySelectorAll(".result-panel").forEach((p) => {
          p.classList.toggle("active", p.dataset.panel === panelId);
        });
      });
    }

    if (this.btnGenerate) {
      this.btnGenerate.addEventListener("click", () => this.runPipeline());
    }
  }

  activate() {
    if (this.mainPage) this.mainPage.style.display = "";
  }

  deactivate() {
    if (this.mainPage) this.mainPage.style.display = "none";
  }

  setStatus(msg, type = "") {
    if (!this.statusEl) return;
    if (type === "loading") {
      this.statusEl.innerHTML = msg + '<span class="status-dots"><span></span><span></span><span></span></span>';
    } else {
      this.statusEl.textContent = msg;
    }
    this.statusEl.className = "status " + type;
  }

  showPipeline(data) {
    const summary = data.summary || "";
    this.revisionEmpty.style.display = summary ? "none" : "block";
    this.revisionContent.style.display = summary ? "block" : "none";
    this.revisionContent.innerHTML = renderMarkdown(summary);

    this.emptyState.style.display = "none";
    this.stagesEl.style.display = "block";
    this.stagesEl.innerHTML = "";

    this.stages.forEach((s, i) => {
      const value = data[s.key] || "";
      const div = document.createElement("div");
      div.className = "stage";
      div.style.animationDelay = i * 0.06 + "s";
      div.innerHTML =
        '<div class="stage-header"><span class="num">' + (i + 1) + "</span>" + s.label + "</div>" +
        '<div class="stage-content markdown">' + renderMarkdown(value) + "</div>";
      this.stagesEl.appendChild(div);
    });

    if (data.trace_url || data.trace_id) {
      this.langfuseBar.style.display = "block";
      this.langfuseLink.href = data.trace_url || ("https://cloud.langfuse.com/traces/" + data.trace_id);
      this.langfuseLink.textContent = "View in Langfuse";
    } else {
      this.langfuseBar.style.display = "none";
    }

    this.resultsSection.classList.add("visible");
  }

  async runPipeline() {
    const question = (this.promptEl?.value || "").trim();
    if (!question) {
      this.setStatus("Enter a prompt.", "error");
      return;
    }

    this.btnGenerate.disabled = true;
    this.btnGenerate.classList.add("loading");
    this.setStatus("Running pipeline...", "loading");

    try {
      const data = await postJson("/pipeline", { question });
      this.setStatus("Done.", "success");
      this.showPipeline(data);
      setTimeout(() => {
        this.statusEl?.classList.remove("success");
        this.setStatus("Done.", "");
      }, 600);
    } catch (err) {
      this.setStatus(err.message || "Request failed", "error");
    } finally {
      this.btnGenerate.disabled = false;
      this.btnGenerate.classList.remove("loading");
    }
  }
}
