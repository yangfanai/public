# WorkBuddy Result Review

一个轻量交付前检查 Skill，用于研究报告、文档、表格和智能体输出。它先对照任务和资料，再检查数字、日期、单位、遗漏、文件可用性与交付边界，最后按必须修改、需要确认、可以优化三档给出问题清单。

## 与成果验收与质量复核器的区别

本包适合 WorkBuddy 中的快速通用检查，规则短、可直接附加在工作流末端。仓库中的 deliverable-reviewer 提供更完整的复核模式、角色独立性契约和修复闭环，适合正式验收流程。

## 快速使用

同时提供原始要求、待检查成果和支持材料。例如：

    使用 workbuddy-result-review 检查这份行业研究报告。
    只检查，不改文件；重点核对关键数字、发布日期、引用来源和是否回答了原始问题。

核心入口是 [SKILL.md](SKILL.md)，输出模板见 [templates/review-report.md](templates/review-report.md)。

## 安装

- WorkBuddy：把目录复制到 WorkBuddy 的 skills 目录，并保留目录名 workbuddy-result-review。
- Codex 或 OpenClaw：将目录作为独立 Skill 导入。

安装不会自动授予文件、网络或修改权限。用户只要求检查时，不能擅自改写成果。

## 边界

- 无法验证的检查项必须明确标记。
- 自检不能冒充独立验收。
- 修复时保留原始文件并生成新版本。
- 不用表达流畅度替代事实、计算和来源检查。

许可证：MIT。
