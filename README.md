# Public Agent Suite

[![CI](https://github.com/yangfanai/public/actions/workflows/ci.yml/badge.svg)](https://github.com/yangfanai/public/actions/workflows/ci.yml)
[![Pages](https://github.com/yangfanai/public/actions/workflows/pages.yml/badge.svg)](https://yangfanai.github.io/public/)
[![Release](https://img.shields.io/github/v/release/yangfanai/public)](https://github.com/yangfanai/public/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

面向公开分享的独立智能体产品目录，当前收录十一个产品并可持续扩展。每个产品都可以单独安装、单独运行并完成其承诺的工作；组合安装只提供可选增强，不形成硬依赖。

最新可安装 ZIP 请从[GitHub Releases](https://github.com/yangfanai/public/releases/latest)下载。仓库中的`packages/`保存可审查源码，发布附件由固定构建脚本从源码生成。

## Unified Entry

- 用户浏览入口：[Yangfan Public Agent Catalog](https://yangfanai.github.io/public/)
- Agent 机器入口：[Pages JSON Catalog](https://yangfanai.github.io/public/agent-catalog.json)
- 字段契约：[JSON Schema](https://yangfanai.github.io/public/agent-catalog.schema.json)
- 轻量发现入口：[llms.txt](https://yangfanai.github.io/public/llms.txt)（社区约定，不替代 JSON Catalog）
- 源仓库 Catalog：[agent-catalog.json](https://raw.githubusercontent.com/yangfanai/public/main/agent-catalog.json)
- 仓库导航规则：[`AGENTS.md`](AGENTS.md)

其他 Agent 应先读取`agent-catalog.json`，按`category`、`kind`、`use_when`、`capabilities`和`outputs`选择最小充分产品，再读取`entrypoint_raw_pinned`。下载时优先使用`download_pinned`并核对`integrity.archive_sha256`。不要递归加载整个仓库，也不要把安装视为任何权限授权。

Pages 首页在首个 HTML 响应中静态包含全部产品，因此无 JavaScript 抓取器也能读取名称、用途、版本入口和下载链接。每个产品另有稳定详情页；JavaScript 只用于搜索、筛选、分批展示和复制增强。产品数量、首页编号与统计文案均由 Catalog 自动生成。版本 URL 不等同于不可变发布，复现性以发布的 SHA-256 为准。

## Categories

目录首先按用户要完成的工作分类，再以 Skill、Agent 或 Multi-agent team 作为产品形态进行二次筛选。

| 场景分类 | 说明 |
|---|---|
| 任务协作 | 需求澄清、任务规划和通用工作执行 |
| 研究与决策 | 来源核验、结构化研究和重要选择比较 |
| 报告与文档 | 固定模板、材料映射和正式成果生成 |
| 审查与风险 | 完整性检查、证据复核和专业风险分析 |
| 关系与记忆 | 客户上下文、长期对话和连续行动 |

## Products

| Package | 中文名称 | 形态 | 独立交付物 |
|---|---|---|---|
| `requirement-clarifier` | 需求澄清与任务编译器 | Skill | 任务卡、待补信息、可逆假设 |
| `deliverable-reviewer` | 成果验收与质量复核器 | Skill | 验收报告、问题清单、复核结论 |
| `personal-work-assistant` | 通用个人工作助理 | Agent | 日常工作成果、任务状态和确认清单 |
| `decision-advisor` | 重大决策分析助手 | Agent | 情景化决策备忘录和验证动作 |
| `template-report-generator` | 固定模板报告生成器 | Skill | 报告配置、正式报告和异常清单 |
| `workbuddy-deep-research` | WorkBuddy 深度研究 | Skill | 研究计划、带来源简报和限制说明 |
| `workbuddy-fixed-report` | WorkBuddy 固定报告生成 | Skill | 同结构可编辑报告和资料映射 |
| `workbuddy-result-review` | WorkBuddy 结果检查 | Skill | 分级问题清单和未验证项 |
| `customer-follow-up` | 带项目记忆的客户跟进智能体 | Agent | 客户上下文、拜访简报和记忆变更预览 |
| `credit-investigation-team` | 授信调查与报告辅助团队 | Multi-agent team | 授信调查报告及完整证据底稿 |
| `reflective-companion` | 长期自我探索伙伴 | Agent | 持续记忆、引导式探索和可复盘行动 |

## Distribution Rule

- `packages/<name>/` 是产品源目录。
- `shared-core/` 只用于开发维护，发布包不得引用该目录。
- `scripts/build_packages.py` 将每个产品复制到隔离目录、检查跨包引用并生成独立 ZIP。
- `dist/` 中每个 ZIP 都应在空目录内通过自己的测试。

## Quick Validation

```bash
python3 -m pip install --requirement requirements-validation.txt
python3 scripts/validate_packages.py
python3 scripts/validate_schema.py
python3 scripts/build_catalog.py
python3 scripts/build_packages.py
python3 -m unittest discover -s tests -p 'test_*.py'
```

## Runtime Support

核心说明保持运行时中立。每个产品分别提供 Codex、OpenClaw 和 WorkBuddy 映射说明；适配文件不能改变核心职责、证据要求和质量门。

## Release Artifacts

`dist/`包含十一个可单独分发的 ZIP、`SHA256SUMS.txt`和`release-manifest.json`。每个 ZIP 解压后只有一个产品根目录，已内嵌自身所需的 Schema、模板、示例、测试和运行时适配说明。ZIP 使用排序路径、固定时间戳、规范化且保留可执行语义的权限和无压缩写入，保证同一源码跨次构建得到相同字节；发布工作流还会阻断 tag、套件版本、产品版本、Catalog 摘要与实际 ZIP 不一致的发布。

测试范围和限制见`VALIDATION.md`。提示词型产品的场景文件属于契约测试，不等同于真实模型前向执行；固定报告引擎和授信证据校验器包含可重复运行的脚本级行为测试。
