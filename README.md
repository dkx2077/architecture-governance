# Codex 架构治理套件

这是一个面向 **OpenAI Codex** 的通用架构治理项目，包含一个编排 skill 和四个专项 skill：

```text
plugin/skills/
├── architecture-governance/   # 通用编排器
├── codebase-analysis/         # 只读理解代码库
├── architecture-review/       # 架构质量与 ADR 审查
├── code-review-skill/         # 变更、重复功能与复用审查
└── code-simplifier/           # 行为保持式简化
```

本项目针对 Codex 重新实现，不要求 Claude Code、Claude 的 `Agent` 工具、
Codex MCP 自调用或固定 MCP 工具前缀。所有主要提示词均使用中文；项目没有设置、
覆盖或建议切换 Codex 模型。

## 核心设计

1. **先理解，后判断，最后才修改。**
2. **按任务路由，不机械运行全部 skill。**
3. **专项 skill 通过标准输入/输出契约协作，而不是依赖未公开的“skill 调用 API”。**
4. **编排器按需读取相邻专项 skill 的 `SKILL.md`，保留 Codex 的渐进式披露。**
5. **默认只读。** 用户明确要求修改时，先建立行为基线，再执行最小改动。
6. **证据优先。** 每个确认结论应包含文件路径，能定位行号时提供行号。
7. **不改变模型与 Codex 配置。**
8. **不通过 MCP 再调用 Codex 自己。** MCP 仅适合外部系统上下文，不是本套件运行前提。

## 推荐安装方式

### 方式 A：直接安装 skills

适合个人或仓库内快速使用，不依赖插件目录：

```bash
python scripts/install.py --scope user
```

安装到指定仓库：

```bash
python scripts/install.py --scope repo --target /path/to/repository
```

预演而不写入：

```bash
python scripts/install.py --scope user --dry-run
```

安装器只复制 skill 文件，不修改 Codex 模型、`config.toml` 或现有 `AGENTS.md`。

### 方式 B：作为本地 Codex 插件

本项目根目录已经是一个本地 marketplace：

```bash
codex plugin marketplace add /absolute/path/to/codex-architecture-governance-suite
```

重启 Codex 后，在插件目录中选择“Codex 架构治理（本地）”，再安装
`codex-architecture-governance`。插件清单位于：

```text
plugin/.codex-plugin/plugin.json
```

### 方式 C：仓库内托管

也可以把 `plugin/skills/` 中的五个目录复制到目标仓库：

```text
<repo>/.agents/skills/
```

然后把 `templates/AGENTS.architecture-governance.md` 中适用的规则合并到仓库根目录
`AGENTS.md`。不要盲目覆盖已有项目规则。

## 验证

```bash
python scripts/validate.py
python -m unittest discover -s tests -v
```

验证器检查：

- 五个 skill 的目录和 front matter；
- `name` 与目录一致；
- 相对 Markdown 链接是否存在；
- 插件和 marketplace JSON；
- 是否误引入 Codex MCP 自调用、Claude 专用接口或模型覆盖；
- 每个 skill 是否存在 `agents/openai.yaml`。

## 使用入口

完整架构治理：

```text
$architecture-governance

对当前仓库进行只读架构体检。重点检查模块边界、依赖方向、重复功能、
现有工具函数复用、技术债和 ADR 必要性。每个确认问题必须给出文件路径。
```

新功能预检：

```text
$architecture-governance

在实现“导出审计日志”前，先检查仓库是否已有相同能力、可复用工具、
相关契约和架构边界。先给复用/扩展/新建判断，不要立即改代码。
```

安全重构：

```text
$architecture-governance

检查当前分支相对 main 的重复逻辑。用户授权修改代码；先建立测试或烟雾验证基线，
再按最小批次合并重复实现，保持公开 API 和外部行为不变。
```

专项 skill 也可显式独立调用：

```text
$codebase-analysis
$architecture-review
$code-review-skill
$code-simplifier
```

子 skill 默认关闭隐式触发，避免与编排器竞争；显式调用仍然可用。

## 文档

- [安装说明](docs/INSTALLATION.md)
- [设计说明](docs/DESIGN.md)
- [使用示例](docs/USAGE_EXAMPLES.md)
- [上游适配分析](docs/UPSTREAM_ANALYSIS.md)
- [编排设计 ADR](docs/ADR-0001-codex-native-orchestration.md)
- [第三方声明](THIRD_PARTY_NOTICES.md)

## 兼容性原则

本项目依赖的是 Codex 已公开的基础能力：读取仓库、运行受权限约束的命令、
使用 skills，以及在可用时显式使用子代理。它不写死某个模型、某个 MCP 工具前缀、
Claude 工具名或某个语言/框架。

## 许可证

本项目采用 Apache License 2.0。上游灵感来源和许可信息见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
