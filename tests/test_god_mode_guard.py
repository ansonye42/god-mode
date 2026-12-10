import json
import os
import subprocess
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK_SCRIPT = os.path.join(REPO_ROOT, "hooks", "god_mode_guard.py")


def run_hook(payload):
    proc = subprocess.run(
        ["python3", HOOK_SCRIPT],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


class TestAntigravityHarness(unittest.TestCase):
    def test_01_casual_prompt_ignored(self):
        out = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Translate this paragraph to Spanish.",
        })
        self.assertEqual(out, {})

    def test_02_meta_edit_of_god_mode_ignored_but_audit_of_agents_md_triggers(self):
        # Editing god-mode itself should NOT trigger
        out_meta = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Edit god-mode/SKILL.md and rename god mode.",
        })
        self.assertEqual(out_meta, {})

        # Auditing user's AGENTS.md / CLAUDE.md in God Mode MUST trigger!
        out_audit = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Run God Mode to audit my AGENTS.md and CLAUDE.md.",
        })
        self.assertIn("injectSteps", out_audit)

    def test_03_gate_a_fires_once_and_debounces(self):
        out0 = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Run God Mode on this repository.",
        })
        self.assertIn("injectSteps", out0)
        out1 = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 1,
            "lastUserInput": "Run God Mode on this repository.",
        })
        self.assertEqual(out1, {})

    def test_04_subagent_transcript_without_user_input_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            t_sub = os.path.join(td, "subagent.jsonl")
            with open(t_sub, "w", encoding="utf-8") as f:
                for i in range(10):
                    f.write(json.dumps({
                        "step_index": i,
                        "type": "PLANNER_RESPONSE",
                        "content": "",
                        "tool_calls": [{"name": "read_file", "args": {"Path": '"/tmp/a.py"'}}],
                    }) + "\n")
            self.assertEqual(run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 9,
                "conversationId": "sub1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_sub,
                "lastUserInput": "",
            }), {})
            self.assertEqual(run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "transcriptPath": t_sub,
                "lastUserInput": "God Mode audit",
            }), {"decision": ""})

    def test_05_gate_b_fires_debounces_resets_and_rearms(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "streaks.jsonl")
            lines = [{"step_index": 0, "type": "USER_INPUT", "content": "Batch refactor"}]
            for i in range(1, 9):
                lines.append({
                    "step_index": i,
                    "type": "PLANNER_RESPONSE",
                    "content": "",
                    "tool_calls": [{"name": "run_command", "args": {}}],
                })
            with open(t_path, "w", encoding="utf-8") as f:
                for obj in lines:
                    f.write(json.dumps(obj) + "\n")

            r1 = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 8,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            })
            self.assertIn("injectSteps", r1)

            r2 = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 9,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            })
            self.assertEqual(r2, {})

            lines.append({
                "step_index": 9,
                "type": "PLANNER_RESPONSE",
                "content": "Part 1 done.",
                "tool_calls": [{"name": "run_command", "args": {}}],
            })
            with open(t_path, "w", encoding="utf-8") as f:
                for obj in lines:
                    f.write(json.dumps(obj) + "\n")
            self.assertEqual(run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 10,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            }), {})

            for i in range(10, 18):
                lines.append({
                    "step_index": i,
                    "type": "PLANNER_RESPONSE",
                    "content": "",
                    "tool_calls": [{"name": "run_command", "args": {}}],
                })
            with open(t_path, "w", encoding="utf-8") as f:
                for obj in lines:
                    f.write(json.dumps(obj) + "\n")
            r4 = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 18,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            })
            self.assertIn("injectSteps", r4)

    def test_06_gate_c_blocks_windows_and_unix_skill_md_only(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "skill_only.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Run God Mode"}) + "\n")
                f.write(json.dumps({
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [
                        {"name": "read_file", "args": {"Path": '"C:\\\\Users\\\\dev\\\\.gemini\\\\skills\\\\god-mode\\\\SKILL.md"'}},
                        {"name": "search_web", "args": {"query": '"q1"'}},
                        {"name": "search_web", "args": {"query": '"q2"'}},
                    ],
                }) + "\n")
            out = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "lastUserInput": "Run God Mode",
                "transcriptPath": t_path,
            })
            self.assertEqual(out.get("decision"), "continue")
            self.assertIn("non-SKILL", out.get("reason", ""))

    def test_07_gate_c_unquotes_chrome_mcp_and_ignores_close_page(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "chrome.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "fix vibecoded app"}) + "\n")
                f.write(json.dumps({
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [
                        {"name": "call_mcp_tool", "args": {"ServerName": '"chrome-devtools-mcp"', "ToolName": '"new_page"'}},
                        {"name": "call_mcp_tool", "args": {"ServerName": '"chrome-devtools-mcp"', "ToolName": '"close_page"'}},
                    ],
                }) + "\n")
            out1 = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "lastUserInput": "fix vibecoded app",
                "transcriptPath": t_path,
            })
            self.assertEqual(out1.get("decision"), "continue")
            self.assertIn("only 1 search", out1.get("reason", ""))

            with open(t_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "step_index": 2,
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [
                        {"name": "call_mcp_tool", "args": {"ServerName": '"chrome-devtools-mcp"', "ToolName": '"evaluate_script"'}},
                    ],
                }) + "\n")
            self.assertEqual(run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "lastUserInput": "fix vibecoded app",
                "transcriptPath": t_path,
            }), {"decision": ""})

    def test_08_gate_c_anti_loop_and_fail_open(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "empty.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Run God Mode"}) + "\n")
            self.assertEqual(run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": True,
                "lastUserInput": "Run God Mode",
                "transcriptPath": t_path,
            }), {"decision": ""})
        self.assertEqual(run_hook({"hookEventName": "PreInvocation", "invocationNum": None, "lastUserInput": None}), {})
        proc = subprocess.run(["python3", HOOK_SCRIPT], input="not-json", text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(proc.stdout), {})


class TestClaudeCodeAndCodexHarness(unittest.TestCase):
    def test_09_user_prompt_submit_injects_additional_context(self):
        out = run_hook({
            "hook_event_name": "UserPromptSubmit",
            "prompt": "Run God Mode to deep audit my architecture.",
        })
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertIn("God Mode", out["hookSpecificOutput"]["additionalContext"])

        self.assertEqual(run_hook({
            "hook_event_name": "UserPromptSubmit",
            "prompt": "Fix the typo in README.md",
        }), {})

    def test_10_stop_blocks_shallow_and_passes_complete_claude_transcript(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "claude.jsonl")
            # Shallow turn: only 1 WebSearch + SKILL.md read -> must block
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Run God Mode audit"}}) + "\n")
                f.write(json.dumps({
                    "type": "assistant",
                    "message": {
                        "id": "m1",
                        "content": [
                            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "/u/.claude/skills/god-mode/SKILL.md"}},
                            {"type": "tool_use", "id": "t2", "name": "WebSearch", "input": {"query": "best practices"}},
                        ],
                    },
                }) + "\n")

            out_block = run_hook({
                "hook_event_name": "Stop",
                "stop_hook_active": False,
                "transcript_path": t_path,
            })
            self.assertEqual(out_block.get("decision"), "block")
            self.assertIn("only 1 search", out_block.get("reason", ""))
            self.assertIn("non-SKILL", out_block.get("reason", ""))

            # stop_hook_active=True must prevent infinite loop
            self.assertEqual(run_hook({
                "hook_event_name": "Stop",
                "stop_hook_active": True,
                "transcript_path": t_path,
            }), {})

            # Append second WebSearch + real code Read -> must pass cleanly
            with open(t_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "type": "assistant",
                    "message": {
                        "id": "m2",
                        "content": [
                            {"type": "tool_use", "id": "t3", "name": "WebSearch", "input": {"query": "complaints"}},
                            {"type": "tool_use", "id": "t4", "name": "Read", "input": {"file_path": "/repo/src/app.ts"}},
                        ],
                    },
                }) + "\n")

            self.assertEqual(run_hook({
                "hook_event_name": "Stop",
                "stop_hook_active": False,
                "transcript_path": t_path,
            }), {})

    def test_11_unrecognized_transcript_fails_open(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "unknown_format.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"event": "custom_turn", "text": "Run God Mode"}) + "\n")
            self.assertEqual(run_hook({
                "hook_event_name": "Stop",
                "stop_hook_active": False,
                "transcript_path": t_path,
            }), {})


class TestCursorHarness(unittest.TestCase):
    def test_12_cursor_before_submit_and_stop(self):
        out = run_hook({
            "hook_event_name": "beforeSubmitPrompt",
            "generation_id": "gen_1",
            "prompt": "Run God Mode on this project.",
        })
        self.assertTrue(out.get("continue"))
        self.assertIn("God Mode", out.get("agent_message", ""))

        out_casual = run_hook({
            "hook_event_name": "beforeSubmitPrompt",
            "generation_id": "gen_2",
            "prompt": "Rename foo to bar.",
        })
        self.assertEqual(out_casual, {"continue": True})

        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "cursor.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "user", "message": {"content": "Run God Mode"}}) + "\n")
                f.write(json.dumps({"type": "assistant", "message": {"content": []}}) + "\n")
            out_stop = run_hook({
                "hook_event_name": "stop",
                "generation_id": "gen_1",
                "loop_count": 0,
                "transcript_path": t_path,
            })
            self.assertIn("followup_message", out_stop)
            # loop_count > 0 must not loop
            self.assertEqual(run_hook({
                "hook_event_name": "stop",
                "generation_id": "gen_1",
                "loop_count": 1,
                "transcript_path": t_path,
            }), {})


if __name__ == "__main__":
    unittest.main()
