from datetime import datetime
import uuid

from app.memory.embedding import EmbeddingModel
from app.rag.vectore_store import VectorStore

_embedding_model = None
_store = None


def _get_search_resources():
    """延迟加载本地模型和 Chroma 客户端，避免阻塞 API 模块导入。"""
    global _embedding_model, _store
    if _embedding_model is None:
        _embedding_model = EmbeddingModel()
    if _store is None:
        _store = VectorStore()
    return _embedding_model, _store

def search_candidates(query: str, top_k: int= 3):
    """
    负责本地VectorStore检索

    只负责Dense Retrieval
    不负责Tavily和最终的结果融合
    """
    embedding_model, store = _get_search_resources()
    query_vector = embedding_model.encode(query)
    result = store.search(query_vector, top_k=top_k)
    documents = result.get("documents")[0] if result.get("documents") else []
    metadatas = result.get("metadatas")[0] if result.get("metadatas") else []
    distances = result.get("distances")[0] if result.get("distances") else []
    ids = result.get("ids")[0] if result.get("ids") else []
    candidates = []
    for index in range(len(documents)):
        distance = float(distances[index])
        retrieval_score = 1.0/(1.0+distance)
        metadata = (metadatas[index] if index < len(metadatas) else {})
        documents_id = ids[index]
        title = metadata.get("title") or "Retrieval Evidence"
        source = metadata.get("source") or "vector store"
        url = metadata.get("url") or f"vector://local/{documents_id}"
        candidates.append({
            "id" : "ev_" + documents_id,
            "title" : title,
            "content" : documents[index],
            "source" : source,
            "url" : url,
            "created_at" : datetime.now(),
            "retrieval_score" : retrieval_score,
            "retrieval_source" : "vector"
        })

    return candidates

def search(query: str):
   candidates = search_candidates(query)
   if not candidates:
       return {
           "id" : "",
           "evidence" : "",
           "content" : "",
           "source" : "vector",
           "url" : "vector://empty",
           "created_at" : datetime.now(),
           "retrieval_score" : 0.0,
           "retrieval_source" : "vector"
       }
   return candidates
