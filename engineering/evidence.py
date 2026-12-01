"""从排序好的候选中挑出预算内的完整证据段。"""
import argparse

from pydantic import BaseModel


class Passage(BaseModel):
    source: str
    text: str

    def render(self):
        return f"[{self.source}] {self.text}"


class SearchResult(BaseModel):
    passages: list[Passage]


class Selection(BaseModel):
    sources: list[str]
    context: str
    used_chars: int


def select_context(passages, budget):
    lines = []
    sources = []
    used = 0
    for passage in passages:
        if passage.source in sources:
            continue
        line = passage.render()
        cost = len(line) + int(bool(lines))  # 片段之间有一个换行
        if used + cost <= budget:
            lines.append(line)
            sources.append(passage.source)
            used += cost
    return Selection(sources=sources, context="\n".join(lines), used_chars=used)


if __name__ == "__main__":
    from engineering.server import search_notes

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, default=160)
    parser.add_argument("--question", default="关闭程序后怎样恢复进度？")
    args = parser.parse_args()
    if args.budget < 1:
        parser.error("预算至少为 1 个字符。")
    hits = search_notes(args.question).passages
    selected = select_context(hits, args.budget)
    print("检索命中", [p.source for p in hits])
    print(f"已用 {selected.used_chars}/{args.budget} 字符，保留来源 {selected.sources}")
    print(selected.context)
