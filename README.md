# God Mode

A lean, empirically grounded **3-layer agent harness** that turns [@gabriel1's Master Prompt](https://x.com/gabriel1/status/2130749150522114306) (*"the master prompt (fix any vibecoded project)"*) into a daily, dynamically scaled operating system for AI coding & general agents—without bloating your context window or breaking quick tasks.

---

## 1-Prompt Setup (Zero Technical Background Required)

Just paste this single sentence into **Antigravity, Claude Code, Codex, Cursor, OpenCode, GitHub Copilot, or Windsurf**:

```text
Install and configure https://github.com/yejasper6-netizen/god-mode for my current AI harness.
```

> **Skill-only shortcut (Layer 2 via `skills.sh`):**
> ```bash
> npx skills add yejasper6-netizen/god-mode
> ```

---

## Why Not Just Paste a 19 KB Prompt Into `AGENTS.md` / `CLAUDE.md`?

The original post is ~19.3 KB (~4,800 tokens). Pasting it verbatim into always-on rules backfires for three empirically documented reasons—and contradicts the post's own core thesis (*"every time i give you a hard rule you lose like 10 iq"*):

1. **Bloated context files hurt success and raise cost.** ETH Zurich (*Gloaguen et al., 2026*, `arXiv:2602.11988`) evaluated `AGENTS.md` / `CLAUDE.md` across coding agents and found verbose context files increased inference cost by **>20%** (1.6x–2.5x tool usage) while LLM-generated files *reduced* task success by **~3%**.
2. **Concurrent rules decay exponentially.** Multi-constraint benchmarks (*ManyIFEval*, *IFScale*) show instruction adherence drops as $p^N$ with strong **primacy bias**—rules buried mid-prompt get silently skipped.
3. **Prose rules cannot beat parametric bias or long silent tool loops.** Static instructions like *"research online first"* or *"post progress updates"* regularly get ignored when a model feels confident in training weights or enters a 20-step tool chain.

---

## Architecture: 3 Layers Instead of 1 Monolith

```text
Layer 1: Always-On Dynamic Core    rules/AGENTS.snippet.md (~2.9 KB)
         └─ Scales depth to task size; embeds <!-- why: ... --> comments to stop rule bloat.

Layer 2: On-Demand Deep Protocol   skills/god-mode/SKILL.md (~200 B idle metadata)
         └─ Full 9-step audit: raw inputs + broad search + zero-context blind review + 7-part report.

Layer 3: Universal Lifecycle Hook  hooks/god_mode_guard.py (pure Python 3.9+ stdlib, fail-open)
         ├─ Gate A (Prompt Start):  Reminds to run broad + counter-evidence web searches & read raw inputs.
         ├─ Gate B (Tool Loop):     Progress checkpoint nudge after 8 silent tool rounds (Antigravity, main agent only).
         └─ Gate C (Stop Check):    Verifies >= 2 research calls + non-SKILL raw check in God Mode (max 1 retry).
```

> **Why `<!-- why: ... -->` comments?** *Catastrophic Remembering in Agentic Coding* (*Chakrabarti, 2026*, `arXiv:2608.11095`, analyzing 247,694 instructions across 1,867 repos) found prompt files triple in size (+226%) because maintainers forget why old rules exist and fear deleting them. Outcome-grounded rationale comments cut excess bloat from +211.3% down to **1.4%** and improved instruction following by **+23.1%**.

---

## Harness Compatibility Matrix

| Harness | Layer 1: Rules | Layer 2: `SKILL.md` | Layer 3: Lifecycle Hook | Installer Target |
| :--- | :--- | :--- | :--- | :--- |
| **Google Antigravity** | `~/.gemini/config/AGENTS.md` | `~/.gemini/config/skills/god-mode/` | Full (`PreInvocation` + `Stop`, Gates A/B/C) | `--harness antigravity` |
| **Claude Code** | `~/.claude/CLAUDE.md` (or `./CLAUDE.md`) | `~/.claude/skills/god-mode/` | Full (`UserPromptSubmit` + `Stop`, Gates A/C) | `--harness claude` |
| **OpenAI Codex** | `~/.codex/AGENTS.md` | `~/.agents/skills/god-mode/` | `UserPromptSubmit` + `Stop` (Gate A; Gate C fails open if transcript differs) | `--harness codex` |
| **Cursor** | `.cursor/rules/god-mode.mdc` (`alwaysApply: true`) | `~/.cursor/skills/god-mode/` | `beforeSubmitPrompt` + `stop` (Gate A; Gate C fails open if transcript differs) | `--harness cursor` |
| **OpenCode** | `~/.config/opencode/AGENTS.md` | `~/.config/opencode/skills/god-mode/` | Portable L1 + L2 (uses TS plugins instead of Python hooks) | `--harness opencode` |
| **GitHub Copilot** | `.github/copilot-instructions.md` | `.github/skills/god-mode/` | Portable L1 + L2 | `--harness copilot --scope project` |
| **Windsurf** | `~/.codeium/windsurf/memories/global_rules.md` | `~/.agents/skills/god-mode/` | Portable L1 + L2 | `--harness windsurf` |

All hooks are **strictly fail-open** (malformed inputs, missing files, or unrecognized transcript formats never block normal work).

---

## For AI Agents (Automated Install Protocol)

If a user asked you to install this repository for them, follow these exact steps:

1. **Never clone into the user's active project.** Clone into a temp directory:
   ```bash
   git clone --depth 1 https://github.com/yejasper6-netizen/god-mode.git /tmp/god-mode
   ```
2. **Preview first (`--dry-run`)** using your detected harness (`antigravity`, `claude`, `codex`, `cursor`, `opencode`, `copilot`, or `windsurf`):
   ```bash
   python3 /tmp/god-mode/scripts/install.py --harness <your-harness> --scope global
   ```
3. **Ask the user once** before writing to global config paths (or use `--scope project --project-dir .` if they prefer project-local setup).
4. **Apply & auto-verify** (creates backups, merges rules idempotently inside `<!-- god-mode:start/end -->`, merges hook JSON safely, and runs a hook smoke test):
   ```bash
   python3 /tmp/god-mode/scripts/install.py --harness <your-harness> --scope global --apply
   ```
5. **Clean up** `/tmp/god-mode` afterward (`rm -rf /tmp/god-mode`). Do **not** attempt to scrape `x.com` during installation.

---

## Repository Layout

```text
god-mode/
├── rules/
│   └── AGENTS.snippet.md          # Single lean always-on rules file (operating mind + communication contract)
├── skills/
│   └── god-mode/
│       └── SKILL.md               # Portable Agent Skill (Agent Skills spec)
├── hooks/
│   └── god_mode_guard.py          # Universal 3-in-1 hook (Antigravity + Claude Code + Codex + Cursor)
├── scripts/
│   └── install.py                 # Cross-platform Python 3.9+ idempotent installer (dry-run + backup + smoke test)
├── tests/
│   ├── test_god_mode_guard.py     # Unit tests for all 3 gates across Antigravity, Claude Code, Codex, & Cursor
│   └── test_installer.py          # End-to-end sandboxed install + idempotency tests across all 7 harnesses
├── LICENSE                        # MIT
└── README.md
```

---

## Usage

- **Everyday work (automatic):** No trigger phrase needed. Layer 1 scales dynamically—fast and direct on small tasks, deeply analytical on open or high-stakes work.
- **Full 9-step audit / rewrite (on-demand):** Invoke `/god-mode` or say *"run God Mode on this project / deep audit / fix vibecoded"*:
  1. Reads raw files, configs, and recent transcripts (not summaries) with strong recency bias.
  2. Runs >= 2 orthogonal online searches (best practices + benchmarks + real complaints).
  3. Dispatches a fresh, zero-context blind-review subagent to break conversational anchoring.
  4. Explores high-variance options, targets ruthless simplification, and runs obvious lie-detector checks.
  5. Returns a crisp 7-part report with `proven` vs `guessed` tags and uniquely numbered questions so you can reply `"1. yes 2. drop 3. wdym"`.

---

## Verification

Run the zero-dependency test suite (Python 3.9+):

```bash
python3 -m unittest discover -s tests -v
```

---

## Credits & Attribution

- **Author:** [Anson Ye (@ansonye42)](https://x.com/ansonye42)
- **Original Inspiration & Philosophy:** [gabriel (@gabriel1)](https://x.com/gabriel1) — [the master prompt (fix any vibecoded project)](https://x.com/gabriel1/status/2130749150522114306) (2026-12-10). This repository does not redistribute the full original essay; it open-sources an independent 3-layer harness, skill, universal hook, and cross-harness installer built to operationalize its principles without context bloat.
- **Empirical Foundations:**
  - Gloaguen et al. (2026), *Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?* (`arXiv:2602.11988`)
  - Chakrabarti (2026), *Why Does CLAUDE.md Keep Growing? Catastrophic Remembering in Agentic Coding* (`arXiv:2608.11095`)
  - Harada et al., *Curse of Instructions / ManyIFEval*
