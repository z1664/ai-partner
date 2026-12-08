from io import BytesIO
import json
import os
from contextlib import asynccontextmanager

import zhipuai
from fastapi import FastAPI,File,Form,UploadFile
from fastapi.responses import StreamingResponse
from openai import APIConnectionError,APITimeoutError,APIError
from pydantic import BaseModel,Field
import uvicorn

from src.RAG import vector_store
from src.RAG.rag_chain import upload_and_index,DuplicateFileError,get_rag_context
from config import RAG_INDEX_DIR
from src.llm_client import chat_call,stream_chat
from src.logger import logger



UPLOADED_MD5:dict[str,str] = {} #上传文件去重表{MD5:文件名}
UPLOAD_MD5_PATH = os.path.join(RAG_INDEX_DIR,"uploaded_md5.json")
MAX_UPLOADED_BYTES = 20*1024*1024  #最大上传文件大小20MB


def load_uploaded_md5()->None:
    if not os.path.exists(UPLOAD_MD5_PATH):
        return
    try:
        with open(UPLOAD_MD5_PATH,"r",encoding="utf-8") as f:
            UPLOADED_MD5.update(json.load(f))
    except Exception as e:
        logger.error(f"文件去重表失败,按空表处理：:{e}")


def save_uploaded_md5()->None:
    os.makedirs(RAG_INDEX_DIR,exist_ok=True)
    with open(UPLOAD_MD5_PATH,"w",encoding="utf-8") as f:
        json.dump(UPLOADED_MD5,f,ensure_ascii=False)



class ChatMessage(BaseModel):
    role: str = Field(...,pattern="^(user|assistant)$")
    content: str 

class ChatRequest(BaseModel):
    user_query: str = Field(...,min_length=1,max_length=2000)
    messages: list[ChatMessage] = Field(default_factory=list)
    nick_name: str = "小可爱"
    nature: str = "活泼开朗"
    summary: str = ""
    top_k:int = Field(3,ge=1,le=10)


def sse(event:str,data:dict)->str:
    """构建SSE格式的消息"""
    return f"event: {event}\ndata: {json.dumps(data,ensure_ascii=False)}\n\n"


def error_payload(e:Exception)->tuple[int,str]:
    """根据异常类型翻译成前端能识别的错误码"""
    if isinstance(e,(zhipuai.APIConnectionError)):
        return 50301,"向量接口网络连接失败，知识库检索暂时不可用"
    if isinstance(e,(zhipuai.APITimeoutError)):
        return 50302,"向量接口请求超时"
    if isinstance(e,(zhipuai.APIStatusError)):
        return 50303,f"向量接口返回错误:{e}"
    if isinstance(e,APIConnectionError):
        return 50201,"大模型接口网络连接失败"
    if isinstance(e,APITimeoutError):
        return 50202,"大模型接口请求超时"
    if isinstance(e,APIError):
        return 50203,f"大模型接口返回错误:{e}"
    else:
        return 50000,f"未知异常:{e}"



@asynccontextmanager
async def lifespan(app: FastAPI):
    loaded = vector_store.load_index()
    load_uploaded_md5()
    if loaded == 0:
        UPLOADED_MD5.clear()
    logger.info(f"启动完成：知识库{loaded}块，去重记录{len(UPLOADED_MD5)}条")
    yield


app = FastAPI(
    title="AI Partner API",
    version="0.1.0",
    lifespan=lifespan,
)

    
#验证
@app.get("/health")
def health_check():
    return {
        "status":"ok",
        "vector_count":vector_store.index.ntotal,
        "chunk_count":len(vector_store.doc_chunks),
        }


@app.get("/kb/status")  # 获取知识库状态
def kb_status():
    sources = sorted({c["source"] for c in vector_store.doc_chunks})
    return {
        "code":0,
        "msg":"ok",
        "data":{
            "chunk_count":len(vector_store.doc_chunks),
            "vector_count":vector_store.index.ntotal,
            "documents":sources
        }
    }


@app.post("/kb/upload")  # 上传文件并入库
def kb_upload(
    file: UploadFile = File(...),
    chunk_size: int = Form(500,ge=200,le=1000),
    chunk_overlap: int = Form(100,ge=20,le=200),
):
    # 读取文件内容
    if file.size and file.size > MAX_UPLOADED_BYTES:
        return {"code":41301,"msg":"上传文件大小超过20MB","data":None}
    data=file.file.read()
    if not data:
        return {"code":40001,"msg":"上传文件内容为空","data":None}
    if len(data)>MAX_UPLOADED_BYTES:
        return {"code":41301,"msg":"上传文件大小超过20MB","data":None}
    
    #
    wrapped=BytesIO(data)
    wrapped.name=file.filename or "upload_txt"

    #
    try:
        chunk_cnt = upload_and_index(
            wrapped,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            uploaded_md5=UPLOADED_MD5,
        )
    except DuplicateFileError as e:
        return {"code":40901,"msg":str(e),"data":None}
    except Exception as e:
        logger.error(f"上传入库异常:{file.filename}-{e}")
        return {"code":50001,"msg":str(e),"data":None}

    save_uploaded_md5()
    logger.info(
        f"上传文件:{file.filename}入库完成，本次分块{chunk_cnt}个，"
        f"总分块{len(vector_store.doc_chunks)}"
    )
    return {
        "code":0,
        "msg":"ok",
        "data":{
            "file_name":file.filename,
            "chunk_count":chunk_cnt,
            "total_chunks":len(vector_store.doc_chunks),
        }
    }

@app.delete("/kb")
def kb_clear():
    """清空知识库"""
    vector_store.clear_index()
    UPLOADED_MD5.clear()
    save_uploaded_md5()
    logger.info("知识库,去重表已清空")
    return {
        "code":0,
        "msg":"ok",
        "data":{
            "chunk_count":len(vector_store.doc_chunks),
            "vector_count":vector_store.index.ntotal,
            "documents":[],
        }
    }


# 对话
@app.post("/chat")
def chat(req:ChatRequest):
    #1,检索：失败就降级为纯对话，不阻断回答
    rag_context = ""
    try:
        rag_context = get_rag_context(req.user_query,top_k=req.top_k)
    except Exception as e:
        _,msg = error_payload(e)
        logger.error(f"检索异常:{msg},降级为纯对话")

    #2，组装完整消息
    msgs = req.messages + [{"role":"user","content":req.user_query}]

    #3，调用大模型接口
    try:
        answer = chat_call(
            msgs,
            req.nick_name,
            req.nature,
            rag_context=rag_context,
            summary=req.summary,
        )
    except Exception as e:
        code,msg = error_payload(e)
        logger.error(f"生成失败：{msg}")
        return {"code":code,"msg":msg,"data":None}

    return {
        "code":0,
        "msg":"ok",
        "data":{
            "answer":answer,
            "used_rag":bool(rag_context),
        },
    }


@app.post("/chat/stream")
def chat_stream(req:ChatRequest):
    def gen():
        #1,检索：失败让前端提示用户
        rag_context = ""
        try:
            rag_context = get_rag_context(req.user_query,top_k=req.top_k)
        except Exception as e:
            code,msg = error_payload(e)
            logger.error(f"检索异常:{msg},降级为纯对话")
            yield sse("warning",{"code":code,"msg":msg+",已切换纯对话模式"})

        msgs = req.messages + [{"role":"user","content":req.user_query}]

        #2,流式
        try:
            for token in stream_chat(
                msgs,req.nick_name,req.nature,rag_context=rag_context,summary=req.summary,
            ):
                yield sse("token",{"text":token})
        except Exception as e:
            code,msg = error_payload(e)
            logger.error(f"流式生成失败：{msg}")
            yield sse("error",{"code":code,"msg":msg})
            return

        yield sse("done",{"used_rag":bool(rag_context)})

    return StreamingResponse(gen(),media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)