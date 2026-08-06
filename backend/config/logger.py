import logging
import os

from config import config_manager
from utils import get_backend_path
from common import *

# 日志文件路径：backend/logs/server.log
log_path = get_backend_path() / config_manager.get(SERVER_LOGGER_FILE) # type: ignore

# 日志级别映射：字符串 → logging 内置级别常量
logging_level = {
    "CRITICAL": 50,
    "FATAL": 50,
    "ERROR": 40,
    "WARN": 30,
    "INFO": 20,
    "DEBUG": 10,
    "NOTSET": 0,
}


def setup_logger(log_file: str = str(log_path)):
    """
    配置日志记录器，同时输出到文件和控制台。

    Args:
        log_file: 日志文件路径，默认从 application.yml 读取

    Returns:
        logging.Logger: 配置完成的日志记录器实例
    """
    # 创建名为 "backend" 的日志记录器
    logger = logging.getLogger("backend")

    # 从配置读取日志级别，默认 DEBUG
    level = logging_level.get(config_manager.get(SERVER_LOGGER_LEVEL), logging.DEBUG) # type: ignore
    logger.setLevel(level)

    # 避免重复添加 handler（多次调用 setup_logger 时）
    if not logger.handlers:
        # 日志格式：时间 - 模块名 - 级别 - 消息
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        # 文件处理器：写入本地日志文件，UTF-8 编码
        if log_file:
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        # 控制台处理器：同步输出到终端，方便开发调试
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger


# 模块级单例：全局统一入口，import 即可用
logger = setup_logger()