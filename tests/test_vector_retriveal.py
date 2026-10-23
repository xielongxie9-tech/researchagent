from app.tools.search_tool import search_candidates


def test_vector_retrieval():

    results = (
        search_candidates(
            "LangGraph StateGraph",
            top_k=3,
        )
    )

    assert isinstance(
        results,
        list,
    )

    assert len(
        results
    ) > 0

    for item in results:

        assert (
            "id"
            in item
        )

        assert (
            "content"
            in item
        )

        assert (
            "retrieval_score"
            in item
        )

        assert (
            item[
                "retrieval_source"
            ]
            == "vector"
        )