# 上游适配分析

本项目阅读了以下来源的当前仓库快照，并重新实现为 Codex 原生技能。新实现不是简单
复制；它保留工作流思想，同时删除宿主专用接口和项目专用假设。

| 来源 | 快照 | 保留的长处 | 删除或改写的问题 |
|---|---|---|---|
| `robbyt/claude-skills` 的 `codebase-analysis` | `91fb7509317fac816b19c389e9d30b42be3266eb` | 只读分析、架构地图、迭代深入 | 原版由 Claude 通过固定 MCP 工具调用 Codex；删除自调用、`threadId` 和模型默认值假设 |
| `codenamev/ai-software-architect` 的 `architecture-review` | `da06075553551519846e1e61f8bbba9bf0962316` | 多视角、聚合、优先级、ADR、YAGNI | 原版依赖 Claude `Agent`、成员 YAML 和固定 `.architecture` 框架；改成通用审查维度与可选 Codex 子代理 |
| `awesome-skills/code-review-skill` | `1c8968729d065fe57043bdbfd00486b51f1580fe` | 分阶段审查、严重度、复用审查、语言无关反模式 | 删除 Claude `allowed-tools`、`WebFetch` 假设和大型语言指南绑定；聚焦治理场景的正确性、冗余和架构适配 |
| `getsentry/skills` 的 `code-simplifier` | `89a1f0105c5be12934bda2bcd01f58ab894976e2` | 保持功能、清晰优先、限制范围 | 删除 `CLAUDE.md` 和 JavaScript/React 特定规范；改为优先遵循 `AGENTS.md`、项目测试和语言自身约定 |

## 关键兼容性修正

### 1. 不写死工具名

Codex 的文件读取和命令工具在 CLI、IDE、app 或托管环境中的可见形式可能不同。
skill 描述任务和安全边界，不写死 Claude 的 `Read/Grep/Glob/Bash/WebFetch/Agent`。

### 2. 不设置模型

所有 `SKILL.md`、`agents/openai.yaml` 和插件清单都没有模型字段，也不推荐具体模型。
使用者现有 Codex 配置保持不变。

### 3. 不使用 MCP 自调用

MCP 适合把外部系统接入 Codex。当前仓库分析不需要 Codex 再启动另一个 Codex 会话。

### 4. 渐进式披露

主编排器仅按路由读取对应 sibling skill 和必要 references，避免一次加载全部检查项。

### 5. 明确写入授权

原始架构审查可直接写报告，简化器可直接改代码。新套件区分：

- 只读分析；
- 计划；
- 明确授权的实现；
- 用户要求持久化时才写报告或 ADR。

## 来源

- https://github.com/robbyt/claude-skills
- https://github.com/codenamev/ai-software-architect
- https://github.com/awesome-skills/code-review-skill
- https://github.com/getsentry/skills

许可详情见根目录 `THIRD_PARTY_NOTICES.md`。
