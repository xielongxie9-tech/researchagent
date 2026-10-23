from app.rag.hybrid_retriever import HybridRetriever


def test_hybrid_retrieval():

    retriever = (
        HybridRetriever()
    )

    results = (
        retriever.retrieve(
            "LangGraph StateGraph"
        )
    )

    assert isinstance(
        results,
        list,
    )

    for item in results:

        assert (
            "id"
            in item
        )

        assert (
            "title"
            in item
        )

        assert (
            "content"
            in item
        )

        assert (
            "url"
            in item
        )

        assert (
            "retrieval_score"
            in item
        )