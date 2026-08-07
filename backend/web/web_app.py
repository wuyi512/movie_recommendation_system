from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.concurrency import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from config import logger
from utils.project_root import get_project_root
from .routers import recommend_router, movie_router


async def startup():
    # add_backend_path_to_sys_path()
    # import_movies()
    # logger.info("电影数据导入完成")
    # movie_to_chroma()
    # logger.info("电影数据导入到 ChromaDB 完成")
    # config_manager.load_config()
    # test_api_config()
    pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    await startup()
    logger.info("应用启动完成")
    yield

app = FastAPI(
    title="Movie Recommendation",
    version="1.0",
    description="A movie recommendation system based on user preferences.",
)

# ---- CORS：允许前端 dev server 跨域 ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- 静态文件：海报图片 ----
# database/posters → /posters/xxxx.jpg
_posters_dir = get_project_root() / "database" / "posters"
if _posters_dir.exists():
    app.mount("/posters", StaticFiles(directory=str(_posters_dir)), name="posters")
    logger.info(f"海报静态目录已挂载: {_posters_dir}")
else:
    logger.warning(f"海报目录不存在: {_posters_dir}")

def sysetem_exception_handler(request: Request, exc: Exception):
    return PlainTextResponse(
        content=str(exc), status_code=500
    )

app.add_exception_handler(Exception, sysetem_exception_handler)
app.include_router(recommend_router)
app.include_router(movie_router)
