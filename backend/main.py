import uvicorn
from pathlib import Path

from common import SERVER_HOST, SERVER_PORT
from config import config_manager, logger
from config.chat_model import test_api_config
from script import import_movies, movie_to_chroma
from utils import add_backend_path_to_sys_path


def main():
    """启动 FastAPI Web 服务（含热重启）"""
    host = config_manager.get(SERVER_HOST)
    port = config_manager.get(SERVER_PORT)

    uvicorn.run(
        "web:app",
        host=host,  # type: ignore
        port=int(port),  # type: ignore
        reload=True,
        reload_dirs=[str(Path(__file__).parent)],
        log_level="info",
        access_log=False,
    )

if __name__ == "__main__":
    add_backend_path_to_sys_path()
    import_movies()
    logger.info("电影数据导入完成")
    movie_to_chroma()
    logger.info("电影数据导入到 ChromaDB 完成")
    config_manager.load_config()
    test_api_config()
    main()