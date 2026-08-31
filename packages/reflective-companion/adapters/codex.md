# Codex 适配

将整个目录作为 Skill 或独立项目导入。入口读取 `SKILL.md`，人格读取 `IDENTITY.md` 和 `SOUL.md`，运行规则读取 `AGENTS.md`。

为每位使用者选择一个独立、可写且不进入源码仓库的数据目录，然后运行：

```bash
python3 scripts/memory_manager.py --root <user-data-dir> init
```

初始身份必须保持未命名。获得使用者命名后再执行 `set-name`。不要把运行时数据放进 Skill 目录、Git 工作树或公开输出。

若改用 Codex 环境自己的记忆实现，单条删除也必须清除原文和标签，不能只从检索结果隐藏。

Codex 文件工具不可用时，可以继续当前会话，但必须说明长期记忆未持久化。
