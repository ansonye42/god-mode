import json
import os
import subprocess
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK_SCRIPT = os.path.join(REPO_ROOT, "hooks", "antigravity", "god_mode_guard.py")


def run_hook(payload):
    proc = subprocess.run(
        ["python3", HOOK_SCRIPT],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


class TestGodModeGuard(unittest.TestCase):
    def test_01_casual_prompt_ignored(self):
        out = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Translate this paragraph to Spanish.",
        })
        self.assertEqual(out, {})

    def test_02_meta_edit_prompt_does_not_trigger_gate_a(self):
        out = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Edit line 3 of god-mode SKILL.md and rename the section.",
        })
        self.assertEqual(out, {})

    def test_03_meta_naming_prompt_does_not_trigger_gate_c(self):
        out = run_hook({
            "hookEventName": "Stop",
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
            "lastUserInput": "Let's keep it named God Mode and proceed.",
        })
        self.assertEqual(out, {"decision": ""})

    def test_04_god_mode_prompt_triggers_gate_a_once(self):
        out0 = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Run God Mode on this repository.",
        })
        self.assertIn("injectSteps", out0)
        msg = out0["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("search_web", msg)

        out1 = run_hook({
            "hookEventName": "PreInvocation",
            "invocationNum": 1,
            "lastUserInput": "Run God Mode on this repository.",
        })
        self.assertEqual(out1, {})

    def test_05_subagent_transcript_without_user_input_ignored(self):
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

            out_pre = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 9,
                "conversationId": "sub1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_sub,
                "lastUserInput": "",
            })
            self.assertEqual(out_pre, {})

            out_stop = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "transcriptPath": t_sub,
                "lastUserInput": "God Mode audit",
            })
            self.assertEqual(out_stop, {"decision": ""})

    def test_06_gate_b_fires_debounces_resets_and_rearms(self):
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

            # First 8-round silent streak fires
            r1 = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 8,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            })
            self.assertIn("injectSteps", r1)

            # Debounced on round 9
            r2 = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 9,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            })
            self.assertEqual(r2, {})

            # Visible progress update resets streak and clears debounce state
            lines.append({
                "step_index": 9,
                "type": "PLANNER_RESPONSE",
                "content": "Part 1 done.",
                "tool_calls": [{"name": "run_command", "args": {}}],
            })
            with open(t_path, "w", encoding="utf-8") as f:
                for obj in lines:
                    f.write(json.dumps(obj) + "\n")
            r3 = run_hook({
                "hookEventName": "PreInvocation",
                "invocationNum": 10,
                "conversationId": "c1",
                "artifactDirectoryPath": td,
                "transcriptPath": t_path,
                "lastUserInput": "Batch refactor",
            })
            self.assertEqual(r3, {})

            # Second 8-round silent streak fires again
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

    def test_07_gate_c_blocks_when_only_skill_md_was_read(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "skill_only.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Run God Mode"}) + "\n")
                f.write(json.dumps({
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [
                        {"name": "read_file", "args": {"Path": '"/home/user/.gemini/config/skills/god-mode/SKILL.md"'}},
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

    def test_08_gate_c_blocks_single_shallow_search(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "shallow.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Run deep audit"}) + "\n")
                f.write(json.dumps({
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [
                        {"name": "read_file", "args": {"Path": '"/repo/app.py"'}},
                        {"name": "search_web", "args": {"query": '"single query"'}},
                    ],
                }) + "\n")
            out = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "lastUserInput": "Run deep audit",
                "transcriptPath": t_path,
            })
            self.assertEqual(out.get("decision"), "continue")
            self.assertIn("only 1 search", out.get("reason", ""))

    def test_09_gate_c_unquotes_chrome_mcp_and_ignores_close_page(self):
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
            out2 = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "lastUserInput": "fix vibecoded app",
                "transcriptPath": t_path,
            })
            self.assertEqual(out2, {"decision": ""})

    def test_10_gate_c_passes_with_two_searches_and_raw_read(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "good.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Run God Mode"}) + "\n")
                f.write(json.dumps({
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [
                        {"name": "search_web", "args": {"query": '"best practices"'}},
                        {"name": "search_web", "args": {"query": '"failure modes"'}},
                        {"name": "read_file", "args": {"Path": '"/repo/main.py"'}},
                    ],
                }) + "\n")
            out = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "lastUserInput": "Run God Mode",
                "transcriptPath": t_path,
            })
            self.assertEqual(out, {"decision": ""})

    def test_11_gate_c_anti_loop_on_continuation_active(self):
        with tempfile.TemporaryDirectory() as td:
            t_path = os.path.join(td, "empty.jsonl")
            with open(t_path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Run God Mode"}) + "\n")
            out = run_hook({
                "hookEventName": "Stop",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": True,
                "lastUserInput": "Run God Mode",
                "transcriptPath": t_path,
            })
            self.assertEqual(out, {"decision": ""})

    def test_12_null_and_malformed_inputs_fail_open(self):
        self.assertEqual(run_hook({"hookEventName": "PreInvocation", "invocationNum": None, "lastUserInput": None}), {})
        proc = subprocess.run(
            ["python3", HOOK_SCRIPT],
            input="not-json",
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(proc.stdout), {})


if __name__ == "__main__":
    unittest.main()
