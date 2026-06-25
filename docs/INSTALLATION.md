# 安装说明

## 1. 直接安装到个人 skills 目录

```bash
python scripts/install.py --scope user
```

默认目标：

```text
$HOME/.agents/skills/
```

安装器遇到同名目录时默认拒绝覆盖。确认这些目录是旧版本后，可使用：

```bash
python scripts/install.py --scope user --force
```

## 2. 安装到指定仓库

```bash
python scripts/install.py --scope repo --target /path/to/repo
```

目标位置：

```text
/path/to/repo/.agents/skills/
```

复制 AGENTS 模板但不覆盖现有文件：

```bash
python scripts/install.py \
  --scope repo \
  --target /path/to/repo \
  --copy-agents-template
```

模板会写为：

```text
/path/to/repo/AGENTS.architecture-governance.template.md
```

请人工审查并合并到实际 `AGENTS.md`。

## 3. 本地插件 marketplace

项目根目录包含：

```text
.agents/plugins/marketplace.json
plugin/.codex-plugin/plugin.json
```

添加本地 marketplace：

```bash
codex plugin marketplace add /absolute/path/to/codex-architecture-governance-suite
```

随后重启 Codex，在插件目录中安装该插件。该插件不包含 `.mcp.json`、hooks 或外部
应用依赖。

## 4. 手工复制

个人范围：

```bash
mkdir -p ~/.agents/skills
cp -R plugin/skills/* ~/.agents/skills/
```

仓库范围：

```bash
mkdir -p /path/to/repo/.agents/skills
cp -R plugin/skills/* /path/to/repo/.agents/skills/
```

## 5. 验证发现

在 Codex 中运行 `/skills`，应看到：

- `architecture-governance`
- `codebase-analysis`
- `architecture-review`
- `code-review-skill`
- `code-simplifier`

显式输入 `$architecture-governance` 可启动编排器。

## 6. 权限建议

- 架构体检、代码库理解和审查任务使用只读权限。
- 只有用户明确要求修改时，才允许写入工作区。
- 不要为了使用本套件切换到 `danger-full-access`。
- 不要更改 Codex 模型或模型配置。
- 不要自动覆盖用户未提交的改动。
