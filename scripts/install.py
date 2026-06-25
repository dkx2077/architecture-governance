#!/usr/bin/env python3
"""将五个 Codex skills 安装到用户目录或目标仓库。"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_SKILLS = PROJECT_ROOT / "plugin" / "skills"
AGENTS_TEMPLATE = PROJECT_ROOT / "templates" / "AGENTS.architecture-governance.md"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="安装 Codex 架构治理 skills；不会修改模型、config.toml 或现有 AGENTS.md。"
    )
    parser.add_argument(
        "--scope",
        choices=("user", "repo"),
        default="user",
        help="user 安装到 $HOME/.agents/skills；repo 安装到目标仓库 .agents/skills。",
    )
    parser.add_argument(
        "--target",
        type=Path,
        help="repo scope 的目标仓库；省略时使用当前目录。",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="替换同名 skill；旧目录会先移动到带时间戳的备份目录。",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅显示计划，不写文件。",
    )
    parser.add_argument(
        "--copy-agents-template",
        action="store_true",
        help="repo scope 下复制 AGENTS 补充模板，但不会覆盖或合并现有 AGENTS.md。",
    )
    return parser.parse_args()


def destination_for(args: argparse.Namespace) -> tuple[Path, Path | None]:
    if args.scope == "user":
        if args.target is not None:
            raise ValueError("--target 仅适用于 --scope repo")
        if args.copy_agents_template:
            raise ValueError("--copy-agents-template 仅适用于 --scope repo")
        return Path.home() / ".agents" / "skills", None

    repo_root = (args.target or Path.cwd()).expanduser().resolve()
    if not repo_root.exists() or not repo_root.is_dir():
        raise ValueError(f"目标仓库目录不存在：{repo_root}")
    return repo_root / ".agents" / "skills", repo_root


def list_source_skills() -> list[Path]:
    if not SOURCE_SKILLS.is_dir():
        raise FileNotFoundError(f"源 skills 目录不存在：{SOURCE_SKILLS}")
    skills = sorted(p for p in SOURCE_SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    if not skills:
        raise RuntimeError("没有可安装的 skill")
    return skills


def plan_install(destination: Path, skills: list[Path], force: bool) -> list[str]:
    actions: list[str] = []
    for source in skills:
        target = destination / source.name
        if target.exists():
            if force:
                actions.append(f"备份并替换：{target}")
            else:
                actions.append(f"冲突：{target}")
        else:
            actions.append(f"安装：{target}")
    return actions


def copy_atomic(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{source.name}-", dir=target.parent) as temp_dir:
        staged = Path(temp_dir) / source.name
        shutil.copytree(source, staged)
        staged.rename(target)


def install(args: argparse.Namespace) -> int:
    destination, repo_root = destination_for(args)
    skills = list_source_skills()
    conflicts = [destination / source.name for source in skills if (destination / source.name).exists()]

    print(f"安装范围：{args.scope}")
    print(f"目标目录：{destination}")
    for action in plan_install(destination, skills, args.force):
        print(f"- {action}")

    template_target: Path | None = None
    if args.copy_agents_template:
        assert repo_root is not None
        template_target = repo_root / "AGENTS.architecture-governance.template.md"
        state = "将替换" if template_target.exists() and args.force else (
            "冲突" if template_target.exists() else "将复制"
        )
        print(f"- {state}：{template_target}")

    if conflicts and not args.force:
        joined = "\n".join(f"  - {path}" for path in conflicts)
        print(
            "安装中止：存在同名 skill。请先审查差异，或使用 --force（旧版本会备份）：\n"
            f"{joined}",
            file=sys.stderr,
        )
        return 2

    if template_target is not None and template_target.exists() and not args.force:
        print(
            f"安装中止：模板目标已存在：{template_target}。使用 --force 才可替换。",
            file=sys.stderr,
        )
        return 2

    if args.dry_run:
        print("预演完成：未写入任何文件。")
        return 0

    destination.mkdir(parents=True, exist_ok=True)

    backup_root: Path | None = None
    if conflicts:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_root = (
            destination.parent
            / "skill-backups"
            / "codex-architecture-governance"
            / stamp
        )
        backup_root.mkdir(parents=True, exist_ok=False)
        for path in conflicts:
            shutil.move(str(path), str(backup_root / path.name))
        print(f"旧 skills 已备份到：{backup_root}")

    installed_targets: list[Path] = []
    template_written = False
    try:
        for source in skills:
            target = destination / source.name
            copy_atomic(source, target)
            installed_targets.append(target)

        if template_target is not None:
            if template_target.exists():
                if backup_root is None:
                    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                    backup_root = (
                        destination.parent
                        / "skill-backups"
                        / "codex-architecture-governance"
                        / stamp
                    )
                    backup_root.mkdir(parents=True, exist_ok=False)
                shutil.move(str(template_target), str(backup_root / template_target.name))
            shutil.copy2(AGENTS_TEMPLATE, template_target)
            template_written = True
    except Exception:
        # 安装失败时删除本次已写入内容，再尽可能恢复备份。
        for target in reversed(installed_targets):
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
        if template_written and template_target is not None and template_target.exists():
            template_target.unlink()

        if backup_root and backup_root.exists():
            for backup in backup_root.iterdir():
                if backup.name == "AGENTS.architecture-governance.template.md":
                    if template_target is not None and not template_target.exists():
                        shutil.move(str(backup), str(template_target))
                    continue
                restore = destination / backup.name
                if restore.exists():
                    shutil.rmtree(restore)
                shutil.move(str(backup), str(restore))
        raise

    print(f"安装完成：{len(skills)} 个 skills。")
    if template_target is not None:
        print(f"AGENTS 补充模板：{template_target}")
        print("请人工选择适用内容合并到现有 AGENTS.md，不要盲目覆盖。")
    print("安装器未修改 Codex 配置或模型。必要时重启 Codex 以刷新 skill 列表。")
    return 0


def main() -> int:
    try:
        return install(parse_args())
    except (ValueError, FileNotFoundError, RuntimeError, OSError) as exc:
        print(f"安装失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
