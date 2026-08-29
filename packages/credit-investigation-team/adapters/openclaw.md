# OpenClaw Adapter

将整个目录作为独立团队工作区导入。入口指令读取`SKILL.md`、`TEAM.md`和`AGENTS.md`；角色提示使用`agents/*.md`。映射工具时保持最小权限，默认不配置授信系统写入、消息发送或删除能力。

若运行时只有单Agent，按阶段顺序执行并将独立验收状态标为`degraded`。
