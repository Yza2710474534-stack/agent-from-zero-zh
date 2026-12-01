"""使用 MCP 的标准输入输出传输，把笔记检索提供给另一个进程。"""
from mcp.server.fastmcp import FastMCP

from advanced.rag import NoteIndex
from engineering.evidence import Passage, SearchResult

server = FastMCP("学习笔记", log_level="ERROR")
index = NoteIndex()


@server.tool()
def search_notes(question: str) -> SearchResult:
    """搜索中文学习笔记并按相关性返回带来源编号的段落。"""
    hits = index.search(question)
    return SearchResult(passages=[
        Passage(source=doc.metadata["source"], text=doc.page_content) for doc, _ in hits
    ])


if __name__ == "__main__":
    server.run(transport="stdio")
