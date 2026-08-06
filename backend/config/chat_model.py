from openai import OpenAI, APIConnectionError
from langchain_openai import ChatOpenAI

from common import *
from config import config_manager
from .logger import logger

API_KEY = config_manager.get(AI_OPENAI_API_KEY) # type: ignore
API_URL = config_manager.get(AI_OPENAI_BASE_URL) # type: ignore
CHAT_MODEL = config_manager.get(AI_OPENAI_MODEL) # type: ignore

def test_api_config():
    """
        检查 API-Key 和 API-URL 配置是否正确
    """
    try:
        client = OpenAI(api_key=API_KEY, base_url=API_URL, timeout=10) # type: ignore
        client.models.list()
        logger.info("校验成功")
    except APIConnectionError:
        logger.error("API-KEY 和 API-URL 配置错误")
    except Exception as e:
        logger.error(f"其他异常: {str(e)}")


chat_model = ChatOpenAI(
    api_key=API_KEY, # type: ignore
    base_url=API_URL, # type: ignore
    name=CHAT_MODEL, # type: ignore
)
