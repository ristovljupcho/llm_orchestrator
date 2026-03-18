import { getJson } from "../shared/api.js";
import { renderDocsMarkdown } from "../shared/markdown.js";

export class DocsPage {
  constructor() {
    this.panel = document.getElementById("docsPanel");
    this.content = document.getElementById("docsContent");
    this.loading = document.getElementById("docsLoading");
  }

  async activate() {
    this.panel.classList.add("visible");
    this.panel.setAttribute("aria-hidden", "false");
    this.loading.style.display = "block";
    this.content.innerHTML = "";

    try {
      const data = await getJson("/api/docs");
      this.loading.style.display = "none";
      this.content.innerHTML = renderDocsMarkdown(data.content || "");
    } catch (err) {
      this.loading.style.display = "none";
      this.content.innerHTML = '<p class="docs-error">Could not load documentation: ' + (err.message || "Unknown error") + "</p>";
    }
  }

  deactivate() {
    this.panel.classList.remove("visible");
    this.panel.setAttribute("aria-hidden", "true");
  }
}
