# 安装与首次运行

将本目录整体安装为一个独立 Skill。首次运行时向宿主智能体发送：

```text
请加载 deliverable-reviewer。以后我提供原始任务、成果和材料时，按 SKILL.md 执行 review-only、review-and-return 或 review-repair。严格报告审查者、作者和修复者的角色关系；单 Agent 环境不能把自检称为独立验收。授信调查和贷后检查默认 review-only。不要依赖任何其他包。
```

验证方式：提供一份需求和草稿，要求 `review-and-return`。预期得到结构化 `review-report` 和退回修改单，而不是直接覆盖草稿。
