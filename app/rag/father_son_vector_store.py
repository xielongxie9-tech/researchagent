import chromadb
from langchain_core.documents import Document

from memory.init_vector_db import documents

# 对于使用父子块检索的数据进行存储和查询的操作
class FatherSonVectorStore:
    def __init__(self):
        self.client = chromadb.HttpClient(host="localhost", port=8000)
        self.child_collection = self.client.get_or_create_collection("child_docs")
        self.parent_collection = self.client.get_or_create_collection("parent_docs")

    def add(self, parent_chunks:list[Document], child_chunks:list[Document]):
        parent_ids = [chunk.metadata["id"] for chunk in parent_chunks]
        child_ids = [chunk.metadata["id"] for chunk in child_chunks]
        self.parent_collection.add_documents(documents=parent_chunks, ids=parent_ids)
        self.child_collection.add_documents(documents=child_chunks, ids=child_ids)

    def search(self,
               embedding,
               top_k=3):
        count = self.child_collection.count()
        if count == 0:
            return {
                "ids" : [],
                "embeddings" : [],
                "documents" : [],
                "metadatas" : [],
            }
        actual_count = min(count, top_k)

        child_result = self.child_collection.query(
            query_embeddings=[embedding],
            n_results=actual_count,
            include=["documents", "metadatas", "distances"]
        )
        parent_ids = [metadata["parent_id"] for metadata in child_result["metadatas"][0]]
        result = self.parent_collection.get(
            ids=parent_ids,
            include=["embeddings","documents", "metadatas",]
        )
        for index in range(len(child_result["documents"][0])):
            child_result["documents"][0][index] = result["documents"][0][index]

        return child_result