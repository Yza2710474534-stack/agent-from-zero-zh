import asyncio
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from advanced.progress import Progress
from engineering.api import app
from engineering.evidence import Passage, select_context
from engineering.reliability import read_with_retry


class ContextTests(unittest.TestCase):
    def test_whole_passages_and_newline_cost(self):
        first = Passage(source="N01#1", text="第一段")
        second = Passage(source="N02#1", text="第二段")
        merged = first.render() + "\n" + second.render()
        enough = select_context([first, first, second], len(merged))
        self.assertEqual(enough.context, merged)
        self.assertEqual(enough.used_chars, len(merged))
        self.assertEqual(select_context([first, second], len(merged)-1).sources, ["N01#1"])
        self.assertEqual(select_context([first], len(first.render())-1).sources, [])

    def test_skips_long_hit_and_keeps_shorter_one(self):
        long = Passage(source="long", text="文" * 50)
        short = Passage(source="short", text="文")
        self.assertEqual(select_context([long, short], len(short.render())).sources, ["short"])

    def test_save_new_final_lesson(self):
        self.assertEqual(Progress(completed_lesson=14, next_note="N03").completed_lesson, 14)


class ReliabilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_recovers_once_and_keeps_request_id(self):
        trace = []
        read = AsyncMock(side_effect=[TimeoutError(), "result"])
        self.assertEqual(await read_with_retry(read, "问题", "r1", emit=trace.append), "result")
        self.assertEqual([(e["request_id"], e["attempt"], e["status"]) for e in trace],
                         [("r1", 1, "timeout"), ("r1", 2, "ok")])

    async def test_real_timeout_is_bounded(self):
        events = []
        async def slow(question):
            await asyncio.sleep(2)
        with self.assertRaises(TimeoutError):
            await read_with_retry(slow, "问题", "r2", timeout=0.005, emit=events.append)
        self.assertEqual([e["status"] for e in events], ["timeout", "timeout"])

    async def test_permanent_error_stops_immediately(self):
        read = AsyncMock(side_effect=ValueError())
        events = []
        with self.assertRaises(ValueError):
            await read_with_retry(read, "问题", "r3", emit=events.append)
        read.assert_awaited_once()
        self.assertEqual(events[0]["status"], "error")


class EvidenceAPITests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://lesson")
        self.addAsyncCleanup(self.client.aclose)

    async def test_real_mcp_and_api_routes(self):
        for question, budget, status in [
            ("关闭程序后怎样恢复进度？", 160, "ready"),
            ("关闭程序后怎样恢复进度？", 15, "budget_too_small"),
            ("明天香港会下雨吗？", 160, "no_match"),
        ]:
            with self.subTest(status=status):
                response = await self.client.post("/evidence", json={"question": question, "budget": budget})
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["status"], status)
                self.assertTrue(data["request_id"])
                self.assertEqual(data["used_chars"], len(data["context"]))
                self.assertEqual(data["sources"], ["N04#2"] if status == "ready" else [])

    async def test_invalid_request_never_calls_tool(self):
        with patch("engineering.api.fetch_notes", new_callable=AsyncMock) as read:
            for payload in [{"question": "   "}, {"question": "记忆", "budget": 0}]:
                self.assertEqual((await self.client.post("/evidence", json=payload)).status_code, 422)
            read.assert_not_awaited()

    async def test_translates_tool_failures(self):
        for error, expected in [(TimeoutError(), 504), (RuntimeError(), 502)]:
            with patch("engineering.api.fetch_notes", new_callable=AsyncMock, side_effect=error):
                response = await self.client.post("/evidence", json={"question": "记忆"})
                self.assertEqual(response.status_code, expected)
                self.assertTrue(response.json()["detail"]["request_id"])
