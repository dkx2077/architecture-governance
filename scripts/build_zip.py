#!/usr/bin/env python3
"""验证项目、生成文件清单并构建可分发 ZIP。"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT.parent / f"{PROJECT_ROOT.name}.zip"
MANIFEST_PATH = PROJECT_ROOT / "FILE_MANIFEST.sha256"

EXCLUDED_PARTS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="构建 Codex 架构治理套件 ZIP。")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="输出 ZIP 路径")
    parser.add_argument("--skip-tests", action="store_true", help="仅验证结构，不运行单元测试")
    return parser.parse_args()


def iter_project_files() -> list[Path]:
    files: list[Path] = []
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(PROJECT_ROOT)
        if any(part in EXCLUDED_PARTS for part in rel.parts):
            continue
        if path.suffix in EXCLUDED_SUFFIXES:
            continue
        if path == MANIFEST_PATH:
            continue
        if path.name.endswith(".zip") or path.name.endswith(".zip.sha256"):
            continue
        files.append(path)
    return sorted(files, key=lambda p: p.as_posix())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_file_manifest() -> None:
    lines = [
        f"{sha256(path)}  {path.relative_to(PROJECT_ROOT).as_posix()}"
        for path in iter_project_files()
    ]
    MANIFEST_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_checks(skip_tests: bool) -> None:
    subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "validate.py")],
        cwd=PROJECT_ROOT,
        check=True,
    )
    if not skip_tests:
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=PROJECT_ROOT,
            check=True,
        )


def build_zip(output: Path) -> Path:
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    all_files = iter_project_files() + [MANIFEST_PATH]
    all_files = sorted(all_files, key=lambda p: p.as_posix())

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in all_files:
            relative = Path(PROJECT_ROOT.name) / path.relative_to(PROJECT_ROOT)
            info = zipfile.ZipInfo(relative.as_posix())
            # 固定时间戳，使相同内容产生可复现 ZIP。
            info.date_time = (2026, 1, 1, 0, 0, 0)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if path.parent.name == "scripts" and path.suffix == ".py" else 0o644
            info.external_attr = mode << 16
            archive.writestr(info, path.read_bytes())

    checksum_path = output.with_suffix(output.suffix + ".sha256")
    checksum_path.write_text(f"{sha256(output)}  {output.name}\n", encoding="utf-8")
    return output


def main() -> int:
    args = parse_args()
    run_checks(args.skip_tests)
    write_file_manifest()
    # 清单本身加入后重新验证相对链接等结构。
    run_checks(skip_tests=True)
    output = build_zip(args.output)
    print(f"ZIP 已生成：{output}")
    print(f"SHA-256：{output.with_suffix(output.suffix + '.sha256')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
