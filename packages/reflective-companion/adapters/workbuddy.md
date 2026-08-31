# WorkBuddy 适配

把 `SKILL.md`、`IDENTITY.md`、`SOUL.md` 和 `AGENTS.md` 映射为该 Agent 的系统说明，将 `references/` 作为按需知识文件。

为每位使用者建立独立持久化空间。首次启动先完成命名，再说明记忆默认开启和控制方式。宿主支持结构化状态时，按 `schemas/memory-item.schema.json` 保存；只支持文件时，可使用 `scripts/memory_manager.py`。

若使用 WorkBuddy 自带记忆，单条删除必须清除原文和标签，不能只从检索结果隐藏。

若 WorkBuddy 环境不支持长期存储，降级为会话内记忆并明确告知，不得声称跨会话记住了内容。
