"""第 6 课：把第 2 课的函数交给 LangChain。"""
import argparse
import json

from langchain.tools import tool
from langchain_core.messages import ToolCall

from study_tools import find_notes, read_note


@tool
def search_notes(topic: str) -> dict:
    """按中文主题词查笔记目录，返回笔记编号和标题。"""
    return find_notes(topic)


@tool
def open_note(note_id: str) -> dict:
    """用目录中的编号读取学习笔记正文。"""
    return read_note(note_id)


def walkthrough(topic):
    # 手工构造与模型输出相同的请求，便于逐步核对参数和结果。
    lookup = ToolCall(name=search_notes.name, args={"topic": topic}, id="demo-1", type="tool_call")
    observation = search_notes.invoke(lookup)
    yield observation
    matches = json.loads(observation.content)["matches"]
    if matches:
        read = ToolCall(name=open_note.name, args={"note_id": matches[0]["id"]},
                        id="demo-2", type="tool_call")
        yield open_note.invoke(read)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="记忆")
    parser.add_argument("--model", help="本机 Ollama 中支持工具调用的模型")
    args = parser.parse_args()
    if args.model:
        from langchain.agents import create_agent
        from langchain_ollama import ChatOllama

        agent = create_agent(
            ChatOllama(model=args.model, temperature=0),
            tools=[search_notes, open_note],
            system_prompt="用中文。先查主题目录，再按编号读正文。依据正文回答并引用编号。查空就说明缺少笔记。",
        )
        result = agent.invoke({"messages": [("user", args.question)]}, {"recursion_limit": 12})
        for message in result["messages"]:
            message.pretty_print()
    else:
        print("手动指定调用 · 工具参数", search_notes.args)
        for observation in walkthrough(args.question):
            print(observation.tool_call_id, observation.name, observation.content)


if __name__ == "__main__":
    main()
