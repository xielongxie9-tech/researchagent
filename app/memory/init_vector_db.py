from app.memory.embedding import EmbeddingModel
from app.rag.vectore_store import VectorStore

documents = [

    {
        "id":
            "langgraph_intro",

        "title":
            "LangGraph Introduction",

        "content":
            (
                "LangGraph is used to build "
                "stateful agent workflows. "
                "A graph can contain nodes "
                "and edges that control execution."
            ),

        "source":
            "local_knowledge",

        "url":
            "https://langchain-ai.github.io/langgraph/",
    },

    {
        "id":
            "langgraph_state",

        "title":
            "LangGraph State",

        "content":
            (
                "LangGraph applications can "
                "use shared state to pass data "
                "between different nodes."
            ),

        "source":
            "local_knowledge",

        "url":
            "https://langchain-ai.github.io/langgraph/",
    },

    {
        "id":
            "mcp_architecture",

        "title":
            "MCP Architecture",

        "content":
            (
                "MCP defines a client and server "
                "architecture in which a client "
                "can connect to a server and "
                "use tools exposed by the server."
            ),

        "source":
            "local_knowledge",

        "url":
            "https://modelcontextprotocol.io/",
    },

    {
        "id":
            "rag_intro",

        "title":
            "RAG Introduction",

        "content":
            (
                "Retrieval-Augmented Generation "
                "combines document retrieval "
                "with language model generation."
            ),

        "source":
            "local_knowledge",

        "url":
            "https://example.com/rag",
    },
]


def init_db():
    embedding_model = EmbeddingModel()
    store = VectorStore()
    for doc in documents:
        vector = embedding_model.encode(doc["content"])

        store.add(
            id=doc["id"],
            embedding=vector,
            document=doc["content"],
            metadata={
                "title": doc["title"],
                "source" : doc["source"],
                "url": doc["url"],
            }
        )


if __name__=="__main__":
    init_db()