#!/usr/bin/env python3
"""Cross-platform, idempotent installer for the God Mode 3-layer agent harness.

Supports: antigravity, claude, codex, cursor, opencode, copilot, windsurf.
Pure Python 3.9+ stdlib. Safe by default (backs up modified files; supports --dry-run).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RULES_SRC = REPO_ROOT / "rules" / "AGENTS.snippet.md"
SKILL_SRC = REPO_ROOT / "skills" / "god-mode"
HOOK_SRC = REPO_ROOT / "hooks" / "god_mode_guard.py"

START_MARKER = "<!-- god-mode:start -->"
END_MARKER = "<!-- god-mode:end -->"

SUPPORTED_HARNESSES = [
    "antigravity",
    "claude",
    "codex",
    "cursor",
    "opencode",
    "copilot",
    "windsurf",
]


def detect_harnesses(home: Path, project: Path) -> list[str]:
    found = []
    if (home / ".gemini" / "config").exists():
        found.append("antigravity")
    if (home / ".claude").exists() or (project / "CLAUDE.md").exists():
        found.append("claude")
    if (home / ".codex").exists():
        found.append("codex")
    if (home / ".cursor").exists() or (project / ".cursor").exists():
        found.append("cursor")
    if (home / ".config" / "opencode").exists():
        found.append("opencode")
    if (project / ".github").exists():
        found.append("copilot")
    if (home / ".codeium" / "windsurf").exists() or (project / ".windsurf").exists():
        found.append("windsurf")
    return found


def resolve_targets(harness: str, scope: str, home: Path, project: Path) -> dict:
    """Return exact rule_file, skill_dir, hook_script, hook_config, and rule_format for each harness."""
    is_global = scope == "global"

    if harness == "antigravity":
        base = home / ".gemini" / "config" if is_global else project / ".agents"
        rule_file = base / "AGENTS.md" if is_global else project / "AGENTS.md"
        return {
            "rule_file": rule_file,
            "rule_format": "markdown",
            "skill_dir": base / "skills" / "god-mode",
            "hook_script": base / "scripts" / "god_mode_guard.py",
            "hook_config": base / "hooks.json",
            "hook_style": "antigravity",
        }

    if harness == "claude":
        if is_global:
            base = home / ".claude"
            rule_file = base / "CLAUDE.md"
        else:
            base = project / ".claude"
            # Respect Claude Code's CLAUDE.md-shadows-AGENTS.md precedence
            rule_file = project / "CLAUDE.md"
        return {
            "rule_file": rule_file,
            "rule_format": "markdown",
            "skill_dir": base / "skills" / "god-mode",
            "hook_script": base / "hooks" / "god_mode_guard.py",
            "hook_config": base / "settings.json",
            "hook_style": "claude",
        }

    if harness == "codex":
        if is_global:
            base = home / ".codex"
            rule_file = base / "AGENTS.md"
            skill_dir = home / ".agents" / "skills" / "god-mode"
        else:
            base = project / ".codex"
            rule_file = project / "AGENTS.md"
            skill_dir = project / ".agents" / "skills" / "god-mode"
        return {
            "rule_file": rule_file,
            "rule_format": "markdown",
            "skill_dir": skill_dir,
            "hook_script": base / "hooks" / "god_mode_guard.py",
            "hook_config": base / "hooks.json",
            "hook_style": "codex",
        }

    if harness == "cursor":
        base = home / ".cursor" if is_global else project / ".cursor"
        return {
            "rule_file": base / "rules" / "god-mode.mdc",
            "rule_format": "cursor_mdc",
            "skill_dir": base / "skills" / "god-mode",
            "hook_script": base / "hooks" / "god_mode_guard.py",
            "hook_config": base / "hooks.json",
            "hook_style": "cursor",
        }

    if harness == "opencode":
        if is_global:
            base = home / ".config" / "opencode"
            rule_file = base / "AGENTS.md"
            skill_dir = base / "skills" / "god-mode"
        else:
            rule_file = project / "AGENTS.md"
            skill_dir = project / ".agents" / "skills" / "god-mode"
        return {
            "rule_file": rule_file,
            "rule_format": "markdown",
            "skill_dir": skill_dir,
            "hook_script": None,
            "hook_config": None,
            "hook_style": None,
        }

    if harness == "copilot":
        # Copilot custom instructions are primarily repo-scoped
        return {
            "rule_file": project / ".github" / "copilot-instructions.md",
            "rule_format": "markdown",
            "skill_dir": project / ".github" / "skills" / "god-mode",
            "hook_script": None,
            "hook_config": None,
            "hook_style": None,
        }

    if harness == "windsurf":
        if is_global:
            rule_file = home / ".codeium" / "windsurf" / "memories" / "global_rules.md"
            skill_dir = home / ".agents" / "skills" / "god-mode"
        else:
            rule_file = project / ".windsurf" / "rules" / "god-mode.md"
            skill_dir = project / ".agents" / "skills" / "god-mode"
        return {
            "rule_file": rule_file,
            "rule_format": "markdown",
            "skill_dir": skill_dir,
            "hook_script": None,
            "hook_config": None,
            "hook_style": None,
        }

    raise ValueError(f"Unsupported harness: {harness}")


def backup_file(path: Path, backup_dir: Path) -> None:
    if path.exists():
        backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup_dir / path.name)


def merge_rules_text(existing: str, snippet: str, rule_format: str) -> str:
    block = f"{START_MARKER}\n{snippet.strip()}\n{END_MARKER}"
    if rule_format == "cursor_mdc":
        frontmatter = (
            "---\n"
            "description: God Mode dynamic-scale operating principles\n"
            "alwaysApply: true\n"
            "---\n\n"
        )
        if not existing.strip():
            return frontmatter + block + "\n"

    if START_MARKER in existing and END_MARKER in existing:
        pre, rest = existing.split(START_MARKER, 1)
        _, post = rest.split(END_MARKER, 1)
        return pre.rstrip() + ("\n\n" if pre.strip() else "") + block + post

    if not existing.strip():
        return block + "\n"
    return existing.rstrip() + "\n\n" + block + "\n"


def merge_hook_config(existing: dict, hook_style: str, script_path: Path) -> dict:
    cmd = f'python3 "{script_path}"'
    data = json.loads(json.dumps(existing)) if isinstance(existing, dict) else {}

    if hook_style == "antigravity":
        data["god-mode-guard"] = {
            "enabled": True,
            "PreInvocation": [{"type": "command", "command": cmd, "timeout": 5}],
            "Stop": [{"type": "command", "command": cmd, "timeout": 5}],
        }
        return data

    if hook_style in ("claude", "codex"):
        hooks = data.setdefault("hooks", {})
        if not isinstance(hooks, dict):
            hooks = {}
            data["hooks"] = hooks
        entry = {"hooks": [{"type": "command", "command": cmd, "timeout": 5}]}
        for event_name in ("UserPromptSubmit", "Stop"):
            lst = hooks.get(event_name)
            if not isinstance(lst, list):
                lst = []
            # Remove previous god_mode_guard entries for idempotency
            lst = [item for item in lst if "god_mode_guard.py" not in json.dumps(item)]
            lst.append(entry)
            hooks[event_name] = lst
        return data

    if hook_style == "cursor":
        data.setdefault("version", 1)
        hooks = data.setdefault("hooks", {})
        if not isinstance(hooks, dict):
            hooks = {}
            data["hooks"] = hooks
        entry = {"command": cmd}
        for event_name in ("beforeSubmitPrompt", "stop"):
            lst = hooks.get(event_name)
            if not isinstance(lst, list):
                lst = []
            lst = [item for item in lst if "god_mode_guard.py" not in json.dumps(item)]
            lst.append(entry)
            hooks[event_name] = lst
        return data

    return data


def smoke_test_hook(script_path: Path, hook_style: str) -> bool:
    if hook_style == "antigravity":
        payload = {"hookEventName": "PreInvocation", "invocationNum": 0, "lastUserInput": "Run God Mode"}
    elif hook_style in ("claude", "codex"):
        payload = {"hook_event_name": "UserPromptSubmit", "prompt": "Run God Mode"}
    elif hook_style == "cursor":
        payload = {"hook_event_name": "beforeSubmitPrompt", "generation_id": "smoke", "prompt": "Run God Mode"}
    else:
        return True

    proc = subprocess.run(
        [sys.executable, str(script_path)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    return bool(out)


def install_one(harness: str, scope: str, home: Path, project: Path, apply_changes: bool) -> None:
    targets = resolve_targets(harness, scope, home, project)
    rule_file: Path = targets["rule_file"]
    skill_dir: Path = targets["skill_dir"]
    hook_script: Path | None = targets["hook_script"]
    hook_config: Path | None = targets["hook_config"]
    hook_style: str | None = targets["hook_style"]

    mode = "APPLY" if apply_changes else "DRY-RUN"
    print(f"\n[{mode}] Harness: {harness} | Scope: {scope}")
    print(f"  - Layer 1 (Rules):  {rule_file}")
    print(f"  - Layer 2 (Skill):  {skill_dir / 'SKILL.md'}")
    if hook_script and hook_config:
        print(f"  - Layer 3 (Hook):   {hook_script}")
        print(f"  - Hook Config:      {hook_config}")
    else:
        print("  - Layer 3 (Hook):   skipped (shell JSON hooks not used by this harness)")

    if not apply_changes:
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = rule_file.parent / f".god-mode-backup-{stamp}"

    # 1. Layer 1 rules (idempotent marker merge)
    rule_file.parent.mkdir(parents=True, exist_ok=True)
    backup_file(rule_file, backup_dir)
    existing_rules = rule_file.read_text(encoding="utf-8") if rule_file.exists() else ""
    snippet = RULES_SRC.read_text(encoding="utf-8")
    merged_rules = merge_rules_text(existing_rules, snippet, targets["rule_format"])
    rule_file.write_text(merged_rules, encoding="utf-8")

    # 2. Layer 2 portable skill
    if skill_dir.exists():
        shutil.rmtree(skill_dir)
    skill_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL_SRC, skill_dir)

    # 3. Layer 3 universal hook (when supported)
    if hook_script and hook_config and hook_style:
        hook_script.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HOOK_SRC, hook_script)
        try:
            hook_script.chmod(hook_script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass

        hook_config.parent.mkdir(parents=True, exist_ok=True)
        backup_file(hook_config, backup_dir)
        existing_cfg = {}
        if hook_config.exists():
            try:
                existing_cfg = json.loads(hook_config.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Refusing to overwrite invalid JSON in {hook_config}: {exc}") from exc
        merged_cfg = merge_hook_config(existing_cfg, hook_style, hook_script)
        hook_config.write_text(json.dumps(merged_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        ok = smoke_test_hook(hook_script, hook_style)
        print(f"  - Smoke test ({hook_style}): {'PASS' if ok else 'FAIL'}")
        if not ok:
            raise RuntimeError(f"Smoke test failed for {harness}")

    if backup_dir.exists():
        print(f"  - Backups saved to: {backup_dir}")
    print(f"  - Done: {harness} installed cleanly.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install the God Mode 3-layer agent harness.")
    parser.add_argument(
        "--harness",
        default="auto",
        choices=["auto"] + SUPPORTED_HARNESSES,
        help="Target agent harness (default: auto-detect).",
    )
    parser.add_argument(
        "--scope",
        default="global",
        choices=["global", "project"],
        help="Install globally or into the current project directory (default: global).",
    )
    parser.add_argument(
        "--project-dir",
        default=".",
        help="Project root path when using --scope project (default: cwd).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually write files. Without --apply, runs as a safe dry-run.",
    )
    args = parser.parse_args()

    home = Path.home()
    project = Path(args.project_dir).resolve()

    if args.harness == "auto":
        harnesses = detect_harnesses(home, project)
        if not harnesses:
            print("No supported harness detected automatically. Pass --harness explicitly:", ", ".join(SUPPORTED_HARNESSES))
            sys.exit(1)
        print("Detected harness(es):", ", ".join(harnesses))
    else:
        harnesses = [args.harness]

    for h in harnesses:
        install_one(h, args.scope, home, project, apply_changes=args.apply)

    if not args.apply:
        print("\nDry-run complete. Re-run with --apply to perform installation.")


if __name__ == "__main__":
    main()
