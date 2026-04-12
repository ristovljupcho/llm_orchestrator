import { createConfirmModal } from "./shared/modal.js";
import { HomePage } from "./pages/homePage.js";
import { DocsPage } from "./pages/docsPage.js";
import { ContainersPage } from "./pages/containersPage.js";
import { AuditPage } from "./pages/auditPage.js";
import { getJson } from "./shared/api.js";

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

function setActiveNav(active) {
  const navHome = document.getElementById("navHome");
  const navContainers = document.getElementById("navContainers");
  const navAudit = document.getElementById("navAudit");
  const navDocs = document.getElementById("navDocs");
  navHome?.classList.toggle("active", active === "home");
  navContainers?.classList.toggle("active", active === "containers");
  navAudit?.classList.toggle("active", active === "audit");
  navDocs?.classList.toggle("active", active === "docs");
}

function bindHeaderScrollState() {
  const nav = document.querySelector(".top-nav");
  if (!nav) return;

  const threshold = 36;
  const sync = () => {
    nav.classList.toggle("scrolled", window.scrollY > threshold);
  };

  sync();
  window.addEventListener("scroll", sync, { passive: true });
}

async function hydrateLangfuseNav() {
  const navLangfuse = document.getElementById("navLangfuse");
  if (!navLangfuse) return;

  try {
    const data = await getJson("/api/integrations/langfuse");
    if (!data?.enabled || !data?.project_url) {
      navLangfuse.style.display = "none";
      return;
    }
    navLangfuse.href = data.project_url;
    navLangfuse.style.display = "";
  } catch (_err) {
    navLangfuse.style.display = "none";
  }
}

async function bootstrap() {
  const root = document.getElementById("appRoot");
  if (!root) throw new Error("Missing #appRoot mount element");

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
    "</div>" +
    modal;

  bindHeaderScrollState();
  await hydrateLangfuseNav();

  const confirmModal = createConfirmModal();
  const auditPage = new AuditPage();
  const docsPage = new DocsPage();
  const homePage = new HomePage({
    confirmAction: confirmModal.confirm,
  });
  const containersPage = new ContainersPage({
    confirmAction: confirmModal.confirm,
    onActionCompleted: async () => {
      await auditPage.refreshNow();
    },
  });

  homePage.init();
  docsPage.deactivate();
  containersPage.init();
  containersPage.deactivate();
  auditPage.init();
  auditPage.deactivate();

  let current = "home";
  const mainPage = document.getElementById("mainPage");

  async function showPage(name, updateHash = true) {
    if (name === current && updateHash) return;

    // deactivate all
    homePage.deactivate();
    docsPage.deactivate();
    containersPage.deactivate();
    auditPage.deactivate();
    if (mainPage) mainPage.setAttribute("aria-hidden", "true");

    // activate selected
    if (name === "home") {
      homePage.activate();
      if (mainPage) mainPage.removeAttribute("aria-hidden");
    } else if (name === "docs") {
      await docsPage.activate();
    } else if (name === "containers") {
      containersPage.activate();
    } else if (name === "audit") {
      auditPage.activate();
    }

    current = name;
    setActiveNav(name);

    if (updateHash && window.history && window.history.replaceState) {
      if (name === "home") {
        window.history.replaceState(null, "", window.location.pathname + window.location.search);
      } else {
        window.history.replaceState(null, "", "#" + name);
      }
    }
  }

  document.getElementById("navHome")?.addEventListener("click", async (e) => {
    e.preventDefault();
    await showPage("home");
  });
  document.getElementById("navDocs")?.addEventListener("click", async (e) => {
    e.preventDefault();
    await showPage("docs");
  });
  document.getElementById("navContainers")?.addEventListener("click", async (e) => {
    e.preventDefault();
    await showPage("containers");
  });
  document.getElementById("navAudit")?.addEventListener("click", async (e) => {
    e.preventDefault();
    await showPage("audit");
  });

  window.addEventListener("hashchange", async () => {
    const hash = window.location.hash;
    if (hash === "#docs") await showPage("docs", false);
    else if (hash === "#containers") await showPage("containers", false);
    else if (hash === "#audit") await showPage("audit", false);
    else await showPage("home", false);
  });

  if (window.location.hash === "#docs") await showPage("docs", false);
  else if (window.location.hash === "#containers") await showPage("containers", false);
  else if (window.location.hash === "#audit") await showPage("audit", false);
  else await showPage("home", false);
}

bootstrap().catch((err) => {
  const root = document.getElementById("appRoot");
  if (root) {
    root.innerHTML =
      '<div style="padding:1rem;color:#f87171">Failed to load frontend modules: ' +
      (err.message || "unknown error") +
      "</div>";
  }
  console.error(err);
});
