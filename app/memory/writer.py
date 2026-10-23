from app.memory.embedding import ResearchEmbedding, evidence_embedding
from  app.memory.milvus_store import MilvusResearchMemory


class ResearchMemoryWriter:
    def __init__(self):
        self.embedding = ResearchEmbedding()
        self.store = MilvusResearchMemory()
    def save(self, evidences: list):
        if not evidences:
            return

        evidences_texts = [
            evidence_embedding(evidence)
            for evidence in evidences
        ]
        vectors = self.embedding.embedding_documents(evidences_texts)

        self.store.insert_evidences(vectors, evidences)