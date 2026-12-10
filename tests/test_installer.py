import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALLER = REPO_ROOT / "scripts" / "install.py"


class TestCrossHarnessInstaller(unittest.TestCase):
    def run_installer(self, home: Path, project: Path, *extra_args: str):
        env = os.environ.copy()
        env["HOME"] = str(home)
        return subprocess.run(
            [sys.executable, str(INSTALLER), "--project-dir", str(project), *extra_args],
            env=env,
            text=True,
            capture_output=True,
            check=True,
        )

    def test_01_dry_run_touches_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td) / "home"
            proj = Path(td) / "proj"
            home.mkdir()
            proj.mkdir()
            res = self.run_installer(home, proj, "--harness", "antigravity", "--scope", "global")
            self.assertIn("Dry-run complete", res.stdout)
            self.assertFalse((home / ".gemini").exists())

    def test_02_all_seven_harnesses_install_and_are_idempotent(self):
        cases = [
            ("antigravity", "global", lambda h, p: (h / ".gemini/config/AGENTS.md", h / ".gemini/config/skills/god-mode/SKILL.md", h / ".gemini/config/hooks.json")),
            ("claude", "global", lambda h, p: (h / ".claude/CLAUDE.md", h / ".claude/skills/god-mode/SKILL.md", h / ".claude/settings.json")),
            ("codex", "global", lambda h, p: (h / ".codex/AGENTS.md", h / ".agents/skills/god-mode/SKILL.md", h / ".codex/hooks.json")),
            ("cursor", "project", lambda h, p: (p / ".cursor/rules/god-mode.mdc", p / ".cursor/skills/god-mode/SKILL.md", p / ".cursor/hooks.json")),
            ("opencode", "global", lambda h, p: (h / ".config/opencode/AGENTS.md", h / ".config/opencode/skills/god-mode/SKILL.md", None)),
            ("copilot", "project", lambda h, p: (p / ".github/copilot-instructions.md", p / ".github/skills/god-mode/SKILL.md", None)),
            ("windsurf", "global", lambda h, p: (h / ".codeium/windsurf/memories/global_rules.md", h / ".agents/skills/god-mode/SKILL.md", None)),
        ]

        for harness, scope, paths_fn in cases:
            with self.subTest(harness=harness):
                with tempfile.TemporaryDirectory() as td:
                    home = Path(td) / "home"
                    proj = Path(td) / "proj"
                    home.mkdir()
                    proj.mkdir()

                    rule_path, skill_path, hook_cfg_path = paths_fn(home, proj)

                    # Pre-populate existing user rule & hook to verify non-destructive merge
                    rule_path.parent.mkdir(parents=True, exist_ok=True)
                    rule_path.write_text("# Existing User Rules\nKeep me intact.\n", encoding="utf-8")
                    if hook_cfg_path is not None:
                        hook_cfg_path.parent.mkdir(parents=True, exist_ok=True)
                        hook_cfg_path.write_text(json.dumps({"existingKey": True}), encoding="utf-8")

                    # First apply
                    r1 = self.run_installer(home, proj, "--harness", harness, "--scope", scope, "--apply")
                    self.assertIn("installed cleanly", r1.stdout)
                    self.assertTrue(skill_path.is_file())

                    rules_1 = rule_path.read_text(encoding="utf-8")
                    self.assertIn("Keep me intact.", rules_1)
                    self.assertEqual(rules_1.count("<!-- god-mode:start -->"), 1)

                    if hook_cfg_path is not None:
                        cfg_1 = json.loads(hook_cfg_path.read_text(encoding="utf-8"))
                        self.assertTrue(cfg_1.get("existingKey"))
                        self.assertIn("god_mode_guard.py", json.dumps(cfg_1))

                    # Second apply (idempotency check: no duplicate markers or hooks)
                    self.run_installer(home, proj, "--harness", harness, "--scope", scope, "--apply")
                    rules_2 = rule_path.read_text(encoding="utf-8")
                    self.assertEqual(rules_2.count("<!-- god-mode:start -->"), 1)
                    if hook_cfg_path is not None:
                        cfg_2 = json.loads(hook_cfg_path.read_text(encoding="utf-8"))
                        self.assertEqual(json.dumps(cfg_2).count("god_mode_guard.py"), json.dumps(cfg_1).count("god_mode_guard.py"))

    def test_03_cursor_fresh_mdc_has_always_apply_frontmatter(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td) / "home"
            proj = Path(td) / "proj"
            home.mkdir()
            proj.mkdir()
            self.run_installer(home, proj, "--harness", "cursor", "--scope", "project", "--apply")
            mdc = (proj / ".cursor/rules/god-mode.mdc").read_text(encoding="utf-8")
            self.assertTrue(mdc.startswith("---\n"))
            self.assertIn("alwaysApply: true", mdc)


if __name__ == "__main__":
    unittest.main()
