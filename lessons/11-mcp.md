# 11 · 用 MCP 在两个程序之间调用工具

**20 分钟。把检索工具放进一个进程，让另一个进程自己发现它。** 第 6 课直接调用 Python 对象。现在设想你写了两款学习应用，都想使用同一份笔记。MCP（Model Context Protocol，模型上下文协议）给它们一种共同的方式询问“你提供哪些工具？每个工具接受什么参数？”

1. **安装工程篇依赖。** 进入仓库根目录，激活[第 6 课的虚拟环境](06-langchain.md)，执行 `python -m pip install -r engineering/requirements.txt`。课程固定使用官方 Python SDK 1.30.0，代码按该版本的接口编写。[对应版本的 SDK](https://github.com/modelcontextprotocol/python-sdk/tree/v1.30.0)
2. **发出问题。** 执行 `python -m engineering.client "关闭程序后怎样恢复进度？"`。客户端会自动启动本机的笔记服务。第一行应显示 `发现工具 search_notes 参数 ['question']`，后面返回的 JSON 有 `"source": "N04#2"` 和笔记原文。完成这一轮无需模型或 API Key。
3. **把输出对回代码。** 在[客户端](../engineering/client.py)依次找到 `initialize`、`list_tools` 和 `call_tool`。它们分别建立会话、取得工具说明、传入问题。在[服务端](../engineering/server.py)找到 `@server.tool()`，它把第 7 课的检索器公开为工具。`stdio` 表示两个进程通过标准输入输出交换协议消息；服务端需要写调试文字时用标准错误。
4. **验证协议成功与查空的区别。** 预测并运行 `python -m engineering.client "明天香港会下雨吗？"`。客户端仍然能发现工具，结果却是 `"passages": []`。如果能发现工具但结果为空，先检查知识库里有没有相应材料。

**一分钟自测**：只看输出，指出哪一行来自“发现工具”，哪一段来自“执行工具”。[下一课 · 决定哪些段落放进上下文](12-context.md)
