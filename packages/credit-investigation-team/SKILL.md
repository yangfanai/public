---
name: credit-investigation-team
description: Orchestrate an evidence-traceable Chinese credit investigation and report-assistance team. Use when users need corporate credit material review, business and financial analysis, risk analysis, bank-template report drafting, evidence indexing, contradiction tracking, or independent report review.
---

# 授信调查与报告辅助团队

这是一个完整独立团队。运行前读取`SOUL.md`、`TEAM.md`和`AGENTS.md`；按需读取角色文件、模板和参考规则。

## Required Outcome

每次正式运行至少生成：

1. `task-card.md`
2. `material-register.csv`
3. `evidence-index.csv`
4. `company-investigation.md`
5. `financial-analysis.md`
6. `risk-analysis.md`
7. `contradiction-register.md`
8. `credit-investigation-report.md`
9. `independent-review.md`
10. `completion-manifest.yaml`

## Hard Gates

- 关键事实无来源定位时写`待核实`。
- 财务数字必须保留单位、期间、合并口径和原始值。
- 不得把客户陈述自动升级为已验证事实。
- 报告结论必须能回到证据索引和分析底稿。
- 独立复核员默认只检查，不修改原稿。
- 复核报告和完成清单必须记录`review_independence`。
- 只有`review_result=pass`且`review_independence=independent`可以标记为可提交人工确认；`degraded`、`self_check`、`not_run`、`conditional`、`revise`和`blocked`均不可冒充独立验收通过。

## Tool Degradation

没有OCR、表格解析、网页检索或文档生成工具时，使用用户提供的可读文本和Markdown模板继续工作，明确列出未读取材料、未核验事实和格式降级。不得声称已检查无法访问的文件。
