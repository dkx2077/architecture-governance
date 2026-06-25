# 只读命令与回退

先使用当前环境已经提供的文件读取和搜索能力。以下命令仅在 shell 可用且符合当前
sandbox 时使用。

## 文件清单

优先：

```bash
git ls-files
```

其次：

```bash
rg --files
```

POSIX 回退：

```bash
find . -type f
```

PowerShell 回退：

```powershell
Get-ChildItem -Recurse -File
```

## 文本搜索

优先：

```bash
rg -n "pattern" path/
```

POSIX 回退：

```bash
grep -RIn -- "pattern" path/
```

PowerShell 回退：

```powershell
Get-ChildItem path -Recurse -File | Select-String -Pattern "pattern"
```

## Git 状态与历史

```bash
git status --short
git branch --show-current
git diff --stat
git log --oneline -20
```

只在用户指定基线且 ref 存在时比较：

```bash
git diff --name-status <base>...HEAD
```

## 禁止用于只读分析

- `git reset`
- `git clean`
- `git checkout -- <file>`
- `git restore`
- 删除、移动或格式化文件的命令；
- 安装依赖；
- 生成或迁移数据；
- 启动 Codex 子进程；
- 改变 Codex 配置或权限。

命令失败时换用回退或直接读取，不要为了分析扩大权限。
