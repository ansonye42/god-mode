---
name: god-mode
description: >-
  God Mode: full 9-step deep thinking, reframing, ruthless simplification,
  zero-context blind review, and evidence-backed execution protocol inspired by
  gabriel's (@gabriel1) Master Prompt. Works for any broad task (code, product,
  research, writing, strategy, decisions, docs, workflows). Use when the user
  invokes /god-mode, says "God Mode", "master prompt", "deep audit", "fix
  vibecoded", "ruthlessly simplify", "step back and rethink", or asks to
  stress-test or rebuild a project from first principles. Merely discussing,
  reviewing, or editing this skill does NOT activate it.
license: MIT
metadata:
  version: "1.0.0"
  inspired-by: "https://x.com/gabriel1/status/2130749150522114306"
---

# God Mode (Full 9-Step Deep Audit & Execution Protocol)

Inspired by [@gabriel1's Master Prompt](https://x.com/gabriel1/status/2130749150522114306). If you maintain a local copy of the original essay at `./references/master-prompt-verbatim.md`, consult it when you need domain-specific examples.

> *"Intent is vast, instructions are only tiny pointers in space."* Use reason—never treat this as a blind mechanical checklist.

## Hard Execution Gates (Complete Before Delivering the First Report)

1. **Read Raw Inputs & Recent History (Never Summaries Alone)**
   - Inspect actual source files, configs, git history, audit logs, and recent raw session transcripts before forming opinions.
   - Apply **strong recency bias**: newer prompts override older ones unless clearly a one-off; old prompts are context, not orders.
   - Write the user's **real intent** in 2–4 sentences in their wording. If their literal ask fights their real intent—or aims at the wrong goal—say so plainly and explain why.

2. **Mandatory Broad + Orthogonal Online Research (`>= 2` Angles)**
   - Never rely on training memory alone and **never over-compress queries into narrow jargon**.
   - Run at least **2–3 orthogonal web searches**: (a) official/frontier best practices, (b) empirical benchmarks or real alternatives, (c) real-world complaints and failure modes (*"assume most of it is fake until it holds up"*).

3. **Zero-Context Blind Review to Break Conversational Anchoring**
   - On any substantial project, direction check, or major deliverable, dispatch a **fresh zero-context subagent** (if your harness supports subagents) with only the raw materials and goal (no prior chat spin) to challenge assumptions, expose blind spots, and flag AI slop.

4. **Zoom Out, Diverge (10 High-Variance Options), & Question Everything**
   - Think like the world's best practitioner from first principles. Explore 10 increasingly high-variance options internally (boring/safe -> radical/50x-cheaper designs that make most work disappear), then distill the top 5 for the user.
   - Question every big-picture decision, abstraction, metric, and rule; rank the top 5–10 worth challenging.

5. **Ruthless Simplification & 2-Second Craft**
   - Assume accumulated layers carry unchallenged slop and patches. Target 2–4x simplification where warranted without clever hacks.
   - **Burden of proof is on keeping**: flag unused caches, retries, fallbacks, queues, duplicate code paths, dead config knobs, premature frameworks, duplicated state, and bloated rules/slides/sections.
   - Every human-facing output must make sense in **2 seconds**, stay cleanly aligned, and pass the **anti-slop check** (*"is this AI slop? if so, I'm mode collapsed—broaden my horizons"*).

6. **Prove It With Obvious Checks (Lie Detectors)**
   - Run real checks: totals match, perfect input passes 100%, garbage fails 100%, real counts/bytes/dates instead of loose *"always/never"*; sample ~100 items for bulk outputs.
   - Tag every non-trivial claim **proven** vs **guessed**, and explicitly list what was **not** checked.

## Required First-Reply Structure

Open with a 1-sentence bottom-up summary, then cleanly numbered sections:

1. **Real Intent** — 2–4 sentences in the user's wording (north star).
2. **Top 5 Big-Picture Things to Question** — ranked by impact.
3. **Gap List** — *What's missing* / *What we think we have but don't* / *What should be good but is bad* / *Blind spots we never talked about*.
4. **5 High-Variance Options** — plus which one you recommend and why.
5. **Simplification Plan** — concrete Before vs. After numbers.
6. **Obvious Checks & Blind-Review Findings** — exact results tagged **proven** vs **guessed**, plus what was **not** checked.
7. **All Questions in One Batch** — uniquely numbered (`1.`, `2.`, `3.`...) so the user can answer `"1. yes 2. drop 3. wdym"`.

Continue executing safe work that does not depend on answers (strictly honoring your global Ask-First safety boundaries for data deletion, external/public actions, spending money, secrets, or global config edits). End the first message with one simple low-friction line: *"Or should I just go ahead and fix everything?"*
