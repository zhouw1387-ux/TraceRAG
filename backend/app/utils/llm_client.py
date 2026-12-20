from langchain.chat_models import init_chat_model

from app.core.config import LLMConfig
from app.core.logger import logger

llm_client = None

def get_llm_client():
    global llm_client
    if llm_client is None:
        try:
            llm = init_chat_model(
                model=LLMConfig.vl_model,
                model_provider="openai",
                api_key=LLMConfig.openai_api_key,
                base_url=LLMConfig.openai_api_base,
                temperature=LLMConfig.llm_default_temperature
            )

        except Exception as e:
            logger.error("初始化大模型失败")
            raise e
    return llm


def get_llm_client_recognize():
    global llm_client
    if llm_client is None:
        try:
            llm = init_chat_model(
                model=LLMConfig.llm_default_model,
                model_provider="openai",
                api_key=LLMConfig.openai_api_key,
                base_url=LLMConfig.openai_api_base,
                temperature=LLMConfig.llm_default_temperature
            )

        except Exception as e:
            logger.error("初始化大模型失败")
            raise e
    return llm