from app.config.setting import get_settings

settings = get_settings()
def test_reranker_candidate_size():
    assert (settings.HYBRID_RERANK_CANDIDATES == settings.RERANK_FINAL_TOP_K)
