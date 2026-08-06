from config import (
    embedding_model,          # 文本嵌入模型（单例），将查询文本转为向量
    get_movie_collection,     # 获取 ChromaDB 电影集合，用于向量检索
    config_manager,           # 配置管理器（单例），读取 YAML 配置
    reranker_model            # 重排序模型（单例），对召回结果重新打分
)


async def get_recommendations(
        query: str, n_results: int = 10, 
        ) -> list[dict] | None:
    """
    根据查询文本推荐电影

    流程：
    1. 用 embedding_model 将查询文本向量化
    2. 在 ChromaDB 中用余弦相似度召回 top-N 候选文档
    3. 用 reranker 对召回结果按相关性重新打分排序
    4. 返回排序后的电影列表

    Args:
        query:     用户输入的查询文本（自然语言描述）
        n_results: 召回候选数量，默认 10。该值越大召回越全，但 reranker 计算量也越大

    Returns:
        list[dict]: 按 reranker 分数降序排列的电影列表，每个元素为 {"id": 电影ID, "score": 相关性分数}
                    如果 ChromaDB 集合为空或查询失败，返回空列表 []
    """
    # 1. 查询文本 → 向量
    query_embedding = embedding_model.encode(query)

    # 2. ChromaDB 向量检索（余弦相似度）
    collection = get_movie_collection()
    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=n_results,
    )

    if results is None:
        return None

    # results 是 dict，结构为：
    #   "ids":        [["id1", "id2", ...]]
    #   "documents":  [["文本1", "文本2", ...]]
    #   "metadatas":  [[{"id": 1, ...}, {"id": 2, ...}, ...]]
    #   "distances":  [[0.1, 0.2, ...]]
    # 取索引 [0] 是因为只有一个查询，所以取第一个（也是唯一一个）查询的结果列表
    retrieved_docs = results["documents"][0]      # type: ignore # 召回的文本内容
    retrieved_metas = results["metadatas"][0]     # type: ignore # 召回的元数据（含 movie_id）

    # 3. Reranker 重排序：用交叉编码器对 query 和每个文档文本重新打分
    scores = reranker_model.rerank(
        query=query,
        documents=retrieved_docs,  # 传入文档文本，reranker 会逐对计算相关性分数
    )

    # 4. 按 reranker 分数降序排列，构建最终推荐列表
    ranked = sorted(
        zip(retrieved_metas, scores),
        key=lambda x: x[1],
        reverse=True,
    )
    return [
        {"id": meta["id"], "score": score}
        for meta, score in ranked
    ]