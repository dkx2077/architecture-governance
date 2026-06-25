# 第三方声明

本项目是面向 Codex 的独立重写实现。工作流设计参考了以下开源项目；它们不是运行时依赖，
本项目也没有把这些仓库作为子模块或安装依赖打包。

## robbyt/claude-skills

- 来源：https://github.com/robbyt/claude-skills
- 参考文件：`plugins/codex/skills/codebase-analysis/SKILL.md`
- 审查快照：`91fb7509317fac816b19c389e9d30b42be3266eb`
- 仓库 README 声明许可证为 MIT。
- 采用的方法论：只读代码库分析、结构映射、逐步深入。
- 主要改写：删除 Claude→Codex MCP 委托、固定工具前缀、线程参数和模型默认值假设。

## codenamev/ai-software-architect

- 来源：https://github.com/codenamev/ai-software-architect
- 参考文件：`skills/architecture-review/SKILL.md` 及其编排 ADR
- 审查快照：`da06075553551519846e1e61f8bbba9bf0962316`
- `mcp/package.json` 声明许可证为 MIT。
- 采用的方法论：多视角架构审查、跨视角聚合、ADR 和务实性判断。
- 主要改写：删除 Claude `Agent`、成员配置和项目专属 `.architecture` 框架要求。

## awesome-skills/code-review-skill

- 来源：https://github.com/awesome-skills/code-review-skill
- 参考文件：`SKILL.md`、通用代码质量资料
- 审查快照：`1c8968729d065fe57043bdbfd00486b51f1580fe`
- 许可证：MIT，Copyright (c) 2025 tt-a1i。
- 采用的方法论：分阶段审查、严重度、可复用能力搜索和可操作反馈。
- 许可文本见 [`third_party/licenses/MIT.txt`](third_party/licenses/MIT.txt)。

## getsentry/skills

- 来源：https://github.com/getsentry/skills
- 参考文件：`skills/code-simplifier/SKILL.md`
- 审查快照：`89a1f0105c5be12934bda2bcd01f58ab894976e2`
- 许可证：Apache License 2.0。
- Copyright 2025 Functional Software, Inc. dba Sentry。
- 采用的方法论：保持行为、清晰优先、避免过度简化、限制修改范围。
- 许可文本见 [`third_party/licenses/Apache-2.0.txt`](third_party/licenses/Apache-2.0.txt)。

## 修改说明

本套件中的五个 `SKILL.md` 及配套 references/assets 均已重新组织和中文重写，主要修改包括：

- 改为 Codex 直接读取当前仓库，不要求外部宿主通过 MCP 调用 Codex；
- 删除 Claude 专用工具名、权限声明和项目规则文件假设；
- 删除固定模型和模型切换建议；
- 增加统一阶段契约、证据标准、写入授权、安全门禁和验证循环；
- 将语言/框架专用规则改为通用架构治理规则；
- 将四个专项能力置于一个 Codex 原生编排器下按需加载。

第三方项目名称和商标仅用于来源说明。完整项目许可证见根目录
[`LICENSE`](LICENSE)。
