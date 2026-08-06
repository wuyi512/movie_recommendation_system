import uvicorn
import asyncio

from common import SERVER_HOST, SERVER_PORT
from config import config_manager, logger
from config.chat_model import test_api_config
from script import import_movies, movie_to_chroma
from utils import add_backend_path_to_sys_path
from web import app


async def main():
    await start_web()

async def start_web():
    """启动 FastAPI Web 服务"""
    # 获取配置中的 host 和 port
    host = config_manager.get(SERVER_HOST)
    port = config_manager.get(SERVER_PORT)

    # 创建 uvicorn 配置
    config = uvicorn.Config(
        app,            # FastAPI 应用
        host=host,      # 绑定主机 # type: ignore
        port=int(port),      # 绑定端口 # type: ignore
        log_level="info",  # 日志等级
        access_log=False,  # 关闭访问日志
    )

    server = uvicorn.Server(config)

    await server.serve()

if __name__ == "__main__":
    add_backend_path_to_sys_path()
    import_movies()
    logger.info("电影数据导入完成")
    movie_to_chroma()
    logger.info("电影数据导入到 ChromaDB 完成")
    config_manager.load_config()
    test_api_config()
    asyncio.run(main())