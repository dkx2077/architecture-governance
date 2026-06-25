# 编排契约

## GovernanceContext

阶段之间至少保持以下信息：

| 字段 | 含义 |
|---|---|
| `mode` | 当前任务模式 |
| `scope` | 文件、目录、模块、diff 或仓库范围 |
| `write_authorized` | 用户是否明确允许写代码 |
| `persist_report` | 是否要求写报告/ADR 文件 |
| `repo_rules` | 当前范围适用的 AGENTS.md 规则 |
| `working_tree` | 分支、基线、未提交改动摘要 |
| `architecture_map` | 入口、模块、边界、数据流、契约 |
| `existing_capabilities` | 已有工具、服务、实现和测试 |
| `validation_commands` | 已确认可用的定向和全量验证 |
| `findings` | 统一 finding 列表 |
| `uncertainties` | 尚未确认的假设和缺口 |
| `adr_decision` | 需要/建议/不需要及理由 |
| `changes` | 修改文件和行为保护说明 |
| `validation_results` | 命令、结果、失败和未运行原因 |

这些字段是概念契约，不要求创建 JSON 文件。

## 标准 Finding

```text
Finding
├── id
├── title
├── status: confirmed | probable | hypothesis
├── severity: critical | high | medium | low
├── confidence: high | medium | low
├── evidence: [file:line, ...]
├── scope
├── impact
├── root_cause
├── recommendation
├── alternatives
├── validation
└── source_skill
```

## 阶段输出

### codebase-analysis

必须返回：

- 范围；
- 架构地图；
- 核心流程与契约；
- 已有相关能力；
- 测试/验证入口；
- 不确定项；
- 建议的下一专项 skill。

### architecture-review

必须返回：

- 已评估的架构维度；
- 确认发现；
- 权衡；
- 技术债；
- ADR 判定输入；
- 建议优先级。

### code-review-skill

必须返回：

- 审查基线；
- 正确性和回归 findings；
- 重复/复用矩阵；
- 测试缺口；
- 是否可安全进入简化阶段。

### code-simplifier

计划模式返回：

- 候选；
- 行为保护；
- 分批顺序；
- 验证命令；
- 停止条件。

实施模式额外返回：

- 修改文件；
- 每批变更；
- 验证结果；
- 未解决风险。

## 降级行为

相邻专项 skill 无法读取时：

1. 不要伪装已执行该 skill。
2. 使用本文件的标准输出契约完成最小检查。
3. 在最终报告注明“专项 skill 加载失败，已按后备契约执行”。
4. 不因此放宽写入、测试或证据要求。
