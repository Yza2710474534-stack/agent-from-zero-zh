import json
import unittest
from io import BytesIO
from unittest.mock import patch

from agent import offline_decision, request_tool, run_agent
from ollama_backend import make_decider
from study_tools import execute


class AgentTests(unittest.TestCase):
    def test_reads_the_id_it_finds(self):
        trace = []
        answer = run_agent("记忆", trace=trace.append)
        self.assertIn("[N02]", answer)
        self.assertIn("消息列表", answer)
        self.assertIn("find_notes", trace[0])
        self.assertIn('read_note {"note_id": "N02"}', trace[2])

    def test_decision_uses_observed_id(self):
        observation = {"matches": [{"id": "N03", "title": "助手怎样停下来？"}]}
        reply = offline_decision([{
            "role": "tool", "tool_name": "find_notes", "content": json.dumps(observation),
        }])
        self.assertEqual(reply, request_tool("read_note", note_id="N03"))

    def test_no_matches(self):
        trace = []
        self.assertIn("没有这个主题", run_agent("天气", trace=trace.append))
        self.assertFalse(any("read_note" in line for line in trace))

    def test_budget_stops_the_loop(self):
        with self.assertRaisesRegex(RuntimeError, "已用完 2 轮"):
            run_agent("记忆", max_rounds=2, trace=lambda _: None)

    def test_invalid_tools_and_arguments(self):
        for name, args in [
            ("unknown", {}), ("read_note", {"wrong": "N02"}),
            ("read_note", {"note_id": 2}), ("read_note", {"note_id": " "}),
            ("read_note", {"note_id": "N99"}),
        ]:
            with self.subTest(name=name, args=args):
                self.assertIn("error", execute(name, args))

    def test_model_receives_each_tool_result(self):
        first = request_tool("find_notes", topic="记忆")
        first["tool_calls"] += request_tool("read_note", note_id="N02")["tool_calls"]
        replies = [first, {"role": "assistant", "content": "记录在消息列表中。[N02]"}]
        responses = [BytesIO(json.dumps({"message": msg}).encode()) for msg in replies]
        with patch("ollama_backend.urlopen", side_effect=responses) as send:
            answer = run_agent("记忆", make_decider("classroom"), trace=lambda _: None)
        payload = json.loads(send.call_args.args[0].data)
        self.assertEqual([m["tool_name"] for m in payload["messages"][-2:]],
                         ["find_notes", "read_note"])
        self.assertEqual(json.loads(payload["messages"][-1]["content"])["id"], "N02")
        self.assertIn("read_note", [t["function"]["name"] for t in payload["tools"]])
        self.assertIn("[N02]", answer)
