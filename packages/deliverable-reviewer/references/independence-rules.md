# 独立性规则

| 场景 | independence_status | 可用表述 |
|---|---|---|
| 作者检查自己的草稿 | `self_check` | “自检完成” |
| 同一单 Agent 分阶段审查和修复 | `not_independent` | “分阶段复核完成，非独立验收” |
| 未参与撰写和修复的人或 Agent 复核 | `independent` | “独立验收通过/有条件通过” |
| 不知道是否参与过撰写 | `unknown` | “独立性未确认” |

`review-repair` 至少要记录审查、修复和复审三阶段。只有复审者独立于作者和修复者时，第二轮结果才能标为 `independent`。
