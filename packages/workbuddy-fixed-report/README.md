# WorkBuddy Fixed Report

一个面向周期性汇报的轻量 Skill：先学习用户提供的日报、周报或固定报告模板，再把笔记、聊天记录、文件和数据映射到同一结构，生成新的可编辑报告。

## 与固定模板报告生成器的区别

本包适合在 WorkBuddy 等宿主中直接读取真实文件并模仿模板，流程短、依赖宿主文档能力。仓库中的 template-report-generator 则包含确定性脚本、字段配置和审计产物，适合需要可重复执行与严格来源索引的流程。

## 快速使用

把模板和事实材料交给宿主，然后说明报告周期、接收对象和目标格式。例如：

    使用 workbuddy-fixed-report，参考本周周报模板，把会议纪要和项目记录整理成下周一提交的 Word 周报。
    原模板和输入文件不能修改；没有材料支持的栏目写“待补充”。

核心入口是 [SKILL.md](SKILL.md)，资料映射表见 [templates/material-mapping.md](templates/material-mapping.md)。

## 安装

- WorkBuddy：把目录复制到 WorkBuddy 的 skills 目录，并保留目录名 workbuddy-fixed-report。
- Codex 或 OpenClaw：将本目录作为独立 Skill 导入；Word、Excel 或其他文件渲染由宿主工具提供。

安装不会自动授予文件读取、文件写入或外部发送权限。

## 边界

- 不覆盖模板和原始资料。
- 不补写没有依据的进展、数字或结论。
- 冲突信息保留来源并标记待确认。
- 无法生成目标格式时，明确说明并提供可编辑降级格式。

许可证：MIT。
