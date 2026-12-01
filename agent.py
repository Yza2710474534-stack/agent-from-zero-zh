"""运行示例：python3 agent.py 记忆"""
import argparse
import json

from study_tools import execute

INSTRUCTION = (
    "你是学习笔记助手。先用简短主题词查目录，再用返回的编号读正文。"
    "只用查到的正文回答，并附上笔记编号。目录为空时说明缺少笔记。使用中文。"
)


def request_tool(name, **arguments):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"function": {"name": name, "arguments": arguments}}],
    }


def offline_decision(messages):
    """固定规则充当决策者，让每个中间结果都可以复现。"""
    last = messages[-1]
    if last["role"] == "user":
        return request_tool("find_notes", topic=last["content"])
    result = json.loads(last["content"])
    if "error" in result:
        answer = result["error"]
    elif last["tool_name"] == "find_notes":
        if result["matches"]:
            return request_tool("read_note", note_id=result["matches"][0]["id"])
        answer = "笔记中没有这个主题。试试工具调用、记忆或停止条件。"
    else:
        answer = f'{result["body"]} [{result["id"]}]'
    return {"role": "assistant", "content": answer}


def run_agent(question, decide=offline_decision, max_rounds=5, trace=print):
    messages = [
        {"role": "system", "content": INSTRUCTION},
        {"role": "user", "content": question},
    ]
    for turn in range(1, max_rounds + 1):
        reply = decide(messages)
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:
            answer = reply.get("content", "").strip()
            if not answer:
                raise ValueError("决策者没有给出答案或工具请求。")
            trace(f"第 {turn} 轮 · 回答")
            return answer
        for call in calls:
            function = call["function"]
            name = function["name"]
            arguments = function.get("arguments", {})
            trace(f"第 {turn} 轮 · 调用 {name} {json.dumps(arguments, ensure_ascii=False)}")
            result = execute(name, arguments)
            observation = json.dumps(result, ensure_ascii=False)
            trace(f"         观察 {observation}")
            messages.append({"role": "tool", "tool_name": name, "content": observation})
    raise RuntimeError(f"已用完 {max_rounds} 轮，尚未生成最终回答。")


def main():
    parser = argparse.ArgumentParser(description="观察学习助手的决策和工具结果。")
    parser.add_argument("question", nargs="?", default="工具调用", help="离线模式请输入主题词")
    parser.add_argument("--model", help="已在本机 Ollama 安装、支持工具调用的模型名")
    parser.add_argument("--max-rounds", type=int, default=5, help="最多允许多少次决策")
    args = parser.parse_args()
    if args.max_rounds < 1:
        parser.error("--max-rounds 至少为 1。")
    decide = offline_decision
    if args.model:
        from ollama_backend import make_decider
        decide = make_decider(args.model)
    try:
        print(run_agent(args.question, decide, args.max_rounds))
    except (RuntimeError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"停止：{error}\n")


if __name__ == "__main__":
    main()
