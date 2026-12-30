import os
from dotenv import load_dotenv
# 导入正确的 Embedding 模型类
from langchain_community.embeddings import DashScopeEmbeddings
from sentence_transformers import SentenceTransformer

from app.config.setting import get_settings

load_dotenv(override=True)
settings = get_settings()

# 使用 DashScopeEmbeddings 初始化向量模型
embedding_model = DashScopeEmbeddings(
    model=settings.EMBEDDING_MODEL_NAME,
    dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")
)

class ResearchEmbedding:
    def __init__(self):
        self.embedding_model = embedding_model
    #     向量化字符串
    def embedding_text(self, text: str):
        return self.embedding_model.embed_query(text)

    # 向量化字符列表
    def embedding_documents(self, documents: list[str]):
        return self.embedding_model.embed_documents(documents)

class EmbeddingModel:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def encode(self, text: str):
        return self.model.encode(text, normalize_embeddings=True, show_progress_bar=False).tolist()



def evidence_embedding(evidence):
    return f"""
    Topic : {getattr(evidence, "topic", evidence.claim)},
    Claim : {evidence.claim},
    Evidence : {getattr(evidence, "support_evidence", getattr(evidence, "evidence", ""))},
    Source : {evidence.source_title},
    """

class Embedding:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def encode(self, text: str):
        return self.model.encode(text).tolist()
