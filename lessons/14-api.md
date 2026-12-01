# 14 · 用 FastAPI 把笔记检索交给其他程序

**20 分钟。向本机接口发一个问题，再从终端日志找到这次请求。** 这个接口输出可供模型使用的证据和来源。它把前三课串起来：调用 MCP 工具，处理只读超时，再按请求的预算选择段落。后续可以把返回的 `context` 交给第 7 课的生成步骤。

1. **启动服务。** 在仓库根目录激活工程篇环境，执行 `python -m uvicorn engineering.api:app --host 127.0.0.1 --port 8000`。保持这个终端打开。地址只监听本机。
2. **提交第一道题。** 打开本机的 `http://127.0.0.1:8000/docs`，展开 **POST /evidence**，点 **Try it out**，在请求体中粘贴下面的 JSON 后点 **Execute**。也可以从第二个终端用 HTTP 客户端向同一路径发送 JSON。如果本机没有网络，文档页的交互脚本可能无法加载；下方 Python 命令只连接本机。

   ```json
   {"question": "关闭程序后怎样恢复进度？", "budget": 160}
   ```

   ```bash
   python -c "import json, urllib.request as u; data=json.dumps(dict(question='关闭程序后怎样恢复进度？', budget=160)).encode(); req=u.Request('http://127.0.0.1:8000/evidence', data=data, headers={'Content-Type':'application/json'}); print(u.urlopen(req).read().decode())"
   ```

3. **核对来源和日志。** 预期 HTTP 200，响应含 `status: ready`、`sources: ["N04#2"]`、带引用的 `context` 和 `request_id`。在服务终端里找相同的编号。如果需要诊断一次很慢的请求，读那一行的 `elapsed_ms` 和 `attempt`。
4. **验证三种边界。** 保持问题不变，把预算改成 15，预期 HTTP 200 和 `budget_too_small`。改问“明天香港会下雨吗？”，预期 HTTP 200 和 `no_match`。把预算改为 0，预期 HTTP 422，校验会在调用工具前拦下它。对照[接口代码](../engineering/api.py)里的输入模型和响应类型。[FastAPI 请求体文档](https://fastapi.tiangolo.com/tutorial/body/)
5. **完成验收。** 在服务终端按 Ctrl+C 结束服务。运行 `python -m unittest discover -s engineering/tests -v`。选一个自己的问题，写下“期望来源、预算、预期状态”作为新用例。你现在能从 HTTP 状态一路查到工具尝试和原始笔记。

这个本机练习为每次检索启动一个 MCP 子进程，便于观察完整调用过程。部署到多人服务时，进程复用、访问控制和并发限额都需要单独设计。
