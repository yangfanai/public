const state = {
  catalog: null,
  query: "",
  kind: "all",
};

const kindLabels = {
  skill: "Skill",
  agent: "Agent",
  "multi-agent-team": "Multi-Agent Team",
};

const normalize = (value) => String(value || "").toLocaleLowerCase("zh-CN");

function searchableText(item) {
  return normalize([
    item.id,
    item.name_zh,
    item.summary,
    ...item.use_when,
    ...item.capabilities,
    ...item.outputs,
  ].join(" "));
}

async function copyText(text, statusNode, successMessage) {
  try {
    await navigator.clipboard.writeText(text);
    statusNode.textContent = successMessage;
  } catch {
    statusNode.textContent = "复制失败，请手动选择链接。";
  }
}

function renderCatalog() {
  const grid = document.querySelector("#catalog-grid");
  const emptyState = document.querySelector("#empty-state");
  const count = document.querySelector("#catalog-count");
  const template = document.querySelector("#package-card-template");
  const query = normalize(state.query.trim());
  const items = state.catalog.packages.filter((item) => {
    const matchesKind = state.kind === "all" || item.kind === state.kind;
    const matchesQuery = !query || searchableText(item).includes(query);
    return matchesKind && matchesQuery;
  });

  grid.replaceChildren();
  items.forEach((item) => {
    const card = template.content.firstElementChild.cloneNode(true);
    card.id = item.id;
    card.querySelector(".kind-badge").textContent = kindLabels[item.kind] || item.kind;
    card.querySelector(".version").textContent = `v${item.version}`;
    card.querySelector("h3").textContent = item.name_zh;
    card.querySelector(".package-id").textContent = item.id;
    card.querySelector(".summary").textContent = item.summary;
    const useCases = card.querySelector(".use-cases");
    item.use_when.slice(0, 3).forEach((value) => {
      const chip = document.createElement("span");
      chip.textContent = value;
      useCases.append(chip);
    });
    const download = card.querySelector(".download-link");
    download.href = item.links.download_latest;
    download.setAttribute("download", "");
    const source = card.querySelector(".source-link");
    source.href = item.links.source;
    const raw = card.querySelector(".raw-link");
    raw.addEventListener("click", () => copyText(item.links.skill_raw, raw, "已复制"));
    grid.append(card);
  });

  count.textContent = `显示 ${items.length} / ${state.catalog.packages.length} 个产品`;
  emptyState.hidden = items.length !== 0;
  if (location.hash && !query && state.kind === "all") {
    requestAnimationFrame(() => document.querySelector(location.hash)?.scrollIntoView({ block: "center" }));
  }
}

async function init() {
  const grid = document.querySelector("#catalog-grid");
  try {
    const response = await fetch("./catalog.json", { cache: "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    state.catalog = await response.json();
    renderCatalog();
  } catch (error) {
    grid.innerHTML = `<p class="error-state">目录暂时无法加载。请前往 <a href="https://github.com/yangfanai/public/releases/latest">GitHub Releases</a> 下载产品。</p>`;
    document.querySelector("#catalog-count").textContent = "目录加载失败";
    console.error(error);
  }

  document.querySelector("#search").addEventListener("input", (event) => {
    state.query = event.target.value;
    renderCatalog();
  });
  document.querySelector("#kind-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-kind]");
    if (!button) return;
    state.kind = button.dataset.kind;
    document.querySelectorAll(".filter-button").forEach((item) => {
      const isActive = item === button;
      item.classList.toggle("active", isActive);
      item.setAttribute("aria-pressed", String(isActive));
    });
    renderCatalog();
  });

  const catalogUrl = document.querySelector("#catalog-url").textContent;
  document.querySelector("#copy-catalog").addEventListener("click", () => {
    copyText(catalogUrl, document.querySelector("#copy-status"), "Catalog 链接已复制。" );
  });
}

document.addEventListener("DOMContentLoaded", init);
