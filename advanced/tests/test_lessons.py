import json
import tempfile
import unittest
from pathlib import Path

import httpx
from langchain.agents import create_agent
from langchain_ollama import ChatOllama
from pydantic import ValidationError

from advanced.evaluate import CASES
from advanced.graph import build_graph
from advanced.progress import Progress, load_progress, save_if_confirmed
from advanced.rag import NO_EVIDENCE, NoteIndex, answer_question
from advanced.tools import open_note, search_notes, walkthrough


def scripted_model(handler):
    """在 HTTP 边界替换本地模型，保留 LangChain 的真实序列化和消息解析。"""
    def respond(request):
        message = handler(json.loads(request.content))
        data = {"model": "classroom", "message": {"role": "assistant", **message}, "done": True}
        return httpx.Response(200, json=data)
    return ChatOllama(model="classroom", client_kwargs={"transport": httpx.MockTransport(respond)})


class AdvancedLessons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = NoteIndex()

    def test_tool_calls(self):
        observations = list(walkthrough("记忆"))
        self.assertEqual([m.tool_call_id for m in observations], ["demo-1", "demo-2"])
        self.assertEqual(json.loads(observations[-1].content)["id"], "N02")
        self.assertEqual(len(list(walkthrough("天气"))), 1)

    def test_model_agent_executes_a_tool_and_receives_result(self):
        def reply(body):
            if body["messages"][-1]["role"] == "user":
                self.assertIn("open_note", [t["function"]["name"] for t in body["tools"]])
                return {"content": "", "tool_calls": [
                    {"function": {"name": "open_note", "arguments": {"note_id": "N02"}}}]}
            self.assertEqual(body["messages"][-1]["role"], "tool")
            self.assertIn("消息列表", body["messages"][-1]["content"])
            return {"content": "消息列表保存本轮结果。[N02]"}
        agent = create_agent(scripted_model(reply), [search_notes, open_note])
        result = agent.invoke({"messages": [("user", "读 N02")]})
        self.assertIn("[N02]", result["messages"][-1].content)

    def test_labelled_queries(self):
        for question, expected in CASES:
            with self.subTest(question=question):
                sources = [doc.metadata["source"] for doc, _ in self.index.search(question)]
                if expected:
                    self.assertIn(expected, sources)
                else:
                    self.assertEqual(sources, [])

    def test_rag_supplies_grounding_to_the_generator(self):
        question = CASES[0][0]
        def reply(body):
            prompt = body["messages"][-1]["content"]
            self.assertIn(question, prompt)
            self.assertIn("[N04#2]", prompt)
            self.assertIn("读取上次保存的记录", prompt)
            self.assertNotIn("[N01#1]", prompt)
            return {"content": "重开后读取上次进度。[N04#2]"}
        self.assertIn("[N04#2]", answer_question(question, self.index.search(question), scripted_model(reply)))

    def test_graph_routes(self):
        graph = build_graph(self.index)
        for question, last in [(CASES[0][0], "write_answer"), (CASES[-1][0], "no_evidence")]:
            with self.subTest(question=question):
                events = list(graph.stream({"question": question}, stream_mode="updates"))
                self.assertEqual([next(iter(e)) for e in events], ["retrieve", last])
                if last == "no_evidence":
                    self.assertEqual(events[-1][last]["answer"], NO_EVIDENCE)

    def test_persist_only_after_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "progress.sqlite3"
            record = Progress(completed_lesson=8, next_note="N02")
            self.assertFalse(save_if_confirmed(path, record, lambda _: "取消"))
            self.assertFalse(path.exists())
            self.assertTrue(save_if_confirmed(path, record, lambda _: "确认"))
            self.assertEqual(load_progress(path), record)
            new = Progress(completed_lesson=9, next_note="N03")
            self.assertFalse(save_if_confirmed(path, new, lambda _: ""))
            self.assertEqual(load_progress(path), record)

    def test_invalid_progress(self):
        with self.assertRaises(ValidationError):
            Progress(completed_lesson=11, next_note="N02")
