const state = {
  query: "",
  category: "all",
  kind: "all",
  visibleLimit: 24,
};

const PAGE_SIZE = 24;
const normalize = (value) => String(value || "").toLocaleLowerCase("zh-CN");
const copyTimers = new WeakMap();

function getHashTarget() {
  if (!location.hash) return null;
  try {
    return document.getElementById(decodeURIComponent(location.hash.slice(1)));
  } catch {
    return null;
  }
}

function scrollToTarget(target, smooth = true) {
  const targetTop = target.getBoundingClientRect().top + window.scrollY - 76;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({
    top: Math.max(0, targetTop),
    behavior: smooth && !reducedMotion ? "smooth" : "auto",
  });
}

function activateButtonGroup(selector, activeButton) {
  document.querySelectorAll(selector).forEach((item) => {
    const isActive = item === activeButton;
    item.classList.toggle("active", isActive);
    item.setAttribute("aria-pressed", String(isActive));
  });
}

function resetCatalogFilters() {
  state.query = "";
  state.category = "all";
  state.kind = "all";
  state.visibleLimit = PAGE_SIZE;
  const search = document.querySelector("#search");
  if (search) search.value = "";
  activateButtonGroup(".category-button", document.querySelector('[data-category="all"]'));
  activateButtonGroup(".filter-button", document.querySelector('[data-kind="all"]'));
}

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
  let matchedCount = 0;
  let shownCount = 0;

  cards.forEach((card) => {
    const matchesCategory = state.category === "all" || card.dataset.category === state.category;
    const matchesKind = state.kind === "all" || card.dataset.kind === state.kind;
    const matchesQuery = !query || normalize(card.dataset.search).includes(query);
    const matches = matchesCategory && matchesKind && matchesQuery;
    if (matches) matchedCount += 1;
    const isVisible = matches && shownCount < state.visibleLimit;
    card.hidden = !isVisible;
    if (isVisible) shownCount += 1;
  });

  document.querySelector("#catalog-count").textContent = `显示 ${shownCount} / ${matchedCount} 个公开能力`;
  document.querySelector("#empty-state").hidden = matchedCount !== 0;
  document.querySelector("#load-more").hidden = shownCount >= matchedCount;
}

function init() {
  const hashTarget = getHashTarget();

  document.querySelector("#search")?.addEventListener("input", (event) => {
    state.query = event.target.value;
    state.visibleLimit = PAGE_SIZE;
    filterCatalog();
  });

  document.querySelector("#category-filters")?.addEventListener("click", (event) => {
    const button = event.target.closest("[data-category]");
    if (!button) return;
    state.category = button.dataset.category;
    state.visibleLimit = PAGE_SIZE;
    activateButtonGroup(".category-button", button);
    filterCatalog();
  });

  document.querySelector("#kind-filters")?.addEventListener("click", (event) => {
    const button = event.target.closest("[data-kind]");
    if (!button) return;
    state.kind = button.dataset.kind;
    state.visibleLimit = PAGE_SIZE;
    activateButtonGroup(".filter-button", button);
    filterCatalog();
  });

  document.querySelector("#load-more")?.addEventListener("click", () => {
    state.visibleLimit += PAGE_SIZE;
    filterCatalog();
  });

  document.querySelector(".workflow-grid")?.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link) return;
    const target = document.getElementById(decodeURIComponent(link.hash.slice(1)));
    if (!target?.classList.contains("package-card")) return;
    event.preventDefault();
    resetCatalogFilters();
    filterCatalog();
    history.pushState(null, "", link.hash);
    requestAnimationFrame(() => scrollToTarget(target, false));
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

  if (hashTarget?.classList.contains("package-card")) {
    state.visibleLimit = Number.POSITIVE_INFINITY;
  }
  filterCatalog();

  if (hashTarget) {
    requestAnimationFrame(() => scrollToTarget(hashTarget));
  }
}

document.addEventListener("DOMContentLoaded", init);
