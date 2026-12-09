from app.rag.hybrid import build_hybrid_retriever
from app.rag.rerank import score_pairs
from app.rag.store import get_vectorstore

q = "출장 보고서는 언제까지 내야 돼?"
docs = build_hybrid_retriever(get_vectorstore(), k=12).invoke(q)
for name in ["flashrank", "cross-encoder"]:
    scores = score_pairs(q, docs, name)
    print(name, [f"{d.metadata['article']}:{s:.4f}" for d, s in zip(docs, scores)])