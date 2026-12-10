#!/usr/bin/env python3
"""3-in-1 lightweight Antigravity lifecycle hook (god-mode-guard).

Gates:
  A. PreInvocation (invocationNum == 0): reminds the agent to run broad + orthogonal +
     counter-evidence web searches and read raw inputs on research / God Mode prompts.
  B. PreInvocation (invocationNum >= 8, main agent only): nudges ONCE per 8-round silent
     tool streak to post a 1-sentence progress checkpoint; clears state after speaking.
  C. Stop (NO_TOOL_CALL, not continuationActive, main agent only): on explicit God Mode /
     deep-audit prompts (excluding meta/edit asks), verifies >= 2 research calls AND
     >= 1 non-SKILL raw read/verify/subagent tool ran before finalizing (max 1 retry).

Pure Python 3.9+ standard library. Fail-open on malformed or missing inputs.
"""
from __future__ import annotations

import json
import os
import re
import sys

REMIND_RE = re.compile(
    r"(god[\s_-]*mode|master\s+prompt|deep\s+(audit|research)|best\s+practices?|ruthlessly\s+simplify|fix\s+vibecoded|full\s+audit|step\s+back\s+and\s+rethink|first\s+principles\s+rebuild)",
    re.IGNORECASE,
)
GOD_MODE_STOP_RE = re.compile(
    r"(god[\s_-]*mode|master\s+prompt|deep\s+(audit|research)|ruthlessly\s+simplify|fix\s+vibecoded|full\s+audit|first\s+principles\s+rebuild)",
    re.IGNORECASE,
)
META_EDIT_RE = re.compile(
    r"(SKILL\.md|god_mode_guard\.py|hooks\.json|AGENTS\.md|CLAUDE\.md|MEMORY\.md|USER\.md|rename|named?\s+god[\s_-]*mode|what\s+is\s+god[\s_-]*mode|explain\s+god[\s_-]*mode|edit\s+.*skill|delete\s+.*line)",
    re.IGNORECASE,
)
SEARCH_TOOLS = {
    "search_web",
    "mcp_gemini-api_gemini-api-docs_gemini_search_docs",
}
CHROME_RESEARCH_TOOLS = {
    "new_page",
    "navigate_page",
    "evaluate_script",
    "take_snapshot",
}
RAW_VERIFY_TOOLS = {
    "read_file",
    "run_command",
    "invoke_subagent",
    "swarm",
    "call_mcp_tool",
}
SILENT_STREAK_THRESHOLD = 8
MIN_CHECKPOINT_CHARS = 6
TAIL_READ_BYTES = 2 * 1024 * 1024  # 2 MB tail cap to keep PreInvocation fast


def unquote_arg(val) -> str:
    """Antigravity transcript.jsonl stores string tool args as JSON-encoded strings."""
    if not isinstance(val, str):
        return ""
    s = val.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded
        except Exception:
            pass
    return s


def load_current_turn_steps(transcript_path: str):
    """Return (last_user_step_idx, steps_after_last_user) or (-1, None) on missing/error."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return -1, None
    try:
        size = os.path.getsize(transcript_path)
        with open(transcript_path, "rb") as f:
            if size > TAIL_READ_BYTES:
                f.seek(size - TAIL_READ_BYTES)
                f.readline()  # discard partial first line
            raw = f.read().decode("utf-8", errors="ignore")
    except OSError:
        return -1, None

    parsed = []
    last_user_pos = -1
    last_user_step_idx = -1
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        parsed.append(obj)
        if obj.get("type") == "USER_INPUT":
            last_user_pos = len(parsed) - 1
            last_user_step_idx = obj.get("step_index", last_user_pos)

    if last_user_pos < 0:
        return -1, parsed  # Subagent transcript (no USER_INPUT)
    return last_user_step_idx, parsed[last_user_pos + 1 :]


def analyze_turn(tail):
    """Compute (silent_streak, last_spoken_step, research_calls, raw_verify_calls)."""
    silent_streak = 0
    last_spoken_step = -1
    research_calls = 0
    raw_verify_calls = 0

    for idx, obj in enumerate(tail):
        if obj.get("type") != "PLANNER_RESPONSE":
            continue
        content = (obj.get("content") or "").strip()
        tcs = obj.get("tool_calls") or []
        step_id = obj.get("step_index", idx)

        if len(content) >= MIN_CHECKPOINT_CHARS:
            silent_streak = 0
            last_spoken_step = step_id
        elif tcs:
            silent_streak += 1

        for tc in tcs:
            if not isinstance(tc, dict):
                continue
            name = tc.get("name", "")
            args = tc.get("args") if isinstance(tc.get("args"), dict) else {}

            if name in SEARCH_TOOLS:
                research_calls += 1
            elif name == "call_mcp_tool":
                srv = unquote_arg(args.get("ServerName"))
                tool = unquote_arg(args.get("ToolName"))
                if srv == "chrome-devtools-mcp" and tool in CHROME_RESEARCH_TOOLS:
                    research_calls += 1
            elif name in ("invoke_subagent", "swarm"):
                research_calls += 1

            if name == "read_file":
                path = unquote_arg(args.get("Path"))
                if not path.endswith("/SKILL.md"):
                    raw_verify_calls += 1
            elif name in RAW_VERIFY_TOOLS:
                raw_verify_calls += 1

    return silent_streak, last_spoken_step, research_calls, raw_verify_calls


def manage_silent_state(artifact_dir: str, conv_id: str, key: str | None) -> bool:
    """Clear state when key is None; otherwise emit once per unique (conv, user, spoken, bucket)."""
    if not artifact_dir:
        return False
    scratch = os.path.join(artifact_dir, "scratch")
    state_path = os.path.join(scratch, ".god_mode_hook_state.json")
    state = {}
    try:
        if os.path.isfile(state_path):
            with open(state_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    state = loaded
    except Exception:
        state = {}

    if key is None:
        if state.get("lastSilentKey"):
            try:
                state.pop("lastSilentKey", None)
                with open(state_path, "w", encoding="utf-8") as f:
                    json.dump(state, f)
            except OSError:
                pass
        return False

    if state.get("lastSilentKey") == key:
        return False

    try:
        os.makedirs(scratch, exist_ok=True)
        state["lastSilentKey"] = key
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except OSError:
        return False
    return True


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    if not isinstance(payload, dict):
        print("{}")
        return

    event = payload.get("hookEventName") or ""
    user_input = payload.get("lastUserInput") or ""
    transcript_path = payload.get("transcriptPath") or ""
    if not isinstance(user_input, str):
        user_input = ""

    if event == "PreInvocation":
        inv_num = payload.get("invocationNum")
        if not isinstance(inv_num, int):
            inv_num = -1

        # Gate A: Turn-start research & raw-input reminder (skip meta/edit prompts)
        if inv_num == 0 and REMIND_RE.search(user_input) and not META_EDIT_RE.search(user_input):
            print(
                json.dumps(
                    {
                        "injectSteps": [
                            {
                                "systemMessage": {
                                    "systemMessage": (
                                        "God Mode / Research Gate: Run broad + orthogonal + "
                                        "counter-evidence search_web queries (never over-compressed "
                                        "narrow jargon), read raw inputs/recent files (not summaries), "
                                        "verify real boundaries, and tag claims proven vs guessed."
                                    )
                                }
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            )
            return

        # Gate B: Anti-silent long tool chain checkpoint (main agent only)
        if inv_num >= SILENT_STREAK_THRESHOLD:
            user_step_idx, tail = load_current_turn_steps(transcript_path)
            if user_step_idx >= 0 and tail is not None:
                silent_streak, last_spoken, _, _ = analyze_turn(tail)
                artifact_dir = payload.get("artifactDirectoryPath") or ""
                conv_id = payload.get("conversationId") or ""
                if silent_streak < SILENT_STREAK_THRESHOLD:
                    manage_silent_state(artifact_dir, conv_id, None)
                else:
                    bucket = silent_streak // SILENT_STREAK_THRESHOLD
                    key = f"{conv_id}:{user_step_idx}:{last_spoken}:{bucket}"
                    if manage_silent_state(artifact_dir, conv_id, key):
                        print(
                            json.dumps(
                                {
                                    "injectSteps": [
                                        {
                                            "systemMessage": {
                                                "systemMessage": (
                                                    f"Progress Checkpoint: You have run {silent_streak} "
                                                    "consecutive silent tool rounds. Post a concise "
                                                    "1-sentence progress update for the user now before continuing."
                                                )
                                            }
                                        }
                                    ]
                                },
                                ensure_ascii=False,
                            )
                        )
                        return

        print("{}")
        return

    if event == "Stop":
        # Gate C: God Mode stop check (main agent only, excludes meta/edit prompts)
        if (
            payload.get("terminationReason") == "NO_TOOL_CALL"
            and not payload.get("continuationActive", False)
            and GOD_MODE_STOP_RE.search(user_input)
            and not META_EDIT_RE.search(user_input)
        ):
            user_step_idx, tail = load_current_turn_steps(transcript_path)
            if user_step_idx >= 0 and tail is not None:
                _, _, research_calls, raw_verify_calls = analyze_turn(tail)
                missing = []
                if research_calls < 2:
                    missing.append(
                        f"broad multi-angle online research (only {research_calls} search/delegated research "
                        "call(s) ran; run >= 2 orthogonal search_web queries including counter-evidence/pitfalls)"
                    )
                if raw_verify_calls < 1:
                    missing.append(
                        "non-SKILL raw input inspection or live verification / fresh zero-context blind review"
                    )
                if missing:
                    print(
                        json.dumps(
                            {
                                "decision": "continue",
                                "reason": (
                                    "God Mode Stop Gate: Before finalizing, complete the missing gate(s): "
                                    + "; ".join(missing)
                                    + ". Then update your answer with proven vs guessed tags."
                                ),
                            },
                            ensure_ascii=False,
                        )
                    )
                    return

        print('{"decision": ""}')
        return

    print("{}")


if __name__ == "__main__":
    main()
