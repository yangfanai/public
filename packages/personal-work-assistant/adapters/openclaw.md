# OpenClaw 适配

将目录放入 OpenClaw 可加载的 Skill 或 Agent 工作区，并将 `SKILL.md` 与 `SOUL.md` 注入入口 Agent 指令。不要把本包的路径写死在提示词中；运行时路径由部署者配置。

为文件、浏览和消息工具分别声明能力。未声明的工具视为不可用，Agent 必须走降级路径，不能假设存在。
