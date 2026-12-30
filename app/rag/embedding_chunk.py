from memory.embedding import ResearchEmbedding

# 将所有的str类型的数据进行向量化
def embedding_chunks_to_vectors(chunks):
    research_embedding = ResearchEmbedding()
    return research_embedding.embedding_documents(chunks)