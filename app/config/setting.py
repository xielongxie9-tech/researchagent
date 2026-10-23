from functools import lru_cache

from dotenv import load_dotenv
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

load_dotenv()

class Settings(BaseSettings):
    # application
    app_name : str = "Research Agent"
    app_version : str = "1.0.0"
    debug : bool = True
    # PostgreSql
    database_url : str
    checkpoint_db_url : str | None = None
    # Redis
    redis_url : str = "redis://localhost:6379/0"
    # Milvus
    milvus_host : str = "localhost"
    milvus_port : int = 19530
    MILVUS_LITE_PATH : str = "data/milvus_research_memory.db"

    # chromadb
    VECTOR_DB_PATH : str = os.getenv("VECTOR_DB_PATH", "http://localhost:8000")
    # llm)
    deepseek_api_key : str | None = None
    deepseek_base_url : str | None = None
    # tavily
    tavily_api_key : str | None = None
    # langsmith
    langsmith_api_key : str | None = None
    langsmith_tracing : bool = True
    langsmith_project : str = "research-agent"
    # agent
    max_iterations : int = 3
    max_tool_calls : int = 5
    # tool executor
    tool_max_retries: int = 3
    tool_timeout: float = 10.0
    # llm_retries
    llm_max_retries: int = 3

    dashscope_api_key : str | None = None

    max_research_rounds : int = Field(
        default=4,
        validation_alias=AliasChoices(
            "MAX_RESEARCH_ROUNDS",
            "RESEARCHER_MAX_ROUNDS",
        ),
    )

    max_tool_output_chars : int = 4000

    writer_context_max_chars : int = Field(
        default=16000,
        validation_alias=AliasChoices(
            "WRITER_CONTEXT_MAX_CHARS",
            "WRITE_CONTEXT_MAX_CHARS",
        ),
    )

    EVALUATION_API_BASE_URL : str = "http://127.0.0.1:8000"

    EVALUATION_POLL_INTERVAL : int = 2

    EVALUATION_TIMEOUT : int = 300

    JUDGE_PASSED_SCORE: float = 7.0

    RETRIEVAL_TOP_K : int = 3

    RETRIEVAL_MAX_ROUNDS : int = 3

    RETRIEVAL_MIN_SCORE : float = 0.75

    TAVILY_MAX_RESULTS : int = 5

    model_config = SettingsConfigDict(
        env_file=".env", #从根目录的.env文件读取
        env_file_encoding="utf-8",
        extra = "ignore", #碰到.env中未定义的字段时直接忽略不报错
    )
    # 设置research的最大的token消耗数
    research_max_token : int = Field(
        default=12000,
        validation_alias=AliasChoices(
            "RESEARCH_MAX_TOKEN",
            "RESEARCHER_MAX_TOKENS",
        ),
    )

    HYBRID_VECTOR_TOP_K : int = int(os.getenv("HYBIRD_TOP_K", "5"))
    HYBRID_WEB_TOP_K : int = int(os.getenv("HYBIRD_WEB_TOP_K", "5"))
    HYBRID_FINAL_TOP_K : int = int(os.getenv("HYBIRD_FINAL_TOP_K", "5"))
    HYBRID_RRF_K : int = int(os.getenv("HYBIRD_RRF_K", "60"))
    HYBRID_VECTOR_WEIGHT : float = float(os.getenv("HYBIRD_VECTOR_WEIGHT", "1.0"))
    HYBRID_WEB_WEIGHT : float = float(os.getenv("HYBIRD_WEB_WEIGHT", "1.0"))
    # EMBEDDING
    EMBEDDING_MODEL_NAME : str = Field(
        default="qwen3.7-text-embedding-flash",
        validation_alias=AliasChoices(
            "EMBEDDING_MODEL_NAME",
            "EMBEDDIBG_MODEL_NAME",
        ),
    )
    BATCH_EMBEDDING_SIZE : int = int(os.getenv("BATCH_EMBEDDING_SIZE", "16"))

    # ==========================
    # Reranker
    # ==========================
    RERANK_ENABLE : bool = Field(
        default=True,
        validation_alias=AliasChoices(
            "RERANK_ENABLE",
            "RERANKER_ENABLED",
        ),
    )
    RERANK_MODEL_NAME : str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "RERANK_MODEL_NAME",
            "RERANKER_MODEL_NAME",
        ),
    )
    HYBRID_RERANK_CANDIDATES : int = int(os.getenv("HYBRID_RERANK_CANDIDATES", "10"))
    RERANK_FINAL_TOP_K : int = Field(
        default=5,
        validation_alias=AliasChoices(
            "RERANK_FINAL_TOP_K",
            "RERANKER_FINAL_TOP_K",
        ),
    )
    RERANK_MAX_LENGTH : int = Field(
        default=512,
        validation_alias=AliasChoices(
            "RERANK_MAX_LENGTH",
            "RERANKER_MAX_LENGTH",
        ),
    )
    # set retrieval mode : vector web hybrid_rrf hybrid_rerank
    RETRIEVAL_MODE : str = os.getenv("RETRIEVAL_MODE", "hybrid_rerank")


# 使用@lru_cache装饰器表示单例模式当前的settings对象只被实例化一次，当再次加载时会自动从缓存中取出
@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
