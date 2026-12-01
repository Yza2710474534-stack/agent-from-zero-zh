"""发现并调用本机 MCP 工具。"""
import argparse
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from engineering.evidence import SearchResult


async def fetch_notes(question, show_tools=False):
    server = StdioServerParameters(command=sys.executable, args=["-m", "engineering.server"])
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            if show_tools:
                catalog = await session.list_tools()
                for tool in catalog.tools:
                    print("发现工具", tool.name, "参数", list(tool.inputSchema["properties"]))
            result = await session.call_tool("search_notes", {"question": question})
    if result.isError:
        raise RuntimeError("笔记工具执行失败。")
    return SearchResult.model_validate(result.structuredContent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="关闭程序后怎样恢复进度？")
    args = parser.parse_args()
    result = asyncio.run(fetch_notes(args.question, show_tools=True))
    print(result.model_dump_json(indent=2))
