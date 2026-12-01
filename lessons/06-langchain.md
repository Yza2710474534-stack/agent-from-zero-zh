# 6 · 让 LangChain 调用你的笔记工具

**15 分钟。先让工具查“记忆”，再追踪 N02 从哪条请求回来。** 本课复用第 2 课的笔记函数，无须先完成第 4 课的代码修改。

1. **准备环境。** 在仓库根目录执行下方命令。先看第一行的版本，使用 Python 3.11–3.14。若 macOS 的 `python3` 是 3.9，可用已安装的新版解释器（如 `python3.12`）执行创建环境的那行。首次安装耗时取决于网络，后续四课沿用这个环境。

   ```bash
   python3 --version
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r advanced/requirements.txt
   ```

   Windows PowerShell 可用 `py -3.12 -m venv .venv`（按已安装的版本调整），再用 `.\.venv\Scripts\Activate.ps1` 激活。如果激活脚本受限，直接用 `.\.venv\Scripts\python.exe` 替代后续命令开头的 `python`。

2. **运行第一次调用。** 执行 `python -m advanced.tools 记忆`。第一行会显示工具接受文本参数 `topic`。接着你会看到两条有编号的观察。

   | 调用编号 | 工具 | 返回了什么 |
   | --- | --- | --- |
   | demo-1 | search_notes | 匹配的笔记编号 N02 和标题 |
   | demo-2 | open_note | N02 的正文，里面提到“消息列表” |

3. **读一段代码。** 在 [advanced/tools.py](../advanced/tools.py) 找到 `@tool`。框架根据函数签名里的 `topic: str` 说明如何传参，根据函数说明告诉模型什么时候使用它。`walkthrough` 手工构造 `ToolCall`；工具执行后，`ToolMessage.tool_call_id` 将结果关联到原请求。
4. **预测一次查空。** 把主题换成“天气”。先写下你预计能看到几个调用编号，再运行 `python -m advanced.tools 天气`。预期只有 demo-1，它返回空目录；没有编号可供第二个工具读取。
5. **选修，让模型决定动作。** 启动本机 Ollama，用 `ollama list` 找到支持工具调用的已安装模型名，替换下面的占位文字。观察输出里的工具名、参数和最终引用。模型若提前回答，就记录它跳过了哪次调用。代码里的 `create_agent` 把工具交给模型，并把执行结果送回对话。[Ollama 设置](https://docs.ollama.com/quickstart) · [LangChain 工具文档](https://docs.langchain.com/oss/python/langchain/tools)

   ```bash
   python -m advanced.tools "请查记忆这个主题，再读正文告诉我结果存在哪里。" --model 你的模型名
   ```

[下一课 · 让助手从更长的笔记里定位段落](07-rag.md)
