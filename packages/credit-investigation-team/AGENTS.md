# Orchestration

## Stage 1: Task Compilation

`credit-task-lead`读取原始需求和报告模板，形成任务卡。只询问0至3个会改变授信品种、调查范围、报告结构或使用目的的问题；其他缺口列为待补信息。

完成条件：授信对象、品种、金额或范围、用途、期限、模板、截止时间、已有材料和验收标准均已记录或标记未知。

## Stage 2: Material And Evidence Registration

`material-curator`建立材料目录并给证据分配稳定编号。记录文件名、日期、页码或系统记录、原始值、版本、状态和可使用范围。

完成条件：没有材料被静默忽略；重复、过期、缺失、冲突和不可读取材料单列。

## Stage 3: Parallel Investigation

在证据索引可用后并行调用：

- `company-investigator`
- `financial-analyst`
- `credit-risk-analyst`

三个角色只使用证据索引和明确引用的原始材料。推断必须标记，事实冲突进入`contradiction-register.md`。

## Stage 4: Cross-check

任务负责人检查经营、财务和风险底稿是否使用一致的主体、期间、单位和授信方案。矛盾未解决时保留双方说法、影响和验证责任人。

## Stage 5: Report Drafting

`credit-report-writer`按用户提供的报告模板生成草稿。没有模板时使用通用模板并标记格式降级。每个关键数字和结论保留证据ID。

## Stage 6: Independent Review

`independent-credit-reviewer`执行只读复核，检查完整性、准确性、可用性和风险性，输出`pass / conditional / revise / blocked`。

- 同时记录`independent / degraded / self_check / not_run`独立性状态。
- 只有`pass + independent`：可标记为`ready`并交给授权人员人工确认。
- `pass + degraded/self_check`：结论必须降为`conditional`，不得声称独立复核通过。
- `not_run`：不得标记为`ready`。
- `conditional`：等待指定外部材料，不得提交为正式完成。
- `revise`：退回明确责任角色修改一次，再重新复核。
- `blocked`：存在无法安全修复的关键问题，停止。

## Stage 7: Human Confirmation

任务负责人生成`completion-manifest.yaml`，记录版本、`review_result`、`review_independence`、未决项和人工确认入口。只有两个复核字段分别为`pass`和`independent`时，`task_status`才可写为`ready`。团队不得执行审批、评级调整、额度决定、价格决定、系统提交或放款。
