#!/usr/bin/env python3
"""验证 Codex 架构治理套件的结构、元数据和安全约束。"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = PROJECT_ROOT / "plugin"
SKILLS_ROOT = PLUGIN_ROOT / "skills"

REQUIRED_SKILLS = {
    "architecture-governance",
    "codebase-analysis",
    "architecture-review",
    "code-review-skill",
    "code-simplifier",
}

FORBIDDEN_SKILL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("固定 MCP 工具前缀", re.compile(r"mcp__")),
    ("Codex MCP 自调用", re.compile(r"codex\s+mcp-server", re.IGNORECASE)),
    ("Claude allowed-tools 元数据", re.compile(r"allowed-tools\s*:", re.IGNORECASE)),
    ("Claude 项目规则文件耦合", re.compile(r"\bCLAUDE\.md\b")),
    ("Claude Agent 工具调用", re.compile(r"Agent\s*\(\s*\{")),
    ("模型覆盖字段", re.compile(r"(?m)^\s*model\s*:")),
    ("固定模型名称", re.compile(r"\bgpt-\d", re.IGNORECASE)),
    ("危险绕过沙箱参数", re.compile(r"dangerously-bypass|dangerouslyDisableSandbox", re.IGNORECASE)),
)

MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+['\"][^'\"]*['\"])?\)")


@dataclass(frozen=True)
class FrontMatter:
    name: str
    description: str
    raw: dict[str, str]


def parse_front_matter(path: Path) -> FrontMatter:
    """解析本项目使用的简单 YAML front matter，不依赖第三方包。"""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("文件必须以 '---' 开始")

    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration as exc:
        raise ValueError("缺少 front matter 结束分隔符") from exc

    data: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            raise ValueError("front matter 仅允许顶层标量字段")
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"无法解析 front matter 行：{line!r}")
        data[key.strip()] = value.strip().strip("'\"")

    name = data.get("name", "")
    description = data.get("description", "")
    if not name:
        raise ValueError("缺少 name")
    if not description:
        raise ValueError("缺少 description")
    return FrontMatter(name=name, description=description, raw=data)


def walk_values(value: Any) -> Iterable[Any]:
    yield value
    if isinstance(value, dict):
        for item in value.values():
            yield from walk_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk_values(item)


def validate_json(errors: list[str]) -> None:
    manifest_path = PLUGIN_ROOT / ".codex-plugin" / "plugin.json"
    marketplace_path = PROJECT_ROOT / ".agents" / "plugins" / "marketplace.json"

    for path in (manifest_path, marketplace_path):
        if not path.is_file():
            errors.append(f"缺少 JSON 文件：{path.relative_to(PROJECT_ROOT)}")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"JSON 无效：{path.relative_to(PROJECT_ROOT)}：{exc}")

    if not manifest_path.is_file():
        return

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return

    if manifest.get("name") != "codex-architecture-governance":
        errors.append("plugin.json 的 name 必须是 codex-architecture-governance")
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", str(manifest.get("version", ""))):
        errors.append("plugin.json 的 version 必须是语义化版本")
    if manifest.get("skills") != "./skills/":
        errors.append("plugin.json 的 skills 必须指向 ./skills/")
    if any(isinstance(v, str) and re.search(r"\bgpt-\d", v, re.IGNORECASE) for v in walk_values(manifest)):
        errors.append("plugin.json 不得包含固定模型名称")
    if any(isinstance(v, dict) and "model" in v for v in walk_values(manifest)):
        errors.append("plugin.json 不得包含 model 字段")

    skills_path = PLUGIN_ROOT / str(manifest.get("skills", ""))
    if not skills_path.is_dir():
        errors.append("plugin.json 指向的 skills 目录不存在")

    if marketplace_path.is_file():
        try:
            marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        entries = marketplace.get("plugins")
        if not isinstance(entries, list) or not entries:
            errors.append("marketplace.json 必须包含非空 plugins 数组")
        else:
            matching = [entry for entry in entries if entry.get("name") == manifest.get("name")]
            if len(matching) != 1:
                errors.append("marketplace.json 必须且只能有一个对应插件条目")
            else:
                source = matching[0].get("source", {})
                if source.get("source") != "local" or source.get("path") != "./plugin":
                    errors.append("本地 marketplace 条目必须指向 ./plugin")


def validate_skills(errors: list[str]) -> None:
    if not SKILLS_ROOT.is_dir():
        errors.append("缺少 plugin/skills 目录")
        return

    actual = {p.name for p in SKILLS_ROOT.iterdir() if p.is_dir()}
    missing = REQUIRED_SKILLS - actual
    extra = actual - REQUIRED_SKILLS
    if missing:
        errors.append(f"缺少 skill：{', '.join(sorted(missing))}")
    if extra:
        errors.append(f"存在未声明 skill：{', '.join(sorted(extra))}")

    for name in sorted(REQUIRED_SKILLS & actual):
        skill_dir = SKILLS_ROOT / name
        skill_file = skill_dir / "SKILL.md"
        metadata_file = skill_dir / "agents" / "openai.yaml"

        if not skill_file.is_file():
            errors.append(f"{name} 缺少 SKILL.md")
            continue

        try:
            front = parse_front_matter(skill_file)
        except (OSError, ValueError) as exc:
            errors.append(f"{name}/SKILL.md front matter 无效：{exc}")
            continue

        if front.name != name:
            errors.append(f"{name}/SKILL.md 的 name 为 {front.name!r}，必须与目录一致")
        if len(front.description) < 20:
            errors.append(f"{name}/SKILL.md 的 description 过短，无法可靠路由")

        if not metadata_file.is_file():
            errors.append(f"{name} 缺少 agents/openai.yaml")
        else:
            metadata = metadata_file.read_text(encoding="utf-8")
            required_policy = "true" if name == "architecture-governance" else "false"
            if f"allow_implicit_invocation: {required_policy}" not in metadata:
                errors.append(
                    f"{name}/agents/openai.yaml 应设置 allow_implicit_invocation: {required_policy}"
                )
            if re.search(r"(?m)^\s*model\s*:", metadata) or re.search(r"\bgpt-\d", metadata, re.IGNORECASE):
                errors.append(f"{name}/agents/openai.yaml 不得设置模型")

        for path in skill_dir.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".md", ".yaml", ".yml"}:
                continue
            text = path.read_text(encoding="utf-8")
            for label, pattern in FORBIDDEN_SKILL_PATTERNS:
                if pattern.search(text):
                    errors.append(f"{path.relative_to(PROJECT_ROOT)} 包含禁止项：{label}")


def validate_markdown_links(errors: list[str]) -> None:
    for path in PROJECT_ROOT.rglob("*.md"):
        if any(part in {".git", "__pycache__"} for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8")
        for match in MARKDOWN_LINK_RE.finditer(text):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            # 去除锚点和 URL 编码中的简单空格形式。
            clean = target.split("#", 1)[0]
            if not clean:
                continue
            resolved = (path.parent / clean).resolve()
            try:
                resolved.relative_to(PROJECT_ROOT.resolve())
            except ValueError:
                errors.append(
                    f"{path.relative_to(PROJECT_ROOT)} 的相对链接越出项目：{target}"
                )
                continue
            if not resolved.exists():
                errors.append(
                    f"{path.relative_to(PROJECT_ROOT)} 的相对链接不存在：{target}"
                )


def validate_safety_surface(errors: list[str]) -> None:
    forbidden_files = list(PROJECT_ROOT.rglob(".mcp.json"))
    if forbidden_files:
        joined = ", ".join(str(p.relative_to(PROJECT_ROOT)) for p in forbidden_files)
        errors.append(f"项目不应包含 .mcp.json：{joined}")

    for path in PROJECT_ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            errors.append(f"项目中不应包含凭据或私钥文件：{path.relative_to(PROJECT_ROOT)}")


def validate_required_project_files(errors: list[str]) -> None:
    required = [
        "README.md",
        "LICENSE",
        "NOTICE",
        "THIRD_PARTY_NOTICES.md",
        "CHANGELOG.md",
        "docs/DESIGN.md",
        "docs/INSTALLATION.md",
        "docs/UPSTREAM_ANALYSIS.md",
        "docs/ADR-0001-codex-native-orchestration.md",
        "templates/AGENTS.architecture-governance.md",
        "scripts/install.py",
        "scripts/validate.py",
        "scripts/build_zip.py",
        "tests/test_project.py",
        "third_party/licenses/Apache-2.0.txt",
        "third_party/licenses/MIT.txt",
        "plugin/LICENSE",
        "plugin/NOTICE",
        "plugin/THIRD_PARTY_NOTICES.md",
        "plugin/third_party/licenses/Apache-2.0.txt",
        "plugin/third_party/licenses/MIT.txt",
    ]
    for rel in required:
        if not (PROJECT_ROOT / rel).is_file():
            errors.append(f"缺少项目文件：{rel}")



def validate_plugin_legal_copies(errors: list[str]) -> None:
    pairs = [
        ("LICENSE", "plugin/LICENSE"),
        ("NOTICE", "plugin/NOTICE"),
        ("THIRD_PARTY_NOTICES.md", "plugin/THIRD_PARTY_NOTICES.md"),
        ("third_party/licenses/Apache-2.0.txt", "plugin/third_party/licenses/Apache-2.0.txt"),
        ("third_party/licenses/MIT.txt", "plugin/third_party/licenses/MIT.txt"),
    ]
    for source_rel, plugin_rel in pairs:
        source = PROJECT_ROOT / source_rel
        plugin_copy = PROJECT_ROOT / plugin_rel
        if source.is_file() and plugin_copy.is_file():
            if source.read_bytes() != plugin_copy.read_bytes():
                errors.append(f"插件法律文件与根目录不一致：{plugin_rel}")

def run_validation() -> list[str]:
    errors: list[str] = []
    validate_required_project_files(errors)
    validate_json(errors)
    validate_skills(errors)
    validate_markdown_links(errors)
    validate_safety_surface(errors)
    validate_plugin_legal_copies(errors)
    return errors


def main() -> int:
    errors = run_validation()
    if errors:
        print(f"验证失败，共 {len(errors)} 项：", file=sys.stderr)
        for index, error in enumerate(errors, 1):
            print(f"{index}. {error}", file=sys.stderr)
        return 1

    print("验证通过：插件、五个 skills、元数据、链接和安全约束均符合项目要求。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
