"""第 10 课：用带标准来源的样例区分漏检、误检和正确拒答。"""
import argparse

from advanced.rag import NoteIndex

# None 表示知识库中没有相应证据。使用片段编号可定位到段落。
CASES = [
    ("关闭程序后怎样恢复进度？", "N04#2"),
    ("超过轮次预算怎么办？", "N03#1"),
    ("谁来执行工具？", "N01#1"),
    ("为什么要保留工具结果？", "N02#1"),
    ("明天香港会下雨吗？", None),
    ("一公斤苹果多少钱？", None),
]


def evaluate(index, threshold):
    matched = rejected = 0
    positive = sum(expected is not None for _, expected in CASES)
    for question, expected in CASES:
        hits = index.search(question, threshold=threshold)
        sources = [doc.metadata["source"] for doc, _ in hits]
        if expected is None:
            correct = not sources
            rejected += correct
        else:
            correct = expected in sources
            matched += correct
        print(f'{"通过" if correct else "待查"} · {question}  预期 {expected or "查空"}  实际 {sources}')
    print(f"有答案题 Hit@2：{matched}/{positive}")
    print(f"无答案题正确查空：{rejected}/{len(CASES) - positive}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=0.15)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error("阈值须在 0 和 1 之间。")
    evaluate(NoteIndex(), args.threshold)
