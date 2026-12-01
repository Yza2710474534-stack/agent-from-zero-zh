"""学习助手能使用的笔记和工具。先读这个文件，再读 agent.py。"""

NOTES = {
    "N01": {
        "topic": "工具调用",
        "title": "谁来执行工具？",
        "body": "模型提出工具名称和参数，程序检查请求并执行函数，然后把结果交回模型。",
    },
    "N02": {
        "topic": "记忆",
        "title": "为什么要保留工具结果？",
        "body": "本轮对话把工具结果保存在消息列表中，下一次决策就能使用刚刚查到的信息。",
    },
    "N03": {
        "topic": "停止条件",
        "title": "助手怎样停下来？",
        "body": "证据足够时给出答案，查不到时说明缺口，超过轮次预算时由程序终止。",
    },
}


def find_notes(topic):
    """按主题查目录，只返回编号和标题。"""
    query = topic.strip().casefold()
    matches = [
        {"id": note_id, "title": note["title"]}
        for note_id, note in NOTES.items()
        if query and query in note["topic"].casefold()
    ]
    return {"matches": matches}


def read_note(note_id):
    """用目录中的编号读取正文。"""
    note = NOTES.get(note_id)
    if note is None:
        return {"error": "这个笔记编号不存在。"}
    return {"id": note_id, "body": note["body"]}


# 每项依次记录函数、参数名、给决策者看的说明。
TOOLS = {
    "find_notes": (find_notes, "topic", "用简短主题词搜索目录，返回编号和标题。"),
    "read_note": (read_note, "note_id", "用目录返回的笔记编号读取正文。"),
}


def execute(name, arguments):
    if name not in TOOLS:
        return {"error": "工具不存在。"}
    function, parameter, _ = TOOLS[name]
    if not isinstance(arguments, dict) or set(arguments) != {parameter}:
        return {"error": f"请只传入参数 {parameter}。"}
    value = arguments[parameter]
    if not isinstance(value, str) or not value.strip():
        return {"error": f"{parameter} 必须是非空文本。"}
    return function(value.strip())


def tool_schemas():
    definitions = []
    for name, (_, parameter, description) in TOOLS.items():
        definitions.append({
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {parameter: {"type": "string"}},
                    "required": [parameter],
                },
            },
        })
    return definitions
