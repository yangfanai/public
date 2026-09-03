#!/usr/bin/env python3
"""Build the Agent-first GitHub Pages catalog from canonical JSON."""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SOURCE = ROOT / "agent-catalog.json"
SCHEMA_SOURCE = ROOT / "agent-catalog.schema.json"
INDEX = DOCS / "index.html"
CATALOG_START = "<!-- GENERATED:CATALOG-START -->"
CATALOG_END = "<!-- GENERATED:CATALOG-END -->"
JSONLD_START = "<!-- GENERATED:JSONLD-START -->"
JSONLD_END = "<!-- GENERATED:JSONLD-END -->"
HERO_META_START = "<!-- GENERATED:HERO-META-START -->"
HERO_META_END = "<!-- GENERATED:HERO-META-END -->"
CATALOG_COUNT_START = "<!-- GENERATED:CATALOG-COUNT-START -->"
CATALOG_COUNT_END = "<!-- GENERATED:CATALOG-COUNT-END -->"
CATEGORY_FILTERS_START = "<!-- GENERATED:CATEGORY-FILTERS-START -->"
CATEGORY_FILTERS_END = "<!-- GENERATED:CATEGORY-FILTERS-END -->"
WORKFLOWS_START = "<!-- GENERATED:WORKFLOWS-START -->"
WORKFLOWS_END = "<!-- GENERATED:WORKFLOWS-END -->"
PACKAGE_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KIND_LABELS = {
    "skill": "Skill",
    "agent": "Agent",
    "multi-agent-team": "智能体团队",
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def script_safe_json(value: object, *, indent: int) -> str:
    """Serialize JSON safely for an HTML script data block."""
    return (
        json.dumps(value, ensure_ascii=False, indent=indent)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def validate_build_input(catalog: dict) -> None:
    """Reject unsafe or incomplete input before writing generated artifacts."""
    if not isinstance(catalog, dict) or not isinstance(catalog.get("packages"), list):
        raise ValueError("catalog packages must be an array")
    categories = catalog.get("categories")
    if not isinstance(categories, list) or not categories:
        raise ValueError("catalog categories must be a non-empty array")
    category_ids = {category.get("id") for category in categories if isinstance(category, dict)}
    if len(category_ids) != len(categories) or None in category_ids:
        raise ValueError("catalog categories must have unique ids")
    seen: set[str] = set()
    for package in catalog["packages"]:
        if not isinstance(package, dict):
            raise ValueError("catalog package must be an object")
        package_id = package.get("id")
        if not isinstance(package_id, str) or not PACKAGE_ID_PATTERN.fullmatch(package_id):
            raise ValueError(f"unsafe package id: {package_id!r}")
        if package_id in seen:
            raise ValueError(f"duplicate package id: {package_id}")
        seen.add(package_id)
        for field in (
            "name_zh", "kind", "category", "positioning", "version", "summary", "license", "links", "integrity"
        ):
            if not package.get(field):
                raise ValueError(f"{package_id}: missing {field}")
        if package["category"] not in category_ids:
            raise ValueError(f"{package_id}: unknown category {package['category']!r}")
        for field in ("use_when", "capabilities", "outputs", "runtimes"):
            values = package.get(field)
            if not isinstance(values, list) or not values or not all(isinstance(item, str) for item in values):
                raise ValueError(f"{package_id}: invalid {field}")
    workflows = catalog.get("workflows")
    if not isinstance(workflows, list):
        raise ValueError("catalog workflows must be an array")
    for workflow in workflows:
        package_ids = workflow.get("package_ids") if isinstance(workflow, dict) else None
        if not isinstance(package_ids, list) or len(package_ids) < 2 or not set(package_ids) <= seen:
            raise ValueError(f"invalid workflow package ids: {package_ids!r}")


def safe_package_directory(package_root: Path, package_id: str) -> Path:
    root = package_root.resolve()
    target = (package_root / package_id).resolve()
    if root not in target.parents:
        raise ValueError(f"package output escapes generated root: {package_id!r}")
    return target


def replace_generated(source: str, start: str, end: str, generated: str) -> str:
    pattern = re.compile(rf"{re.escape(start)}.*?{re.escape(end)}", flags=re.DOTALL)
    replacement = f"{start}\n{generated.rstrip()}\n        {end}"
    updated, count = pattern.subn(lambda _match: replacement, source, count=1)
    if count != 1:
        raise ValueError(f"missing generated markers: {start} / {end}")
    return updated


def version_static_assets(source: str, catalog: dict) -> str:
    version = catalog["catalog_version"]
    source = re.sub(r'(href="\./styles\.css)(?:\?v=[^"]+)?"', rf'\1?v={version}"', source)
    return re.sub(r'(src="\./app\.js)(?:\?v=[^"]+)?"', rf'\1?v={version}"', source)


def render_card(package: dict, position: int, category_label=None) -> str:
    links = package["links"]
    search_text = " ".join(
        [
            package["id"],
            package["name_zh"],
            package["summary"],
            category_label or package["category"],
            package["positioning"],
            *package["use_when"],
            *package["capabilities"],
            *package["outputs"],
        ]
    ).lower()
    output_summary = "、".join(package["outputs"][:2])
    runtime = " · ".join(package["runtimes"])
    kind_label = KIND_LABELS.get(package["kind"], package["kind"])
    return f'''        <article class="package-card" id="{esc(package['id'])}" data-kind="{esc(package['kind'])}" data-category="{esc(package['category'])}" data-search="{esc(search_text)}">
          <div class="card-meta">
            <span class="catalog-index">{position:02d}</span>
            <span class="kind-badge">{esc(kind_label)}</span>
            <span class="validation-badge">已校验</span>
          </div>
          <div class="card-copy">
            <h3><a href="{esc(links['page'])}">{esc(package['name_zh'])}</a></h3>
            <p class="package-id">{esc(package['id'])} · v{esc(package['version'])}</p>
            <p class="package-positioning">{esc(category_label or package['category'])}<span aria-hidden="true">·</span>{esc(package['positioning'])}</p>
            <p class="summary">{esc(package['summary'])}</p>
            <dl class="card-brief">
              <div><dt>适用</dt><dd>{esc(package['use_when'][0])}</dd></div>
              <div><dt>产出</dt><dd>{esc(output_summary)}</dd></div>
            </dl>
          </div>
          <div class="card-footer">
            <span class="card-runtime">{esc(runtime)}</span>
            <div class="card-actions">
              <a class="card-primary" href="{esc(links['page'])}">查看能力 <span aria-hidden="true">›</span></a>
              <button class="text-link copy-link" type="button" data-copy="{esc(links['entrypoint_raw_pinned'])}">复制入口</button>
            </div>
          </div>
        </article>'''


def render_category_filters(catalog: dict) -> str:
    counts = {
        category["id"]: sum(package["category"] == category["id"] for package in catalog["packages"])
        for category in catalog["categories"]
    }
    buttons = [
        f'''            <button class="category-button active" type="button" data-category="all" aria-pressed="true">
              <span>全部能力</span><strong>{len(catalog['packages'])}</strong>
            </button>'''
    ]
    buttons.extend(
        f'''            <button class="category-button" type="button" data-category="{esc(category['id'])}" aria-pressed="false" title="{esc(category['summary'])}">
              <span>{esc(category['name_zh'])}</span><strong>{counts[category['id']]}</strong>
            </button>'''
        for category in catalog["categories"]
    )
    return "\n".join(buttons)


def render_workflows(catalog: dict) -> str:
    packages = {package["id"]: package for package in catalog["packages"]}
    cards = []
    for position, workflow in enumerate(catalog["workflows"], start=1):
        steps = "\n".join(
            f'''                <li><a href="#{esc(package_id)}">{esc(packages[package_id]['name_zh'])}</a></li>'''
            for package_id in workflow["package_ids"]
        )
        cards.append(
            f'''          <article class="workflow-card" id="{esc(workflow['id'])}">
            <span class="workflow-index">{position:02d}</span>
            <h3>{esc(workflow['name_zh'])}</h3>
            <p>{esc(workflow['summary'])}</p>
            <ol class="workflow-steps">
{steps}
            </ol>
          </article>'''
        )
    return "\n".join(cards)


def render_hero_meta(catalog: dict) -> str:
    return (
        f'          <p class="hero-facts">持续更新 · {len(catalog["packages"])} 个公开能力'
        '<span aria-hidden="true">｜</span>Skill / Agent / Team'
        '<span aria-hidden="true">｜</span>MIT License</p>'
    )


def render_catalog_count(catalog: dict) -> str:
    return f'          <p id="catalog-count">共收录 {len(catalog["packages"])} 个公开能力</p>'


def render_jsonld(catalog: dict) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": catalog["name"],
        "url": catalog["human_url"],
        "description": "公开 Agent、Skill 与多智能体团队目录",
        "inLanguage": catalog["language"],
        "dateModified": catalog["updated_at"],
        "isPartOf": {
            "@type": "SoftwareSourceCode",
            "name": "Yangfan Public Agent Repository",
            "codeRepository": f"https://github.com/{catalog['repository']}",
            "license": "https://opensource.org/license/mit",
        },
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(catalog["packages"]),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": position,
                    "item": {
                        "@type": "SoftwareApplication",
                        "url": package["links"]["page"],
                        "name": package["name_zh"],
                        "description": package["summary"],
                        "applicationCategory": package["category"],
                    },
                }
                for position, package in enumerate(catalog["packages"], start=1)
            ],
        },
    }
    return "        <script type=\"application/ld+json\">\n" + "\n".join(
        f"        {line}" for line in script_safe_json(data, indent=2).splitlines()
    ) + "\n        </script>"


def render_package_page(catalog: dict, package: dict) -> str:
    links = package["links"]
    category = next(category for category in catalog["categories"] if category["id"] == package["category"])
    list_items = lambda values: "\n".join(f"              <li>{esc(value)}</li>" for value in values)
    prompt = (
        f"读取 {links['entrypoint_raw_pinned']}。"
        f"仅在用户任务符合这些场景时使用：{'；'.join(package['use_when'])}。"
        "只加载完成当前任务所需的引用文件；使用版本链接并核对 SHA-256；不要把安装视为文件、网络、凭据或外部操作权限。"
    )
    jsonld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": package["name_zh"],
        "alternateName": package["id"],
        "description": package["summary"],
        "applicationCategory": package["kind"],
        "softwareVersion": package["version"],
        "license": "https://opensource.org/license/mit",
        "url": links["page"],
        "downloadUrl": links["download_pinned"],
        "codeRepository": links["source"],
        "inLanguage": catalog["language"],
    }
    return f'''<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{esc(package['name_zh'])}｜公开 Agent 能力库｜YangFan AI</title>
    <meta name="description" content="{esc(package['summary'])}">
    <meta name="robots" content="index,follow,max-snippet:-1">
    <meta name="theme-color" content="#ffffff">
    <meta property="og:type" content="website">
    <meta property="og:title" content="{esc(package['name_zh'])}｜YangFan AI">
    <meta property="og:description" content="{esc(package['summary'])}">
    <meta property="og:url" content="{esc(links['page'])}">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="{esc(package['name_zh'])}｜YangFan AI">
    <meta name="twitter:description" content="{esc(package['summary'])}">
    <link rel="canonical" href="{esc(links['page'])}">
    <link rel="icon" href="../../favicon.svg" type="image/svg+xml">
    <link rel="alternate" type="application/json" title="Agent catalog" href="../../agent-catalog.json">
    <link rel="alternate" type="text/markdown" title="Pinned Agent entrypoint" href="{esc(links['entrypoint_raw_pinned'])}">
    <link rel="stylesheet" href="../../styles.css?v={esc(catalog['catalog_version'])}">
    <script type="application/ld+json">
{script_safe_json(jsonld, indent=6)}
    </script>
  </head>
  <body>
    <header class="site-header compact-header">
      <a class="brand" href="../../" aria-label="返回全部能力">
        <img class="brand-mark" src="../../favicon.svg" alt="" aria-hidden="true">
        <span class="brand-copy"><strong>YangFan AI</strong><small>公开 Agent 能力库</small></span>
      </a>
      <nav aria-label="详情页导航"><a href="../../">全部能力</a><a href="{esc(links['source'])}">源码</a></nav>
    </header>
    <main class="package-page">
      <article class="package-hero">
        <p class="eyebrow">{esc(category['name_zh'])} · {esc(KIND_LABELS.get(package['kind'], package['kind']))} · v{esc(package['version'])} · 已校验</p>
        <h1>{esc(package['name_zh'])}</h1>
        <p class="hero-summary">{esc(package['summary'])}</p>
        <div class="hero-actions">
          <a class="button button-primary" href="{esc(links['download_pinned'])}">下载版本 ZIP</a>
          <a class="button button-secondary" href="{esc(links['entrypoint_raw_pinned'])}">读取版本入口</a>
        </div>
      </article>
      <section class="package-facts" aria-label="产品事实">
        <div><span>Package ID</span><strong>{esc(package['id'])}</strong></div>
        <div><span>定位</span><strong>{esc(package['positioning'])}</strong></div>
        <div><span>运行时映射</span><strong>{esc(', '.join(package['runtimes']))}</strong></div>
        <div><span>许可证</span><strong>{esc(package['license'])}</strong></div>
      </section>
      <section class="package-sections">
        <div><p class="eyebrow">USE WHEN</p><h2>适用场景</h2><ul>{list_items(package['use_when'])}</ul></div>
        <div><p class="eyebrow">CAPABILITIES</p><h2>核心能力</h2><ul>{list_items(package['capabilities'])}</ul></div>
        <div><p class="eyebrow">OUTPUTS</p><h2>预期交付</h2><ul>{list_items(package['outputs'])}</ul></div>
      </section>
      <section class="agent-protocol" aria-labelledby="agent-prompt-title">
        <div><p class="eyebrow">FOR AGENTS</p><h2 id="agent-prompt-title">最小读取指令</h2><p>复制这段话给另一个 Agent，可直接定位到版本入口并核对摘要。</p></div>
        <pre>{esc(prompt)}</pre>
      </section>
      <section class="machine-resource-section" aria-labelledby="machine-resources-title">
        <p class="eyebrow">MACHINE RESOURCES</p>
        <h2 id="machine-resources-title">版本资源与完整性</h2>
        <dl class="resource-list">
          <div><dt>版本入口</dt><dd><a href="{esc(links['entrypoint_raw_pinned'])}">{esc(links['entrypoint_raw_pinned'])}</a></dd></div>
          <div><dt>版本 Manifest</dt><dd><a href="{esc(links['manifest_raw_pinned'])}">{esc(links['manifest_raw_pinned'])}</a></dd></div>
          <div><dt>版本 ZIP</dt><dd><a href="{esc(links['download_pinned'])}">{esc(links['download_pinned'])}</a></dd></div>
          <div><dt>SHA-256</dt><dd><code>{esc(package['integrity']['archive_sha256'])}</code></dd></div>
          <div><dt>校验清单</dt><dd><a href="{esc(links['checksums'])}">{esc(links['checksums'])}</a></dd></div>
        </dl>
        <p class="security-note">安全边界：下载或安装不会自动授予文件、网络、凭据、发布、支付或外部系统权限；实际权限由宿主运行时和用户授权决定。</p>
      </section>
    </main>
    <footer><p>YangFan AI · 公开 Agent 能力库 · MIT License</p><div><a href="../../agent-catalog.json">JSON Catalog</a><a href="../../llms.txt">llms.txt</a></div></footer>
  </body>
</html>'''


def render_llms(catalog: dict, full: bool = False) -> str:
    lines = [
        f"# {catalog['name']}",
        "",
        f"> {len(catalog['packages'])} 个可独立安装的 Agent、Skill 与多智能体团队；面向 Codex、OpenClaw 和 WorkBuddy。",
        "",
        f"Catalog version: {catalog['catalog_version']} · Updated: {catalog['updated_at']}",
        "",
        "## Machine-readable entrypoints",
        "",
        f"- [Agent catalog JSON]({catalog['public_catalog_url']}): canonical Pages representation",
        f"- [Catalog JSON Schema]({catalog['schema_url']}): field contract",
        f"- [Source repository](https://github.com/{catalog['repository']}): auditable source",
        f"- [Latest release]({catalog['release_url']}): downloadable archives",
        "",
        "## Selection protocol",
        "",
    ]
    lines.extend(f"{index}. {rule}" for index, rule in enumerate(catalog["selection_protocol"], start=1))
    lines.extend(["", "## Categories", ""])
    for category in catalog["categories"]:
        lines.append(f"- {category['name_zh']} (`{category['id']}`): {category['summary']}")
    lines.extend(["", "## Recommended workflows", ""])
    for workflow in catalog["workflows"]:
        lines.append(
            f"- {workflow['name_zh']}: {' → '.join(workflow['package_ids'])}. {workflow['summary']}"
        )
    lines.extend(["", "## Packages", ""])
    for package in catalog["packages"]:
        links = package["links"]
        lines.append(
            f"- [{package['name_zh']}]({links['page']}) (`{package['id']}`, {package['category']}, {package['kind']}): {package['summary']}"
        )
        if full:
            lines.extend(
                [
                    f"  - Use when: {'；'.join(package['use_when'])}",
                    f"  - Positioning: {package['positioning']}",
                    f"  - Capabilities: {'；'.join(package['capabilities'])}",
                    f"  - Outputs: {'；'.join(package['outputs'])}",
                    f"  - Pinned entrypoint: {links['entrypoint_raw_pinned']}",
                    f"  - Pinned archive: {links['download_pinned']}",
                    f"  - SHA-256: `{package['integrity']['archive_sha256']}`",
                ]
            )
    lines.extend(
        [
            "",
            "## Safety and scope",
            "",
            "- Downloading a package does not grant permissions.",
            "- The host runtime controls tools, files, network access, credentials, and external actions.",
            "- Use pinned entrypoints and verify archive SHA-256 when reproducibility matters.",
            "- A versioned URL is not an immutability guarantee; the published digest is authoritative.",
            "- This llms.txt is an optional discovery aid; the JSON catalog remains the machine contract.",
        ]
    )
    return "\n".join(lines)


def render_sitemap(catalog: dict) -> str:
    urls = [catalog["human_url"], *[package["links"]["page"] for package in catalog["packages"]]]
    entries = "\n".join(
        f"  <url>\n    <loc>{esc(url)}</loc>\n    <lastmod>{esc(catalog['updated_at'])}</lastmod>\n  </url>"
        for url in urls
    )
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>'''


def main() -> int:
    catalog = json.loads(SOURCE.read_text(encoding="utf-8"))
    validate_build_input(catalog)
    DOCS.mkdir(parents=True, exist_ok=True)
    rendered_json = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    write_text(DOCS / "catalog.json", rendered_json)
    write_text(DOCS / "agent-catalog.json", rendered_json)
    shutil.copyfile(SCHEMA_SOURCE, DOCS / "agent-catalog.schema.json")
    write_text(DOCS / "llms.txt", render_llms(catalog, full=False))
    write_text(DOCS / "llms-full.txt", render_llms(catalog, full=True))
    write_text(DOCS / "sitemap.xml", render_sitemap(catalog))

    package_root = DOCS / "packages"
    package_root.mkdir(parents=True, exist_ok=True)
    expected = set()
    for package in catalog["packages"]:
        target = safe_package_directory(package_root, package["id"]) / "index.html"
        expected.add(target.parent)
        write_text(target, render_package_page(catalog, package))
    for directory in package_root.iterdir():
        if directory.is_dir() and directory not in expected:
            shutil.rmtree(directory)

    index_html = INDEX.read_text(encoding="utf-8")
    category_names = {category["id"]: category["name_zh"] for category in catalog["categories"]}
    cards = "\n".join(
        render_card(package, position, category_names[package["category"]])
        for position, package in enumerate(catalog["packages"], start=1)
    )
    index_html = replace_generated(index_html, CATALOG_START, CATALOG_END, cards)
    index_html = replace_generated(index_html, JSONLD_START, JSONLD_END, render_jsonld(catalog))
    index_html = replace_generated(index_html, HERO_META_START, HERO_META_END, render_hero_meta(catalog))
    index_html = replace_generated(
        index_html, CATALOG_COUNT_START, CATALOG_COUNT_END, render_catalog_count(catalog)
    )
    index_html = replace_generated(
        index_html, CATEGORY_FILTERS_START, CATEGORY_FILTERS_END, render_category_filters(catalog)
    )
    index_html = replace_generated(
        index_html, WORKFLOWS_START, WORKFLOWS_END, render_workflows(catalog)
    )
    index_html = version_static_assets(index_html, catalog)
    write_text(INDEX, index_html)
    print(f"CATALOG BUILT: {len(catalog.get('packages', []))} packages and Agent-first Pages artifacts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
