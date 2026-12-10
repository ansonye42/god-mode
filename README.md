# God Mode Harness

A lean, empirically grounded 3-layer agent harness that turns [@gabriel1's Master Prompt](https://x.com/gabriel1/status/2130749150522114306) (*"the master prompt (fix any vibecoded project)"*) into a daily, dynamically scaled operating system for AI agents—without bloating your context window or breaking quick tasks.

Works with **Google Antigravity** (full 3-layer support: Rules + Skill + 3-in-1 Lifecycle Hook) and is portable to **Claude Code / OpenAI Codex** (Layers 1 & 2 via `AGENTS.md` / `CLAUDE.md` and the open `SKILL.md` spec).

---

## Why Not Just Paste a 19 KB Prompt Into `AGENTS.md`?

The original post is ~19.3 KB (~4,800 tokens). Pasting it verbatim into always-on global rules backfires for three empirically documented reasons—and contradicts the post's own core thesis (*"every time i give you a hard rule you lose like 10 iq"*):

1. **Bloated context files hurt success and raise cost.** ETH Zurich's evaluation of `AGENTS.md` / `CLAUDE.md` across coding agents (*Gloaguen et al., 2026*, `arXiv:2602.11988`) found that verbose context files increased inference cost by **>20%** (1.6x–2.5x tool usage) while LLM-generated files reduced task success by **~3%**.
2. **Concurrent rules decay exponentially.** Multi-constraint benchmarks (*ManyIFEval*, *IFScale*) show instruction adherence drops as $p^N$ with strong **primacy bias**—rules buried mid-prompt get silently skipped.
3. **Prose rules cannot defeat parametric bias or long silent tool chains.** Telling a model *"research online first"* or *"post progress updates"* in static markdown regularly gets ignored when the model feels confident in its training weights or enters a 20-step tool loop.

---

## Architecture: 3 Layers Instead of 1 Monolith

```text
Layer 1: Always-On Dynamic Core    rules/AGENTS.snippet.md + COMMUNICATION.snippet.md (~2.9 KB)
         └─ Scales depth to task size; embeds <!-- why: ... --> comments to prevent rule bloat.

Layer 2: On-Demand Deep Protocol   skills/god-mode/SKILL.md (~200 B idle metadata)
         └─ Triggers full 9-step audit, broad web search, zero-context blind review, & 7-part report.

Layer 3: Mechanical Lifecycle Hook hooks/antigravity/god_mode_guard.py (stdlib Python 3.9+, fail-open)
         ├─ Gate A (PreInvocation): Turn-start reminder for broad + counter-evidence web search.
         ├─ Gate B (PreInvocation): Progress checkpoint nudge after 8 silent tool rounds (main agent only).
         └─ Gate C (Stop):          Ensures >=2 research calls + non-SKILL verification in God Mode (max 1 retry).
```

> **Why `<!-- why: ... -->` comments?** *Catastrophic Remembering in Agentic Coding* (*Chakrabarti, 2026*, `arXiv:2608.11095`, tracking 247,694 instructions across 1,867 repos) found that prompt files triple in size (+226%) because maintainers forget why old rules were added and fear deleting them. Annotating rules with outcome-grounded rationale cut excess bloat from +211.3% down to **1.4%** and improved instruction following by **+23.1%**.

---

## Repository Layout

```text
god-mode/
├── rules/
│   ├── AGENTS.snippet.md          # Dynamic-scale operating principles (drop into AGENTS.md / CLAUDE.md)
│   └── COMMUNICATION.snippet.md   # Bottom-up clarity, 3-sentence review anchor, numbered reaction lists
├── skills/
│   └── god-mode/
│       └── SKILL.md               # Portable Agent Skill (Antigravity / Claude Code / Codex)
├── hooks/
│   └── antigravity/
│       ├── god_mode_guard.py      # 3-in-1 PreInvocation + Stop hook (pure Python stdlib, fail-open)
│       └── hooks.json             # Hook registration snippet for ~/.gemini/config/hooks.json
├── scripts/
│   └── install-antigravity.sh     # Non-destructive local installer (backs up existing files)
├── tests/
│   └── test_god_mode_guard.py     # 12 deterministic unit tests covering all 3 gates & edge cases
├── LICENSE                        # MIT
└── README.md
```

---

## Quick Start

### Option A: Google Antigravity (Full 3-Layer Setup)

1. Clone the repository and run the non-destructive installer (installs the `god-mode` skill and `god_mode_guard.py` hook script without overwriting your existing `AGENTS.md` or `hooks.json`):

```bash
git clone https://github.com/yejasper6-netizen/god-mode.git
cd god-mode
bash scripts/install-antigravity.sh
```

2. Merge `rules/AGENTS.snippet.md` into `~/.gemini/config/AGENTS.md` and `rules/COMMUNICATION.snippet.md` into `~/.gemini/config/USER.md` (or your global rules file).
3. Merge the `"god-mode-guard"` entry from `hooks/antigravity/hooks.json` into `~/.gemini/config/hooks.json`.
4. *(Optional)* If you want the complete original essay locally available as a reference file for the skill, save [@gabriel1's original post](https://x.com/gabriel1/status/2130749150522114306) to `~/.gemini/config/skills/god-mode/references/master-prompt-verbatim.md`.

### Option B: Claude Code / OpenAI Codex (Portable Layers 1 & 2)

1. Copy the portable skill into your global or project skills directory:

```bash
# Project-local (works across Claude Code, Codex, and Agent Skills harnesses)
mkdir -p .agents/skills
cp -R skills/god-mode .agents/skills/

# Or Claude Code global skills
mkdir -p ~/.claude/skills
cp -R skills/god-mode ~/.claude/skills/
```

2. Append `rules/AGENTS.snippet.md` and `rules/COMMUNICATION.snippet.md` to your `CLAUDE.md` or `AGENTS.md` (keeping total always-on rules under ~150–200 lines).

---

## Usage

- **Everyday work (automatic):** No trigger phrase needed. Layer 1 scales dynamically—fast and direct on small tasks, deeply analytical on open or high-stakes work.
- **Full 9-step audit / rewrite (on-demand):** Invoke `/god-mode` or say *"run God Mode on this project / deep audit / fix vibecoded"* to activate Layer 2 + Layer 3:
  1. Reads raw files, configs, and recent transcripts (not summaries) with strong recency bias.
  2. Runs >= 2 orthogonal online searches (best practices + empirical evidence + failure modes).
  3. Dispatches a fresh, zero-context blind-review subagent to break conversational anchoring.
  4. Explores high-variance options, targets ruthless simplification, and runs obvious lie-detector checks.
  5. Returns a crisp 7-part first report with `proven` vs `guessed` tags and uniquely numbered questions so you can reply `"1. yes 2. drop 3. wdym"`.

---

## Verification (Self-Testing the Hook)

Every gate in `god_mode_guard.py` is covered by a zero-dependency test suite (tested on Python 3.9+):

```bash
python3 -m unittest discover -s tests -v
```

What the 12 tests verify:
- Casual prompts and meta/edit prompts (e.g., *"edit SKILL.md"* or *"rename god-mode"*) never false-trigger Gate A or Gate C.
- Antigravity's JSON-stringified `transcript.jsonl` tool arguments (`'"chrome-devtools-mcp"'`, `'"/path/to/SKILL.md"'`) are unquoted cleanly.
- Reading `god-mode/SKILL.md` alone does **not** satisfy Gate C's raw-verification requirement.
- Subagents (transcripts with no `USER_INPUT`) are strictly ignored by Gate B and Gate C.
- Gate B debounces per 8-round silent streak, clears state after a real progress update, and re-arms cleanly on a subsequent 8-round streak.
- Gate C strictly honors `continuationActive: true` (bounded to at most 1 retry, never loops) and emits `{"decision": ""}` on no-op.

---

## Credits & Attribution

- **Author:** [Anson Ye (@ansonye42)](https://x.com/ansonye42)
- **Original Inspiration & Philosophy:** [gabriel (@gabriel1)](https://x.com/gabriel1) — [the master prompt (fix any vibecoded project)](https://x.com/gabriel1/status/2130749150522114306) (2026-12-10). This repository does not redistribute the full original essay; it open-sources an independent 3-layer harness, skill, and hook implementation built to operationalize its principles without context bloat.
- **Empirical Foundations:**
  - Gloaguen et al. (2026), *Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?* (`arXiv:2602.11988`)
  - Chakrabarti (2026), *Why Does CLAUDE.md Keep Growing? Catastrophic Remembering in Agentic Coding* (`arXiv:2608.11095`)
  - Harada et al., *Curse of Instructions / ManyIFEval*
