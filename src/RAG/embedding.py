#调用Embeddiong接口向量化
from tenacity import before_log, retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import requests
import zhipuai
from zhipuai import ZhipuAI
from openai import APIConnectionError, APITimeoutError
import os
from dotenv import load_dotenv
from src.logger import logger
import logging

load_dotenv()  # 加载.env文件中的环境变量
client = ZhipuAI(api_key=os.getenv("ZHIPU_API_KEY"))

emb_retry = retry(
     stop=stop_after_attempt(2),
     wait=wait_exponential(min=1, max=2),
     retry=retry_if_exception_type((
          zhipuai.APIConnectionError, 
          zhipuai.APITimeoutError, 
          APIConnectionError, 
          APITimeoutError
        )),
        before=before_log(logger, logging.WARNING)
)
@emb_retry
def get_embedding(text:str):
    #单条文本向量化
    try:
        reponse = client.embeddings.create(
            model = "embedding-3",
            input = text,
            dimensions = 1024
        )
        logger.info("单条向量化调用成功")
        return reponse.data[0].embedding
    except zhipuai.APIStatusError as e:
        logger.error("向量接口业务错误：{str(e)}")
        raise e
    except zhipuai.APIConnectionError as e:
        logger.error("向量化网络接口错误：{str(e)}")
        raise e
    except zhipuai.APITimeoutError as e:
        logger.error("向量接口网络超时：{str(e)}")
        raise e
    except Exception as e:
        logger.error("未知异常：{str(e)}")
        raise e

@emb_retry
def get_embedding_batch(text_list:list[str]):
    """多条文本批量向量化,上传文档切片时用，减少请求次数  """
    try:
        reponse = client.embeddings.create(
            model = "embedding-3",
            input = text_list,
            dimensions = 1024
        )
        logger.info("批量向量化调用成功")
        emb_list = [item.embedding for item in reponse.data]
        return emb_list
    except zhipuai.APIStatusError as e:
        logger.error("向量接口业务错误：{str(e)}")
        raise e
    except zhipuai.APIConnectionError as e:
        logger.error("向量化网络接口错误：{str(e)}")
        raise e
    except zhipuai.APITimeoutError as e:
        logger.error("向量接口网络超时：{str(e)}")
        raise e
    except Exception as e:
        logger.error("未知异常：{str(e)}")
        raise e