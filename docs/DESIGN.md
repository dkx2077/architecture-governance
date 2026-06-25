# 设计说明

## 目标

提供一个宿主为 Codex、语言与框架无关、可渐进加载的架构治理工作流。编排器负责
任务分类、阶段门禁、上下文传递和结果汇总；四个专项 skill 各自只处理一个主要职责。

## 组件

| Skill | 主要职责 | 默认是否写代码 |
|---|---|---:|
| `architecture-governance` | 路由、阶段门禁、汇总、ADR 决策 | 否 |
| `codebase-analysis` | 只读建立项目地图与行为上下文 | 否 |
| `architecture-review` | 评估边界、依赖、质量属性和技术债 | 否 |
| `code-review-skill` | 审查变更、正确性、重复功能和复用机会 | 否 |
| `code-simplifier` | 在行为基线后执行小范围简化 | 仅明确授权时 |

## 为什么不使用 Codex MCP 自调用

本项目的主控本身就是 Codex；再通过 MCP 启动 Codex 会形成不必要的自调用层，
增加工具名、线程、沙箱和模型默认值耦合。因此本套件直接使用 Codex 当前仓库上下文。

## 为什么不是一个巨型 SKILL.md

Codex 对 skills 使用渐进式披露。一个巨型文件会把所有检查项同时加载，增加上下文噪声。
本项目保留五个独立 skill，由编排器只在对应阶段读取专项 `SKILL.md` 和必要 references。

## 编排方式

不存在依赖未公开接口的“函数式 skill 调用”。编排器使用稳定的文件契约：

1. 确定任务模式和权限。
2. 按路由表选择专项 skill。
3. 按需读取相邻专项 `SKILL.md`。
4. 把治理上下文传给专项阶段。
5. 接收统一结构的阶段结果。
6. 汇总并决定停止、规划或修改。
7. 验证并输出最终报告。

## 治理上下文

编排器维护以下概念性状态：

```text
GovernanceContext
├── scope
├── user_intent
├── write_authorized
├── repository_rules
├── working_tree_state
├── architecture_map
├── contracts
├── validation_commands
├── findings
├── uncertainties
├── adr_decision
└── change_and_validation_results
```

这不是必须序列化的文件，而是阶段间必须保持的一组信息。

## 子代理

Codex 当前支持显式子代理。本套件把它作为可选优化，而不是依赖：

- 只有仓库级或跨多个独立模块的审查才考虑；
- 最多使用少量只读子代理；
- 不设置子代理模型；
- 子代理继承当前权限；
- 小范围任务顺序执行更可靠；
- 父线程必须去重、交叉验证并汇总证据。

## 安全边界

- 未明确授权时不改代码。
- 不改变 Codex 模型、配置、sandbox 或 approval policy。
- 不执行破坏性 Git 操作。
- 不覆盖未提交改动。
- 不把“可能相似”直接判为可合并。
- 没有行为基线时，不做高风险简化。
