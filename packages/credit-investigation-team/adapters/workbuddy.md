# WorkBuddy Adapter

创建一个主任务角色并导入`SKILL.md`和`AGENTS.md`，再把`agents/*.md`映射为专业角色。共享文件仅限任务目录中的模板和本次材料；独立复核角色只读初稿及底稿。

未配置OCR、表格或Word能力时，输出Markdown底稿、未读取材料清单和格式降级说明。

若运行时不能让未参与初稿的独立角色复核，仍可完成分阶段自检，但必须把`review_independence`记录为`degraded`或`self_check`，并将最终状态保持为`conditional`。
