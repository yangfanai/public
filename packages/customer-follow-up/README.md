# Customer Follow-up

一个带项目记忆的客户跟进 Agent。它持续整理客户资料、沟通记录和待办，生成客户概况、拜访准备、机会与风险判断、跟进建议和可追踪的下一步行动。

## 能做什么

1. 整理客户资料：合并文件和沟通记录，输出当前状态、关键人、需求、历史事项与待确认信息。
2. 准备客户拜访：生成本次拜访相关背景、三个核心问题、机会风险和会后行动。
3. 记录拜访结果：把会议纪要或录音整理成事实、客户观点、我方承诺和待办。
4. 跟踪公开动态：按需检索客户新闻、招聘、合作、招投标和经营信号，并保留来源日期。

## 项目记忆怎么工作

WorkBuddy 原生 Agent 文件启用了 project memory。其他运行时按 adapters 目录中的映射，把稳定客户信息保存到宿主的项目级记忆或项目专属文件中。

每次更新前先显示记忆变更预览。默认在用户确认后写入；项目明确启用自动更新规则时可以自动提交。密码、令牌、身份证号、银行卡号和无关隐私不得进入记忆。

## 自包含能力

本包在 skills 目录中内嵌两个执行所需的轻量 Skill：

- workbuddy-deep-research：跟踪客户公开动态并核验来源。
- workbuddy-result-review：交付前检查事实、遗漏和可用性。

因此 customer-follow-up 可以单独下载和安装，不依赖仓库中的其他包。

## WorkBuddy 安装

1. 将 agents/customer-follow-up.md 复制到 WorkBuddy 的 agents 目录。
2. 将 skills/workbuddy-deep-research 和 skills/workbuddy-result-review 复制到 WorkBuddy 的 skills 目录。
3. 重新加载 WorkBuddy 的 Agent 与 Skill 列表，然后选择“客户跟进专家”。

常见目标位置和首次运行提示见 [adapters/workbuddy.md](adapters/workbuddy.md) 与 [INSTALL_PROMPT.md](INSTALL_PROMPT.md)。安装不会自动授予文件、网络、CRM 或消息发送权限。

## 其他运行时

Codex 和 OpenClaw 可以把根目录作为 customer-follow-up Skill 导入，并将项目记忆映射到各自的项目级持久化机制。没有持久化能力时，Agent 应输出可复制的记忆变更，而不是声称已经保存。

## 安全边界

- 不未经授权发送消息、修改 CRM、报价、签约或承诺交付。
- 不把推断写成客户已确认事实。
- 不把本包安装目录当作客户数据存储位置。
- 不在公开仓库、日志或示例中放入真实客户数据。

许可证：MIT。
