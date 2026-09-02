# Customer Follow-up Runtime Guide

## Entrypoints

- 通用运行时读取根目录 SKILL.md。
- WorkBuddy 原生 Agent 使用 agents/customer-follow-up.md。
- WorkBuddy 安装时同时复制 skills 目录中的两个内嵌 Skill。

## Memory Gate

1. 先从当前材料提取候选记忆。
2. 输出新增、修改、冲突和删除的变更预览。
3. 仅在用户确认，或项目已明确启用自动更新规则时写入项目记忆。
4. 用户要求更正或删除时优先执行，并避免保留敏感原文。

## External Action Gate

发送消息、修改 CRM、报价、签约和承诺交付不属于默认权限。先展示拟执行内容、对象和影响，再遵循宿主授权流程。

## Review Status

同一 Agent 的交付前检查标记为 self_check。只有未参与成果生产的执行主体才能标记 independent。
