from fastapi import APIRouter

from service import get_recommendations, get_movie_by_ids
from vo import Movies


router = APIRouter(prefix="/api/recommend", tags=["recommend"])

@router.get("")
async def get_recommend_movies(
    query: str,
    n_results: int = 10,
    ) -> list[Movies] | None:
    """
    获取推荐电影列表
    """
    movies = await get_recommendations(query, n_results)
    if movies is None:
        return None
    movie_ids = [movie.id for movie in movies] # type: ignore
    return await get_movie_by_ids(movie_ids)

