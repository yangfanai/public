# WorkBuddy 适配

把文件安装到当前用户的 WorkBuddy 配置目录：

    ~/.workbuddy/agents/customer-follow-up.md
    ~/.workbuddy/skills/workbuddy-deep-research/SKILL.md
    ~/.workbuddy/skills/workbuddy-result-review/SKILL.md

对应源文件分别位于本包的 agents 和 skills 目录。重新加载 WorkBuddy 后选择“客户跟进专家”；原生 Agent frontmatter 已设置 memory: project。

如果同名 Skill 已存在，先比较内容再决定是否替换。不要覆盖用户已定制的版本。
