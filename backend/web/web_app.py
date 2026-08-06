from fastapi import FastAPI, Request
from fastapi.concurrency import asynccontextmanager
from fastapi.responses import PlainTextResponse

from config import logger, config_manager, test_api_config
from utils import add_backend_path_to_sys_path
from script import import_movies, movie_to_chroma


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

def sysetem_exception_handler(request: Request, exc: Exception):
    return PlainTextResponse(
        content=str(exc), status_code=500
    )

app.add_exception_handler(Exception, sysetem_exception_handler)