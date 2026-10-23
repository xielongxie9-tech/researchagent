from app.memory.embedding import ResearchEmbedding
from app.memory.milvus_store import MilvusResearchMemory

THRESHOLD = 0.64
class ResearchMemoryRetriever:
    def __init__(self):
        self.embedding = ResearchEmbedding()
        self.store = MilvusResearchMemory()

    def retrieve(self, query: str, top_n: int = 5):
        vector = [self.embedding.embedding_text(query)]
        results = self.store.search(vector[0], top_n=top_n)
        memories = []

        for hit in results:
            similarity = hit["similarity"]
            if similarity > THRESHOLD:
                memories.append({
                    **hit,
                    "score": hit.get("confidence", 0.0) * similarity,
                })
        return memories

