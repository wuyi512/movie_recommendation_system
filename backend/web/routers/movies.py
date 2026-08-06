from fastapi import APIRouter, Query

from service import get_movie_page, get_movie_by_id
from vo import Movies


movie_router = APIRouter(prefix="/api/movies", tags=["movies"])

@movie_router.get("/list")
async def get_movie_list(
    page: int = Query(1, description="页码", alias="page"),
    page_size: int = Query(10, description="每页数量", alias="page_size")
    ) -> list[Movies] | None:
    """
    获取电影列表分页
    
    Args:
        page: 页码，默认 1
        page_size: 每页数量，默认 10
        
    Returns:
        list[Movies]: 电影列表分页，每个元素为 Movies 对象
    """
    return await get_movie_page(page, page_size)

@movie_router.get("/{movie_id}")
async def get_movie_detail(
    movie_id: str | int,
    ) -> Movies | None:
    """
    根据电影 ID 获取电影详情（含标签）
    
    Args:
        movie_id: 电影 ID，字符串或整数
    
    Returns:
        Movies: 电影详情对象，包含标签信息
        如果电影不存在，返回 None
    """
    return await get_movie_by_id(movie_id)

