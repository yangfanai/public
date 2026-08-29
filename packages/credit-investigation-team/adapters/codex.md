# Codex Adapter

把`SKILL.md`作为Skill入口。支持子Agent时，按`TEAM.md`创建职责互斥的临时角色；不支持时由当前Agent按`AGENTS.md`分阶段执行，并明确独立复核为`degraded`而非冒充独立。

文件输出应写入用户指定的项目目录。任何外部发送、系统提交或删除仍服从Codex权限审批。
