import { deleteJson, getJson, postJson } from "../shared/api.js";
import { renderMarkdown } from "../shared/markdown.js";
import { formatTimestamp } from "../shared/utils.js";

export class HomePage {
  constructor({ confirmAction } = {}) {
    this.confirmAction = confirmAction || (async (message) => window.confirm(message));
    this.mainPage = document.getElementById("mainPage");
    this.promptEl = document.getElementById("prompt");
    this.btnGenerate = document.getElementById("btnGenerate");
    this.btnNewConversation = document.getElementById("btnNewConversation");
    this.statusEl = document.getElementById("status");
    this.resultsSection = document.getElementById("resultsSection");
    this.resultsNav = document.getElementById("resultsNav");
    this.langfuseBar = document.getElementById("langfuseBar");
    this.langfuseLink = document.getElementById("langfuseLink");
    this.revisionEmpty = document.getElementById("revisionEmpty");
    this.revisionContent = document.getElementById("revisionContent");
    this.emptyState = document.getElementById("emptyState");
    this.stagesEl = document.getElementById("stages");
    this.conversationList = document.getElementById("conversationList");
    this.conversationEmpty = document.getElementById("conversationEmpty");
    this.conversationTitle = document.getElementById("conversationTitle");
    this.conversationMeta = document.getElementById("conversationMeta");
    this.conversationMessages = document.getElementById("conversationMessages");
    this.conversationMessagesEmpty = document.getElementById("conversationMessagesEmpty");

    this.activeConversationId = null;
    this.conversations = [];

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

    this.btnGenerate?.addEventListener("click", () => this.runPipeline());
    this.btnNewConversation?.addEventListener("click", () => this.createConversation());

    this.conversationList?.addEventListener("click", (e) => {
      const deleteBtn = e.target.closest(".conversation-delete");
      if (deleteBtn?.dataset.conversationId) {
        e.preventDefault();
        e.stopPropagation();
        this.handleDeleteConversation(deleteBtn.dataset.conversationId);
        return;
      }

      const item = e.target.closest(".conversation-item-main");
      if (!item || !item.dataset.conversationId) return;
      this.loadConversation(item.dataset.conversationId);
    });

    this.loadConversations().catch((err) => {
      this.setStatus(err.message || "Failed to load conversations", "error");
    });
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

  setConversationHeader(conversation) {
    if (!conversation) {
      if (this.conversationTitle) this.conversationTitle.textContent = "Question history";
      if (this.conversationMeta) {
        this.conversationMeta.textContent = "Select a history item or send a prompt to create one.";
      }
      return;
    }

    if (this.conversationTitle) {
      this.conversationTitle.textContent = conversation.title || "Question history";
    }
    if (this.conversationMeta) {
      const count = Number(conversation.message_count || 0);
      const countLabel = count === 1 ? "1 message" : count + " messages";
      this.conversationMeta.textContent = countLabel + " · Updated " + formatTimestamp(conversation.updated_at);
    }
  }

  renderConversationList() {
    if (!this.conversationList || !this.conversationEmpty) return;

    this.conversationList.innerHTML = "";
    if (!this.conversations.length) {
      this.conversationList.appendChild(this.conversationEmpty);
      this.conversationEmpty.style.display = "block";
      return;
    }

    this.conversationEmpty.style.display = "none";
    this.conversations.forEach((conversation) => {
      const row = document.createElement("div");
      row.className = "conversation-item";
      if (conversation.id === this.activeConversationId) {
        row.classList.add("active");
      }

      const item = document.createElement("button");
      item.type = "button";
      item.className = "conversation-item-main";
      item.dataset.conversationId = conversation.id;

      const title = document.createElement("span");
      title.className = "conversation-item-title";
      title.textContent = conversation.title || "Question history";

      const meta = document.createElement("span");
      meta.className = "conversation-item-meta";
      const count = Number(conversation.message_count || 0);
      meta.textContent =
        (count === 1 ? "1 message" : count + " messages") + " · " + formatTimestamp(conversation.updated_at);

      item.appendChild(title);
      item.appendChild(meta);

      const deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "conversation-delete";
      deleteBtn.dataset.conversationId = conversation.id;
      deleteBtn.setAttribute("aria-label", "Delete history item");
      deleteBtn.innerHTML =
        '<svg class="icon icon-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>';

      row.appendChild(item);
      row.appendChild(deleteBtn);
      this.conversationList.appendChild(row);
    });
  }

  renderMessages(messages) {
    if (!this.conversationMessages || !this.conversationMessagesEmpty) return;

    this.conversationMessages.innerHTML = "";
    if (!messages || !messages.length) {
      this.conversationMessages.style.display = "none";
      this.conversationMessagesEmpty.style.display = "block";
      return;
    }

    this.conversationMessages.style.display = "grid";
    this.conversationMessagesEmpty.style.display = "none";

    messages.forEach((message) => {
      const item = document.createElement("article");
      item.className = "message-bubble " + (message.role === "assistant" ? "assistant" : "user");

      const header = document.createElement("div");
      header.className = "message-header";
      header.textContent =
        (message.role === "assistant" ? "Assistant" : "You") + " · " + formatTimestamp(message.created_at);

      const body = document.createElement("div");
      body.className = "message-body markdown";
      body.innerHTML = renderMarkdown(message.content || "");

      item.appendChild(header);
      item.appendChild(body);
      this.conversationMessages.appendChild(item);
    });
  }

  resetPipeline(summaryMessage = "Run the pipeline to see the summary.") {
    if (this.revisionEmpty) {
      this.revisionEmpty.textContent = summaryMessage;
      this.revisionEmpty.style.display = "block";
    }
    if (this.revisionContent) {
      this.revisionContent.style.display = "none";
      this.revisionContent.innerHTML = "";
    }
    if (this.emptyState) {
      this.emptyState.textContent = "Run the pipeline to see answers from each stage.";
      this.emptyState.style.display = "block";
    }
    if (this.stagesEl) {
      this.stagesEl.style.display = "none";
      this.stagesEl.innerHTML = "";
    }
    if (this.langfuseBar) {
      this.langfuseBar.style.display = "none";
    }
    this.resultsSection?.classList.remove("visible");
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

  async loadConversations(options = {}) {
    const { preferConversationId = null, autoSelect = true } = options;
    const data = await getJson("/api/conversations");
    this.conversations = Array.isArray(data.items) ? data.items : [];

    if (!this.conversations.some((conversation) => conversation.id === this.activeConversationId)) {
      this.activeConversationId = null;
    }

    if (preferConversationId) {
      this.activeConversationId = preferConversationId;
    }

    this.renderConversationList();

    const nextConversationId =
      preferConversationId ||
      this.activeConversationId ||
      (autoSelect && this.conversations.length ? this.conversations[0].id : null);

    if (nextConversationId) {
      await this.loadConversation(nextConversationId);
    } else {
      this.setConversationHeader(null);
      this.renderMessages([]);
      this.resetPipeline();
    }
  }

  async loadConversation(conversationId) {
    if (!conversationId) return;
    const detail = await getJson("/api/conversations/" + encodeURIComponent(conversationId));
    this.activeConversationId = conversationId;
    this.renderConversationList();
    this.setConversationHeader(detail.conversation);
    this.renderMessages(detail.messages || []);

    if (detail.latest_pipeline_run) {
      this.showPipeline(detail.latest_pipeline_run);
    } else {
      this.resetPipeline("Send a prompt to generate the first assistant summary for this conversation.");
    }
  }

  async createConversation() {
    this.btnNewConversation.disabled = true;
    try {
      const conversation = await postJson("/api/conversations", {});
      this.activeConversationId = conversation.id;
      this.renderConversationList();
      this.setConversationHeader(conversation);
      this.renderMessages([]);
      this.resetPipeline("Send a prompt to generate the first assistant summary for this conversation.");
      await this.loadConversations({ preferConversationId: conversation.id });
      this.promptEl?.focus();
    } catch (err) {
      this.setStatus(err.message || "Failed to create conversation", "error");
    } finally {
      this.btnNewConversation.disabled = false;
    }
  }

  async handleDeleteConversation(conversationId) {
    const conversation = this.conversations.find((item) => item.id === conversationId);
    const label = conversation?.title || "this history item";
    const ok = await this.confirmAction('Delete "' + label + '"?');
    if (!ok) return;

    try {
      await deleteJson("/api/conversations/" + encodeURIComponent(conversationId));
      if (this.activeConversationId === conversationId) {
        this.activeConversationId = null;
      }
      await this.loadConversations();
      this.setStatus("History item deleted.", "success");
      setTimeout(() => {
        this.statusEl?.classList.remove("success");
        this.setStatus("", "");
      }, 900);
    } catch (err) {
      this.setStatus(err.message || "Failed to delete history item", "error");
    }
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
      const body = { question };
      if (this.activeConversationId) {
        body.conversation_id = this.activeConversationId;
      }

      const data = await postJson("/pipeline", body);
      this.activeConversationId = data.conversation_id;
      this.promptEl.value = "";

      await this.loadConversations({ preferConversationId: data.conversation_id });
      this.setStatus("Done.", "success");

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
