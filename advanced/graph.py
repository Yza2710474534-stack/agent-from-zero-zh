"""第 8 课：显式编排检索、回答和缺少证据三种节点。"""
import argparse
from typing import TypedDict

from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph

from advanced.rag import NO_EVIDENCE, NoteIndex, answer_question, local_model


class StudyState(TypedDict, total=False):
    question: str
    hits: list[tuple[Document, float]]
    answer: str


def build_graph(index, model=None):
    def retrieve(state):
        return {"hits": index.search(state["question"])}

    def route(state):
        return "answer" if state["hits"] else "no_evidence"

    def answer(state):
        return {"answer": answer_question(state["question"], state["hits"], model)}

    def no_evidence(state):
        return {"answer": NO_EVIDENCE}

    builder = StateGraph(StudyState)
    builder.add_node("retrieve", retrieve)
    builder.add_node("write_answer", answer)
    builder.add_node("no_evidence", no_evidence)
    builder.add_edge(START, "retrieve")
    builder.add_conditional_edges("retrieve", route, {"answer": "write_answer", "no_evidence": "no_evidence"})
    builder.add_edge("write_answer", END)
    builder.add_edge("no_evidence", END)
    return builder.compile()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="关闭程序后怎样恢复进度？")
    parser.add_argument("--model", help="有证据时用于生成答案的本地 Ollama 模型")
    args = parser.parse_args()
    graph = build_graph(NoteIndex(), local_model(args.model))
    for update in graph.stream({"question": args.question}, stream_mode="updates"):
        for node, fields in update.items():
            print(f"经过节点 · {node}")
            if "hits" in fields:
                print("检索结果", [doc.metadata["source"] for doc, _ in fields["hits"]])
            if "answer" in fields:
                print(fields["answer"])


if __name__ == "__main__":
    main()
