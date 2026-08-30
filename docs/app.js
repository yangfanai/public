const state = {
  query: "",
  kind: "all",
};

const normalize = (value) => String(value || "").toLocaleLowerCase("zh-CN");
const copyTimers = new WeakMap();

async function copyText(text, button) {
  const statusNode = document.querySelector("#copy-status");
  const originalLabel = button.dataset.originalLabel || button.textContent;
  button.dataset.originalLabel = originalLabel;
  const successMessage = button.dataset.success || "入口已复制。";
  let message = successMessage;
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    message = "复制失败，请手动选择文字。";
  }
  statusNode.textContent = message;
  button.textContent = message;
  const previousTimer = copyTimers.get(button);
  if (previousTimer) window.clearTimeout(previousTimer);
  const timer = window.setTimeout(() => {
    button.textContent = originalLabel;
    copyTimers.delete(button);
  }, 1800);
  copyTimers.set(button, timer);
}

function filterCatalog() {
  const cards = [...document.querySelectorAll(".package-card")];
  const query = normalize(state.query.trim());
  let visibleCount = 0;

  cards.forEach((card) => {
    const matchesKind = state.kind === "all" || card.dataset.kind === state.kind;
    const matchesQuery = !query || normalize(card.dataset.search).includes(query);
    const isVisible = matchesKind && matchesQuery;
    card.hidden = !isVisible;
    if (isVisible) visibleCount += 1;
  });

  document.querySelector("#catalog-count").textContent = `显示 ${visibleCount} / ${cards.length} 个产品`;
  document.querySelector("#empty-state").hidden = visibleCount !== 0;
}

function init() {
  document.querySelector("#search")?.addEventListener("input", (event) => {
    state.query = event.target.value;
    filterCatalog();
  });

  document.querySelector("#kind-filters")?.addEventListener("click", (event) => {
    const button = event.target.closest("[data-kind]");
    if (!button) return;
    state.kind = button.dataset.kind;
    document.querySelectorAll(".filter-button").forEach((item) => {
      const isActive = item === button;
      item.classList.toggle("active", isActive);
      item.setAttribute("aria-pressed", String(isActive));
    });
    filterCatalog();
  });

  document.querySelectorAll("[data-copy], [data-copy-target]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = button.dataset.copyTarget
        ? document.querySelector(button.dataset.copyTarget)?.textContent
        : button.dataset.copy;
      if (!target) return;
      copyText(target.trim(), button);
    });
  });

  if (location.hash) {
    requestAnimationFrame(() => document.querySelector(location.hash)?.scrollIntoView({ block: "center" }));
  }
}

document.addEventListener("DOMContentLoaded", init);
