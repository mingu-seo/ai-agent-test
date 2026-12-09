# step04/ensemble_check.py — (선택) LangChain의 BM25Retriever + EnsembleRetriever
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever

from app.rag.hybrid import get_keyword_search
from app.rag.store import get_vectorstore

keyword = get_keyword_search()
bm25 = BM25Retriever.from_documents(keyword.chunks, k=10, preprocess_func=keyword.tokenize)  # 같은 Kiwi 자르기
vector = get_vectorstore().as_retriever(search_kwargs={"k": 10})
ensemble = EnsembleRetriever(retrievers=[vector, bm25], weights=[0.5, 0.5])

for q in ["제53조가 무슨 내용이야?", "야근한 시간만큼 휴가로 받을 수 있어?"]:
    print(q, [d.metadata["article"] for d in ensemble.invoke(q)][:4])