"""给只读调用设置超时，并用同一请求编号串起各次尝试。"""
import argparse
import asyncio
import json
import sys
from time import monotonic
from uuid import uuid4

from engineering.client import fetch_notes


def log_event(event):
    print(json.dumps(event, ensure_ascii=False), file=sys.stderr, flush=True)


async def read_with_retry(read, question, request_id, *, timeout=10, emit=log_event):
    for attempt in (1, 2):
        started = monotonic()
        event = {"request_id": request_id, "operation": "search_notes", "attempt": attempt}
        try:
            result = await asyncio.wait_for(read(question), timeout=timeout)
        except TimeoutError:
            event["status"] = "timeout"
            if attempt == 2:
                raise
        except Exception:
            event["status"] = "error"
            raise
        else:
            event["status"] = "ok"
            return result
        finally:
            event["elapsed_ms"] = round((monotonic() - started) * 1000)
            emit(event)
        await asyncio.sleep(0.1)


async def demo(scenario):
    calls = 0

    async def read(question):
        nonlocal calls
        calls += 1
        if scenario == "always-slow" or (scenario == "slow-once" and calls == 1):
            await asyncio.sleep(20)
        return await fetch_notes(question)

    result = await read_with_retry(read, "关闭程序后怎样恢复进度？", uuid4().hex, timeout=8)
    print("检索命中", [p.source for p in result.passages])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["ok", "slow-once", "always-slow"])
    args = parser.parse_args()
    try:
        asyncio.run(demo(args.scenario))
    except TimeoutError:
        parser.exit(1, "两次只读调用均超时，本次停止。\n")
