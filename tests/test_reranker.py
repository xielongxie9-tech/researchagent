from app.rag.hybrid_retriever import HybridRetriever


def test_rrf_result_is_sorted():
    candidates = [{
        "id" : "a",
        "title" : "A",
        "content" : "A",
        "source" : "vector",
        "url" : "https://example.com/a",
        "retrieval_score" : 0.5,
        "retrieval_source" : "vector",
    },
        {
            "id": "b",
            "title": "B",
            "content": "B",
            "source": "tavily",
            "url": "https://example.com/b",
            "retrieval_score": 0.8,
            "retrieval_source": "tavily",
        },
    ]
    result = HybridRetriever.fuse_candidates(web_candidates=candidates,
                                             vector_candidates=[],
                                             rrf_k=60,
                                             web_weight=1.0,
                                             vector_weight=1.0,
                                             final_top_k=2,)
    assert(len(result) == 2)
    assert(result[0].get("retrieval_score") >= result[1].get("retrieval_score"))
