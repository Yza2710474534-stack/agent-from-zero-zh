# 8 · 用 LangGraph 决定下一步

**15 分钟。让助手在证据充足时回答，查空时直接结束。** 第 7 课给你一组候选段落。现在把检索和回答放到不同的节点，每次运行都能看到经过了哪条路径。

```mermaid
flowchart LR
    S([开始]) --> R[retrieve 查笔记]
    R -->|有候选片段| A[write_answer 组织回答]
    R -->|无候选片段| N[no_evidence 说明缺口]
    A --> E([结束])
    N --> E
```

1. **走一次有证据的路径。** 运行 `python -m advanced.graph "关闭程序后怎样恢复进度？"`。终端依次显示 `retrieve`、命中的段落编号、`write_answer`。带上 `--model 你的模型名` 时，这个回答节点会根据段落调用本机模型。
2. **走一次查空的路径。** 运行 `python -m advanced.graph "明天香港会下雨吗？"`。这次看到 `retrieve → no_evidence` 和“现有笔记没有足够证据”。这条路径不会调用生成模型。
3. **跟踪状态。** 打开 [advanced/graph.py](../advanced/graph.py)。`StudyState` 记录 `question`（问题）、`hits`（检索结果）和 `answer`（回答）。节点只返回自己更新的字段。检索节点写入 `hits` 后，`route` 读取这项，条件边据此选择下一个节点。`compile()` 得到可运行的图，`stream(..., stream_mode="updates")` 显示每个节点的更新。[LangGraph 图 API](https://docs.langchain.com/oss/python/langgraph/graph-api)
4. **做一个反事实实验。** 在 `retrieve` 中临时把 `index.search(state["question"])` 改为 `index.search(state["question"], threshold=0.9)`。再查“关闭程序后怎样恢复进度？”。默认笔记下，原先约 0.397 的候选会被过滤，流程转向 `no_evidence`。把阈值改回去，再运行一次确认路径恢复。

**自测**：终端已经显示命中 N04#2，但模型回答漏了引用。先检查哪个节点？检查 `write_answer` 的提示和输出；检索节点已经找到了正确的材料。

[下一课 · 让助手在下次打开时记得你学到哪里](09-memory.md)
