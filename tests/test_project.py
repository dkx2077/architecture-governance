from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = PROJECT_ROOT / "plugin" / "skills"
REQUIRED_SKILLS = {
    "architecture-governance",
    "codebase-analysis",
    "architecture-review",
    "code-review-skill",
    "code-simplifier",
}


class ProjectStructureTests(unittest.TestCase):
    def test_validator_passes(self) -> None:
        result = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "scripts" / "validate.py")],
            cwd=PROJECT_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)

    def test_exact_skill_set(self) -> None:
        actual = {path.name for path in SKILLS_ROOT.iterdir() if path.is_dir()}
        self.assertEqual(actual, REQUIRED_SKILLS)

    def test_skill_names_match_directories(self) -> None:
        for name in REQUIRED_SKILLS:
            lines = (SKILLS_ROOT / name / "SKILL.md").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "---")
            self.assertIn(f"name: {name}", lines[:8])

    def test_orchestrator_links_all_specialists(self) -> None:
        text = (SKILLS_ROOT / "architecture-governance" / "SKILL.md").read_text(encoding="utf-8")
        for name in REQUIRED_SKILLS - {"architecture-governance"}:
            self.assertIn(f"../{name}/SKILL.md", text)

    def test_only_orchestrator_allows_implicit_invocation(self) -> None:
        for name in REQUIRED_SKILLS:
            text = (SKILLS_ROOT / name / "agents" / "openai.yaml").read_text(encoding="utf-8")
            expected = "true" if name == "architecture-governance" else "false"
            self.assertIn(f"allow_implicit_invocation: {expected}", text)

    def test_plugin_does_not_set_model(self) -> None:
        manifest = json.loads(
            (PROJECT_ROOT / "plugin" / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        serialized = json.dumps(manifest, ensure_ascii=False).lower()
        self.assertNotIn('"model"', serialized)
        self.assertNotRegex(serialized, r"gpt-\d")

    def test_no_mcp_configuration(self) -> None:
        self.assertEqual(list(PROJECT_ROOT.rglob(".mcp.json")), [])

    def test_plugin_contains_legal_notices(self) -> None:
        for rel in (
            "LICENSE",
            "NOTICE",
            "THIRD_PARTY_NOTICES.md",
            "third_party/licenses/Apache-2.0.txt",
            "third_party/licenses/MIT.txt",
        ):
            root_file = PROJECT_ROOT / rel
            plugin_file = PROJECT_ROOT / "plugin" / rel
            self.assertTrue(plugin_file.is_file(), msg=rel)
            self.assertEqual(root_file.read_bytes(), plugin_file.read_bytes(), msg=rel)


class InstallerTests(unittest.TestCase):
    def run_installer(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "scripts" / "install.py"), *args],
            cwd=PROJECT_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_repo_install_and_agents_template(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            existing_agents = repo / "AGENTS.md"
            existing_agents.write_text("# Existing project rules\n", encoding="utf-8")

            result = self.run_installer(
                "--scope",
                "repo",
                "--target",
                str(repo),
                "--copy-agents-template",
            )
            self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)

            installed = repo / ".agents" / "skills"
            self.assertEqual(
                {path.name for path in installed.iterdir() if path.is_dir()},
                REQUIRED_SKILLS,
            )
            self.assertEqual(existing_agents.read_text(encoding="utf-8"), "# Existing project rules\n")
            self.assertTrue((repo / "AGENTS.architecture-governance.template.md").is_file())

    def test_existing_skill_requires_force(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            existing = repo / ".agents" / "skills" / "architecture-governance"
            existing.mkdir(parents=True)
            (existing / "SKILL.md").write_text("sentinel\n", encoding="utf-8")

            result = self.run_installer("--scope", "repo", "--target", str(repo))
            self.assertEqual(result.returncode, 2)
            self.assertEqual((existing / "SKILL.md").read_text(encoding="utf-8"), "sentinel\n")

    def test_force_install_creates_backup(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            existing = repo / ".agents" / "skills" / "architecture-governance"
            existing.mkdir(parents=True)
            (existing / "SKILL.md").write_text("sentinel\n", encoding="utf-8")

            result = self.run_installer("--scope", "repo", "--target", str(repo), "--force")
            self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
            self.assertNotEqual(
                (existing / "SKILL.md").read_text(encoding="utf-8"),
                "sentinel\n",
            )

            backups = list(
                (
                    repo
                    / ".agents"
                    / "skill-backups"
                    / "codex-architecture-governance"
                ).glob("*/architecture-governance/SKILL.md")
            )
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "sentinel\n")

    def test_user_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            env = os.environ.copy()
            env["HOME"] = temp
            result = subprocess.run(
                [
                    sys.executable,
                    str(PROJECT_ROOT / "scripts" / "install.py"),
                    "--scope",
                    "user",
                    "--dry-run",
                ],
                cwd=PROJECT_ROOT,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
            self.assertFalse((Path(temp) / ".agents").exists())


if __name__ == "__main__":
    unittest.main()
