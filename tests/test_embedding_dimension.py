from app.memory.embedding import EmbeddingModel


def test_embedding_dimension():
    model = EmbeddingModel()
    vector =model.encode("LangGraph 是什么？")

    assert isinstance(vector, dict)
    assert(len(vector) > 0)