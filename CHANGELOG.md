# Changelog

## Unreleased

- 新增`workbuddy-deep-research`、`workbuddy-fixed-report`和`workbuddy-result-review`三个轻量 WorkBuddy Skill。
- 新增`customer-follow-up`带项目记忆的客户跟进 Agent，并内嵌研究与结果检查能力，保证单包可运行。
- 四个新包补齐 README、安装说明、MIT 许可证、三运行时适配、模板、参考、示例和契约测试。
- 公开目录扩展到十一个产品，并将四个新产品纳入套件`v1.1.0`的独立 ZIP、固定入口和 SHA-256 发布闸门。
- 新增`reflective-companion`长期自我探索伙伴：首次由使用者命名，默认开启分层记忆，支持引导式探索、记忆纠正和隐私扫描。
- 记忆删除会清除原文和标签、仅保留无内容墓碑，并由底层存储回归测试验证。
- 将套件发布版本与各产品版本分离，允许同一套件发布不同产品版本的独立 ZIP。
- 为 Pages 静态资源增加 Catalog 版本标识，避免旧脚本缓存导致目录加载失败。
- 首页与产品详情页统一到 YangFan AI 个人网站的白色、浅蓝灰和品牌蓝视觉体系。
- 产品目录改为自动编号、响应式增长网格和每 9 项分批展示，后续新增产品无需重做首页。
- 首页卡片改为任务、产出和验证状态优先，完整技术资源保留在详情页与机器目录。
- 新增机器可读的`agent-catalog.json`和仓库级`AGENTS.md`。
- 新增可搜索、可筛选、可直接下载的 GitHub Pages 产品目录。
- 增加 Catalog 构建、契约校验和自动 Pages 发布工作流。
- 将公开账号和仓库链接统一为`yangfanai/public`。
- 将 Catalog 升级到 schema 1.1，增加 JSON Schema、固定版本入口、固定下载地址和发布 ZIP 的 SHA-256。
- 首页改为静态产品目录，关闭 JavaScript 时仍可读取全部十一个产品及真实链接。
- 提供十一个稳定产品详情页、`llms.txt`、`llms-full.txt`和覆盖详情页的 Sitemap。
- JavaScript 降级为搜索、筛选和复制增强，不再负责首屏产品渲染。
- 将 ZIP 构建改为字节可复现，并新增 tag、包版本、Catalog 摘要、Manifest 与实际归档的一致性发布闸门。
- CI 新增真实 JSON Schema 2020-12 校验、恶意 JSON-LD 文本和越界 package ID 负例。

## 1.0.0 - 2026-08-29

- 发布六个可独立安装的 Agent、Skill 和多智能体团队产品。
- 提供 Codex、OpenClaw 与 WorkBuddy 适配说明。
- 提供公共 Schema、隔离构建、SHA-256 校验和发布清单。
- 增加固定模板报告引擎与授信证据索引的脚本级测试。
- 完成独立只读验收并修复契约、证据完整性和独立复核状态问题。
