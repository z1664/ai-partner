#LLM SDK封装、重试、异常、超时
import logging
import os 
from openai import OpenAI
from openai import APIConnectionError, APITimeoutError
from tenacity import before_log, retry, stop_after_attempt, wait_random_exponential,retry_if_exception_type
import zhipuai
from src.logger import logger

#公共重试装饰器
retry_decorator = retry(
     stop=stop_after_attempt(2),
     wait=wait_random_exponential(min=1, max=2),
     retry=retry_if_exception_type((
          zhipuai.APIConnectionError, 
          zhipuai.APITimeoutError, 
          APIConnectionError, 
          APITimeoutError
        )),
        before=before_log(logger, logging.WARNING)
)

#延迟初始化
_CLIENT = None
def get_llm_client():#按需创建客户端
    global _CLIENT
    if _CLIENT is None:
        key = os.environ.get("DEEPSEEK_API_KEY")
        _CLIENT = OpenAI(api_key=key,base_url = "https://api.deepseek.com")
    return _CLIENT

def build_prompt_messages(messages,nick,nature,rag_context="",summary=""):
    system_prompt = "你是一个%s的助手，你的名字是%s"%(nature,nick)

    if summary.strip()!="":
        system_prompt+=f"""

        历史摘要：
        {summary}
        (这是你已经知道的信息，不要重新询问用户)"""


    if rag_context.strip()!="":
         system_prompt+=f"""
         [参考资料]{rag_context}要求：回答用户问题优先参考上面的资料内容，不
         要编造资料以外的东西，不知道就回答不知道"""
    return [{"role": "system", "content": system_prompt}]+messages

def chat_call(messages,nick,nature,rag_context="",summary=""):
           #同步
           req_messages = build_prompt_messages(messages,nick,nature,rag_context,summary)
           client = get_llm_client()
           resp = client.chat.completions.create(
            model="deepseek-flash",
            messages=req_messages,
            temperature=0.2,
           )
           if resp.choices:
               return resp.choices[0].message.content
           else:
               return "模型返回异常"
@retry_decorator
def stream_chat(messages,nick,nature,rag_context="",summary=""):
    """流式输出"""
    req_messages = build_prompt_messages(messages,nick,nature,rag_context,summary)
    client = get_llm_client()
    stream_resp =client.chat.completions.create(
        model="deepseek-flash",
        messages=req_messages,
        temperature=0.2,
        stream=True,
    )
    logger.info("LLM流式请求成功建立")
    for chunk in stream_resp:
        if chunk.choices and chunk.choices[0].delta:
            content = chunk.choices[0].delta.content
            if content:
                yield content