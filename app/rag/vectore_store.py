import chromadb


class VectorStore:
    def __init__(self):
        self.client = chromadb.HttpClient(host="localhost", port=8000)
        self.collection = self.client.get_or_create_collection("research_docs")

    def add(self,
            doc_id,
            embedding,
            document,
            metadata,):
        self.collection.upsert(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[document],
            metadatas=[metadata],
        )

    def search(self,
               embedding,
               top_k=3):
        count = self.collection.count()
        if count == 0:
            return {
                "ids" : [],
                "embeddings" : [],
                "documents" : [],
                "metadatas" : [],
            }
        actual_count = min(count, top_k)

        return self.collection.query(
            query_embeddings=[embedding],
            n_results=actual_count,
            include=["documents", "metadatas", "distances"]
        )