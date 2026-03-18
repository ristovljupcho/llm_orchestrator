export function createConfirmModal() {
  const overlay = document.getElementById("actionModal");
  const messageEl = document.getElementById("actionModalMessage");
  const confirmBtn = document.getElementById("actionModalConfirm");
  const cancelBtn = document.getElementById("actionModalCancel");

  async function confirm(message) {
    if (!overlay || !messageEl || !confirmBtn || !cancelBtn) {
      return window.confirm(message);
    }

    return new Promise((resolve) => {
      messageEl.textContent = message;
      overlay.classList.add("visible");
      overlay.setAttribute("aria-hidden", "false");

      function cleanup(result) {
        overlay.classList.remove("visible");
        overlay.setAttribute("aria-hidden", "true");
        confirmBtn.removeEventListener("click", onConfirm);
        cancelBtn.removeEventListener("click", onCancel);
        overlay.removeEventListener("click", onBackdrop);
        document.removeEventListener("keydown", onKeydown);
        resolve(result);
      }
      function onConfirm() { cleanup(true); }
      function onCancel() { cleanup(false); }
      function onBackdrop(e) {
        if (e.target === overlay) cleanup(false);
      }
      function onKeydown(e) {
        if (e.key === "Escape") cleanup(false);
      }

      confirmBtn.addEventListener("click", onConfirm);
      cancelBtn.addEventListener("click", onCancel);
      overlay.addEventListener("click", onBackdrop);
      document.addEventListener("keydown", onKeydown);
    });
  }

  return { confirm };
}
