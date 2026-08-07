# =============================================================================
# 电影查询服务
# 提供电影详情查询、批量查询和分页查询功能
# =============================================================================

import re

from sqlalchemy import select

from common import *
from config import SessionLocal, logger
from schemas import MovieTag, Movie, Tag
from vo import Movies, Tags


def _strip_csv_quotes(s: str | None) -> str | None:
    """去掉 CSV 导入时被套在字段外层的整串双引号"""
    if not s:
        return None
    s2 = s.strip()
    if len(s2) >= 2 and s2[0] == '"' and s2[-1] == '"':
        s2 = s2[1:-1]
    # 去掉收尾转义双引号残留
    return s2.strip()


def _clean_summary(summary: str | None) -> str | None:
    """清洗 summary 字段：剥掉 Reviewers say '片名' is ... 这类固定开头套话"""
    s = _strip_csv_quotes(summary)
    if not s:
        return None
    # Reviewers say 'Titanic' is / Reviewers say "Titanic" is
    pattern = r"^\s*Reviewers\s+say\s+['\"](.*?)['\"]\s+is\s+"
    s2, n = re.subn(pattern, "", s, count=1, flags=re.IGNORECASE)
    if n > 0:
        # 首字母小写 → 大写，保持一句话的首字母大写（只有非空才改）
        if s2 and s2[0].islower():
            s2 = s2[0].upper() + s2[1:]
    return s2.strip()


def movie_to_movies(movie: Movie, tags: list[Tag] | None) -> Movies:
    """将 ORM 模型 Movie 转换为 VO 对象 Movies

    将数据库查询到的 Movie 实体和关联的 Tag 列表，
    统一转换为前端使用的 Movies 视图对象。
    """
    return Movies(
        id=movie.id,
        title=movie.title,
        director=movie.director,
        actor=movie.stars,              # stars 字段映射为 actor（主演）
        img_path=movie.poster_local_path,  # 海报本地路径映射为 img_path
        tags=tag_to_tags(tags),
        description=_strip_csv_quotes(movie.description),
        summary=_clean_summary(movie.summary),
        )

def tag_to_tags(tag: list[Tag] | None) -> list[Tags] | None:
    """将 ORM 模型 Tag 列表转换为 VO 对象 Tags 列表

    空列表或 None 直接返回 None（前端区分"无标签"与"空列表"）。
    """
    if tag is None:
        return None
    return [Tags(
        id=t.id,
        name=t.name,
        ) for t in tag]


async def get_movie_by_id(movie_id: str | int) -> Movies | None:
    """
    根据电影 ID 获取电影详情（含标签）

    流程：
    1. 查询 Movie 表获取电影基本信息
    2. 查询 MovieTag 关联表获取该电影的所有标签 ID
    3. 查询 Tag 表获取标签名称
    4. 组装为 Movies VO 对象返回
    """
    session = SessionLocal()

    # 查询电影基本信息
    logger.debug(f"查询电影 ID: {movie_id}")
    movie_select = select(Movie).where(Movie.id == movie_id)
    movie_res = session.execute(movie_select).scalar_one_or_none()
    logger.debug(f"查询电影 ID: {movie_id} 结果: {movie_res}")
    if movie_res is None:
        logger.error(f"电影 ID: {movie_id} 不存在")
        return None

    # 查询该电影的所有标签关联
    movie_tags_select = select(MovieTag).where(MovieTag.movie_id == movie_id)
    movie_tags_res = session.execute(movie_tags_select).scalars().all()

    if not movie_tags_res:
        logger.error(f"电影 ID: {movie_id} 无标签关联")
        return movie_to_movies(movie_res, None)

    # 根据标签 ID 批量查询标签名称
    tag_select = select(Tag).where(Tag.id.in_([mt.tag_id for mt in movie_tags_res]))
    tag_res = session.execute(tag_select).scalars().all()
    if not tag_res:
        logger.error(f"电影 ID: {movie_id} 标签关联为空")
        return movie_to_movies(movie_res, None)
    logger.debug(f"查询电影 ID: {movie_id} 标签关联: {tag_res}")
    return movie_to_movies(movie_res, list(tag_res))

async def get_movie_by_ids(movie_ids: list[int] | list[str] | None) -> list[Movies] | None:
    """
    根据电影 ID 列表批量获取电影详情

    逐个调用 get_movie_by_id 查询每部电影，
    返回 Movies 列表。空列表返回 None。
    """
    if movie_ids is None:
        logger.error("电影 ID 列表为空")
        return None
    movie_list = []
    logger.debug(f"查询电影 ID 列表: {movie_ids}")
    for movie_id in movie_ids:
        movie = await get_movie_by_id(movie_id)
        if movie is not None:
            movie_list.append(movie)
    logger.debug(f"查询电影 ID 列表: {movie_ids} 结果: {movie_list}")
    return movie_list if len(movie_list) > 0 else None

async def get_movie_page(page: int = 1, page_size: int = 10) -> list[Movies] | None:
    """
    分页获取电影列表

    根据页码和每页大小计算 ID 范围，按 ID 升序分页。

    Args:
        page:      页码，从 1 开始
        page_size: 每页数量，默认 10

    Example:
        page=1, page_size=10 → ids = [0, 1, 2, ..., 9]
        page=2, page_size=10 → ids = [10, 11, ..., 19]
    """
    # 计算当前页的 ID 范围：page=1 时取 0~9，page=2 时取 10~19
    logger.debug(f"查询页码: {page}, 每页数量: {page_size}")
    ids = [i for i in range(page * page_size - page_size + 1, page * page_size + 1)]
    logger.debug(f"查询页码: {page}, 每页数量: {page_size} 结果: {ids}")
    return await get_movie_by_ids(ids)