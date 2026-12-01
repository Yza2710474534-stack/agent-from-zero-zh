# 4 · 给助手增加工具

**用 15 分钟实现 `python3 agent.py "考我 N01"`。** 完成后，助手会读出笔记标题作为一道自测题，你可以先自己作答。这个练习会改动本机两份文件。用文本编辑器打开它们，保存时保留缩进。

1. **写函数。** 打开 [study_tools.py](../study_tools.py)，在 `TOOLS = {` 上方添加下面的函数。`NOTES.get(note_id)` 用编号找笔记，找不到时返回 `None`。

   ```python
   def quiz_me(note_id):
       note = NOTES.get(note_id)
       if note is None:
           return {"error": "这个笔记编号不存在。"}
       return {"question": note["title"]}
   ```

2. **登记工具。** 在同一文件的 `TOOLS` 花括号里添加一行。第一个值是要执行的函数，接下来是参数名和用途说明。

   ```python
       "quiz_me": (quiz_me, "note_id", "根据笔记编号出一道自测题。"),
   ```

3. **让决策者选中它。** 在 [agent.py](../agent.py) 的 `offline_decision` 里，把已有的 `if last["role"] == "user":` 分支（含原本的一行 return）替换成下面这段。它识别“考我”和编号之间的一个空格，其余输入继续查目录。

   ```python
       if last["role"] == "user":
           text = last["content"].strip()
           if text.startswith("考我 "):
               return request_tool("quiz_me", note_id=text[3:].strip())
           return request_tool("find_notes", topic=text)
   ```

4. **处理返回的题目。** 在同一函数里，找到 `elif last["tool_name"] == "find_notes":`，在它**正上方**插入下面两行。已有的错误处理会照常处理不存在的编号。

   ```python
       elif last["tool_name"] == "quiz_me":
           answer = result["question"]
   ```

5. **运行。** 在终端输入 `python3 agent.py "考我 N01"`。第一轮应调用 `quiz_me`，第二轮应输出“谁来执行工具？”。再试 `"考我 N99"`，应该得到“这个笔记编号不存在。”。

**如果还在查目录**，检查第 3 步的分支是否在 `return request_tool("find_notes", ...)` 上方。**如果提示缺少 body**，检查第 4 步的分支是否已保存：新工具返回的字段叫 `question`。

[下一步 · 打开第 5 课，给你的改动做验收](05-evaluate.md)
