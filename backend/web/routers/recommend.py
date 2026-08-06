from fastapi import APIRouter, Query

from service import get_recommendations, get_movie_by_ids
from vo import Movies


recommend_router = APIRouter(prefix="/api/recommend", tags=["recommend"])

@recommend_router.get("/keywords")
async def get_recommend_movies(
    query: str = Query(description="用户查询的电影的关键词", alias="query"),
    n_results: int = Query(default=10, description="返回的推荐电影数量", alias="n_results"),
    ) -> list[Movies] | None:
    """
    获取推荐电影列表
    """
    movies = await get_recommendations(query, n_results)
    if movies is None:
        return None
    movie_ids = [movie["id"] for movie in movies]
    return await get_movie_by_ids(movie_ids)