from app.rag.hybrid_retriever import HybridRetriever


def test_rrf_fusion():
    vector_candidates = [{
        "id" : "ev_local_a",
        "title" : "A",
        "content" : "content A",
        "source" : "local knowledge",
        "url" : "http://example.com",
        "retrieval_score" : 0.90,
        "retrieval_source" : "vector",
    },
        {
            "id":
                "ev_local_b",

            "title":
                "B",

            "content":
                "Content B",

            "source":
                "local_knowledge",

            "url":
                "https://example.com/b",

            "retrieval_score":
                0.80,

            "retrieval_source":
                "vector",
        },
    ]
    web_candidates = [
        {
            "id":
                "ev_web_b",

            "title":
                "B",

            "content":
                "Web Content B",

            "source":
                "tavily",

            "url":
                "https://example.com/b",

            "retrieval_score":
                0.88,

            "retrieval_source":
                "tavily",
        },

        {
            "id":
                "ev_web_c",

            "title":
                "C",

            "content":
                "Content C",

            "source":
                "tavily",

            "url":
                "https://example.com/c",

            "retrieval_score":
                0.82,

            "retrieval_source":
                "tavily",
        },
    ]
    results = HybridRetriever.fuse_candidates(vector_candidates, web_candidates, rrf_k=60, vector_weight=1.0, web_weight=1.0, final_top_k=3)
    assert len(results) == 3
    urls = [item["url"] for item in results]
    assert ("http://example.com/b") in urls
    megred_b = next(item for item in results if item["url"] == "http://example.com/b")
    