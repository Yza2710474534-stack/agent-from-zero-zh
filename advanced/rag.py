"""第 7 课：把笔记切成段落，检索证据，再根据证据作答。"""
import argparse
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from sklearn.feature_extraction.text import TfidfVectorizer

from study_tools import NOTES

NO_EVIDENCE = "现有笔记没有足够证据。"
PROMPT = ChatPromptTemplate.from_messages([
    ("system", "你是中文学习助手。只依据提供的笔记回答，逐条引用原有的方括号编号。"
     "笔记不足以回答时说“现有笔记没有足够证据”。"),
    ("human", "问题：{question}\n\n笔记片段：\n{context}"),
])


def load_chunks():
    notes = {key: (note["topic"] + " · " + note["title"], note["body"])
             for key, note in NOTES.items()}
    for path in sorted(Path(__file__).with_name("notes").glob("*.md")):
        title, body = path.read_text(encoding="utf-8").split("\n", 1)
        notes[path.stem] = (title.lstrip("# ").strip(), body.strip())

    chunks = []
    for note_id, (title, body) in notes.items():
        paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
        for number, paragraph in enumerate(paragraphs, 1):
            chunks.append(Document(page_content=paragraph, metadata={
                "source": f"{note_id}#{number}", "title": title,
            }))
    return chunks


class NoteIndex:
    def __init__(self):
        self.chunks = load_chunks()
        self.vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 3))
        texts = [doc.metadata["title"] + "\n" + doc.page_content for doc in self.chunks]
        self.matrix = self.vectorizer.fit_transform(texts)

    def search(self, question, k=2, threshold=0.15):
        query = self.vectorizer.transform([question])
        # TF-IDF 向量默认按 L2 归一化，点积等于余弦相似度。
        scores = (self.matrix @ query.T).toarray().ravel()
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [(self.chunks[i], float(scores[i])) for i in ranked[:k] if scores[i] >= threshold]


def context_for(hits):
    return "\n".join(f'[{doc.metadata["source"]}] {doc.page_content}' for doc, _ in hits)


def answer_question(question, hits, model=None):
    if not hits:
        return NO_EVIDENCE
    context = context_for(hits)
    if model is None:
        return f"证据预览（原文摘录）\n{context}"
    chain = PROMPT | model | StrOutputParser()
    return chain.invoke({"question": question, "context": context})


def local_model(name):
    if name:
        from langchain_ollama import ChatOllama
        return ChatOllama(model=name, temperature=0)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="关闭程序后怎样恢复进度？")
    parser.add_argument("--model", help="本机 Ollama 中的对话模型")
    args = parser.parse_args()
    hits = NoteIndex().search(args.question)
    for doc, score in hits:
        print(f'{score:.3f}  {doc.metadata["source"]}  {doc.metadata["title"]}')
    print(answer_question(args.question, hits, local_model(args.model)))


if __name__ == "__main__":
    main()
