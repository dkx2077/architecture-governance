# 使用示例

## 仓库级只读体检

```text
$architecture-governance

对当前仓库做一次完整但只读的架构治理审查。识别入口、模块边界、依赖方向、
核心数据流、重复能力、技术债和 ADR 缺口。确认结论提供 file:line；
不能确认的内容列入假设，不要修改文件。
```

典型路由：

```text
codebase-analysis
  → architecture-review
  → code-review-skill（冗余专项）
  → 汇总；code-simplifier 只给候选计划
```

## 新功能预检

```text
$architecture-governance

准备新增“批量导入用户”功能。先搜索现有导入、解析、校验、事务和错误处理能力，
判断应该复用、扩展还是新建。评估是否跨越架构边界、是否需要 ADR。
只输出方案，不修改代码。
```

## 当前 diff 审查

```text
$architecture-governance

审查当前分支相对 main 的改动。优先找行为回归、重复工具函数、边界违规、
遗漏测试和不必要抽象。按严重度排序，只报告可操作问题。
```

## 修改并简化

```text
$architecture-governance

用户授权修改。只处理 src/orders/ 与 tests/orders/ 中已确认的重复映射逻辑。
保持公开 API 和序列化格式不变；先运行相关测试，再小批修改并重复验证。
```

## 直接使用专项 skill

```text
$codebase-analysis
只梳理认证请求从入口到会话持久化的完整路径，不做改进建议。
```

```text
$architecture-review
基于现有项目地图审查 payments 模块的边界和依赖方向，不修改代码。
```

```text
$code-review-skill
审查当前未提交改动，重点检查是否重复实现了已有 validator 或 mapper。
```

```text
$code-simplifier
用户授权修改。只简化刚修改的两个文件；行为、异常语义和公开 API 必须保持不变。
```
