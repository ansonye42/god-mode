#!/usr/bin/env python3
"""Universal 3-in-1 lifecycle hook (god-mode-guard) for AI coding agent harnesses.

Auto-detects harness from the stdin JSON envelope (pure Python 3.9+ stdlib, fail-open):
  - Google Antigravity (`hookEventName`: PreInvocation, Stop) -> Gates A, B, C
  - Claude Code & OpenAI Codex (`hook_event_name`: UserPromptSubmit, Stop) -> Gates A, C
  - Cursor (`hook_event_name` with `generation_id` or `beforeSubmitPrompt`/`stop`) -> Gates A, C

Gates:
  A. Turn-start reminder for broad + orthogonal + counter-evidence web search & raw inputs.
  B. Anti-silent long tool chain progress checkpoint (Antigravity, main agent, every 8 silent rounds).
  C. God Mode Stop verification (>= 2 research calls + >= 1 non-SKILL raw read/verify tool;
     retries at most once per turn; fails open cleanly if a harness transcript format is unrecognized).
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
# Only exclude meta edits/questions about the god-mode skill/hook itself (NOT audits of user AGENTS.md/CLAUDE.md)
META_EDIT_RE = re.compile(
    r"(god-mode/SKILL\.md|god_mode_guard\.py|rename\s+god[\s_-]*mode|named?\s+god[\s_-]*mode|what\s+is\s+god[\s_-]*mode|explain\s+god[\s_-]*mode|edit\s+(the\s+)?god[\s_-]*mode\s+skill)",
    re.IGNORECASE,
)

SEARCH_TOOLS = {
    "search_web",
    "web_search",
    "websearch",
    "webfetch",
    "fetch_web",
    "browser",
}
CHROME_RESEARCH_TOOLS = {
    "new_page",
    "navigate_page",
    "evaluate_script",
    "take_snapshot",
}
DELEGATE_TOOLS = {
    "invoke_subagent",
    "swarm",
    "agent",
    "task",
}
RAW_VERIFY_TOOLS = {
    "read_file",
    "read",
    "run_command",
    "bash",
    "shell",
    "grep",
    "glob",
    "invoke_subagent",
    "swarm",
    "agent",
    "task",
    "call_mcp_tool",
}
SILENT_STREAK_THRESHOLD = 8
MIN_CHECKPOINT_CHARS = 6
TAIL_READ_BYTES = 2 * 1024 * 1024  # 2 MB tail cap to keep hooks fast

GATE_A_TEXT = (
    "God Mode / Research Gate: Run broad + orthogonal + counter-evidence web searches "
    "(never over-compressed narrow jargon), read raw inputs/recent files (not summaries), "
    "verify real boundaries, and tag claims proven vs guessed."
)


def unquote_arg(val) -> str:
    """Decode JSON-stringified tool arg values (used by Antigravity transcripts)."""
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


def is_skill_md_path(path_val) -> bool:
    norm = unquote_arg(path_val).replace("\\", "/")
    return os.path.basename(norm).lower() == "skill.md"


def read_jsonl_tail(transcript_path: str):
    if not transcript_path or not os.path.isfile(transcript_path):
        return None
    try:
        size = os.path.getsize(transcript_path)
        with open(transcript_path, "rb") as f:
            if size > TAIL_READ_BYTES:
                f.seek(size - TAIL_READ_BYTES)
                f.readline()  # discard partial line
            raw = f.read().decode("utf-8", errors="ignore")
    except OSError:
        return None

    parsed = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            parsed.append(obj)
    return parsed


def classify_tool_call(name: str, args: dict):
    """Return (is_research, is_raw_verify) for a single tool invocation."""
    low = (name or "").lower()
    is_research = False
    is_raw_verify = False

    if low in SEARCH_TOOLS or low in DELEGATE_TOOLS:
        is_research = True
    elif low == "call_mcp_tool":
        srv = unquote_arg(args.get("ServerName")).lower()
        tool = unquote_arg(args.get("ToolName")).lower()
        if srv == "chrome-devtools-mcp" and tool in CHROME_RESEARCH_TOOLS:
            is_research = True

    if low in ("read_file", "read"):
        path = args.get("Path") or args.get("file_path") or args.get("path") or ""
        if not is_skill_md_path(path):
            is_raw_verify = True
    elif low in RAW_VERIFY_TOOLS:
        is_raw_verify = True

    return is_research, is_raw_verify


def analyze_antigravity_transcript(parsed):
    """Return (last_user_step_idx, silent_streak, last_spoken_step, research_calls, raw_verify_calls)."""
    last_user_pos = -1
    last_user_step_idx = -1
    for idx, obj in enumerate(parsed):
        if obj.get("type") == "USER_INPUT":
            last_user_pos = idx
            last_user_step_idx = obj.get("step_index", idx)

    if last_user_pos < 0:
        return -1, 0, -1, 0, 0  # Subagent transcript (no USER_INPUT)

    tail = parsed[last_user_pos + 1 :]
    silent_streak = 0
    last_spoken = -1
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
            last_spoken = step_id
        elif tcs:
            silent_streak += 1

        for tc in tcs:
            if not isinstance(tc, dict):
                continue
            args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
            r, v = classify_tool_call(tc.get("name", ""), args)
            research_calls += int(r)
            raw_verify_calls += int(v)

    return last_user_step_idx, silent_streak, last_spoken, research_calls, raw_verify_calls


def analyze_claude_style_transcript(parsed):
    """Parse Claude Code JSONL (`type == 'user'` / `type == 'assistant'` with content tool_use blocks).

    Returns (recognized: bool, user_prompt: str, research_calls: int, raw_verify_calls: int).
    Fails open (recognized=False) if the transcript doesn't match Claude Code's structure.
    """
    last_user_pos = -1
    last_user_text = ""
    recognized = False

    for idx, obj in enumerate(parsed):
        t = obj.get("type")
        if t in ("user", "assistant"):
            recognized = True
        if t == "user":
            # Exclude tool_result-only user envelopes; find actual human prompt text
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
            content = msg.get("content")
            if isinstance(content, str) and content.strip():
                last_user_pos = idx
                last_user_text = content.strip()
            elif isinstance(content, list):
                texts = [
                    b.get("text", "")
                    for b in content
                    if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
                ]
                joined = " ".join(texts).strip()
                if joined:
                    last_user_pos = idx
                    last_user_text = joined

    if not recognized or last_user_pos < 0:
        return False, "", 0, 0

    research_calls = 0
    raw_verify_calls = 0
    seen_tool_ids = set()

    for obj in parsed[last_user_pos + 1 :]:
        if obj.get("type") != "assistant":
            continue
        msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
        blocks = msg.get("content")
        if not isinstance(blocks, list):
            continue
        for blk in blocks:
            if not isinstance(blk, dict) or blk.get("type") != "tool_use":
                continue
            tid = blk.get("id")
            if tid and tid in seen_tool_ids:
                continue
            if tid:
                seen_tool_ids.add(tid)
            args = blk.get("input") if isinstance(blk.get("input"), dict) else {}
            r, v = classify_tool_call(blk.get("name", ""), args)
            research_calls += int(r)
            raw_verify_calls += int(v)

    return True, last_user_text, research_calls, raw_verify_calls


def manage_silent_state(artifact_dir: str, key: str | None) -> bool:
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


def build_missing_reason(research_calls: int, raw_verify_calls: int) -> str | None:
    missing = []
    if research_calls < 2:
        missing.append(
            f"broad multi-angle online research (only {research_calls} search/delegated research "
            "call(s) ran; run >= 2 orthogonal web searches including counter-evidence/pitfalls)"
        )
    if raw_verify_calls < 1:
        missing.append(
            "non-SKILL raw input inspection or live verification / fresh zero-context blind review"
        )
    if not missing:
        return None
    return (
        "God Mode Stop Gate: Before finalizing, complete the missing gate(s): "
        + "; ".join(missing)
        + ". Then update your answer with proven vs guessed tags."
    )


def handle_antigravity(payload: dict) -> dict:
    event = payload.get("hookEventName") or ""
    user_input = payload.get("lastUserInput") or ""
    if not isinstance(user_input, str):
        user_input = ""
    transcript_path = payload.get("transcriptPath") or ""

    if event == "PreInvocation":
        inv_num = payload.get("invocationNum")
        if not isinstance(inv_num, int):
            inv_num = -1

        if inv_num == 0 and REMIND_RE.search(user_input) and not META_EDIT_RE.search(user_input):
            return {"injectSteps": [{"systemMessage": {"systemMessage": GATE_A_TEXT}}]}

        if inv_num >= SILENT_STREAK_THRESHOLD:
            parsed = read_jsonl_tail(transcript_path)
            if parsed is not None:
                user_step_idx, silent_streak, last_spoken, _, _ = analyze_antigravity_transcript(parsed)
                if user_step_idx >= 0:
                    artifact_dir = payload.get("artifactDirectoryPath") or ""
                    conv_id = payload.get("conversationId") or ""
                    if silent_streak < SILENT_STREAK_THRESHOLD:
                        manage_silent_state(artifact_dir, None)
                    else:
                        bucket = silent_streak // SILENT_STREAK_THRESHOLD
                        key = f"{conv_id}:{user_step_idx}:{last_spoken}:{bucket}"
                        if manage_silent_state(artifact_dir, key):
                            return {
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
                            }
        return {}

    if event == "Stop":
        if (
            payload.get("terminationReason") == "NO_TOOL_CALL"
            and not payload.get("continuationActive", False)
            and GOD_MODE_STOP_RE.search(user_input)
            and not META_EDIT_RE.search(user_input)
        ):
            parsed = read_jsonl_tail(transcript_path)
            if parsed is not None:
                user_step_idx, _, _, research_calls, raw_verify_calls = analyze_antigravity_transcript(parsed)
                if user_step_idx >= 0:
                    reason = build_missing_reason(research_calls, raw_verify_calls)
                    if reason:
                        return {"decision": "continue", "reason": reason}
        return {"decision": ""}

    return {}


def handle_cursor(payload: dict) -> dict:
    event = payload.get("hook_event_name") or ""
    if event == "beforeSubmitPrompt":
        prompt = payload.get("prompt") or ""
        if isinstance(prompt, str) and REMIND_RE.search(prompt) and not META_EDIT_RE.search(prompt):
            return {"continue": True, "agent_message": GATE_A_TEXT}
        return {"continue": True}

    if event == "stop":
        loop_count = payload.get("loop_count", 0)
        if not isinstance(loop_count, int) or loop_count > 0:
            return {}
        parsed = read_jsonl_tail(payload.get("transcript_path") or "")
        if parsed is None:
            return {}
        recognized, prompt, research_calls, raw_verify_calls = analyze_claude_style_transcript(parsed)
        if not recognized:
            return {}  # fail open on unrecognized Cursor transcript schema
        if GOD_MODE_STOP_RE.search(prompt) and not META_EDIT_RE.search(prompt):
            reason = build_missing_reason(research_calls, raw_verify_calls)
            if reason:
                return {"followup_message": reason}
        return {}

    return {}


def handle_claude_or_codex(payload: dict) -> dict:
    event = payload.get("hook_event_name") or ""
    if event == "UserPromptSubmit":
        prompt = payload.get("prompt") or ""
        if isinstance(prompt, str) and REMIND_RE.search(prompt) and not META_EDIT_RE.search(prompt):
            return {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": GATE_A_TEXT,
                }
            }
        return {}

    if event == "Stop":
        if payload.get("stop_hook_active", False):
            return {}
        parsed = read_jsonl_tail(payload.get("transcript_path") or "")
        if parsed is None:
            return {}
        recognized, prompt, research_calls, raw_verify_calls = analyze_claude_style_transcript(parsed)
        if not recognized:
            return {}  # fail open cleanly if transcript schema differs
        if GOD_MODE_STOP_RE.search(prompt) and not META_EDIT_RE.search(prompt):
            reason = build_missing_reason(research_calls, raw_verify_calls)
            if reason:
                return {"decision": "block", "reason": reason}
        return {}

    return {}


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    if not isinstance(payload, dict):
        print("{}")
        return

    if "hookEventName" in payload:
        out = handle_antigravity(payload)
    elif (
        "generation_id" in payload
        or payload.get("hook_event_name") in ("beforeSubmitPrompt", "stop")
    ):
        out = handle_cursor(payload)
    elif "hook_event_name" in payload:
        out = handle_claude_or_codex(payload)
    else:
        out = {}

    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
