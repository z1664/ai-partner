#前端访问后端入口
import json
import os

import requests

BASE_URL = os.getenv("API_BASE_URL","http://127.0.0.1:8000")

#超时
TIMEOUT = (5,120)


def rag_status()->dict:
    try:
        resp = requests.get(f"{BASE_URL}/kb/status",timeout=TIMEOUT)
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"code":5000,"msg":"无法连接后端服务，请确认uvicorn已启动","data":None}


def upload_file(file_name:str,file_bytes:bytes,chunk_size:int,chunk_overlap:int)->dict:
    try:
        resp = requests.post(
            f"{BASE_URL}/kb/upload",
            files={"file":(file_name,file_bytes)},
            data={"chunk_size":chunk_size,"chunk_overlap":chunk_overlap},
            timeout=TIMEOUT,
        )
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"code":5000,"msg":"无法连接后端服务，请确认uvicorn已启动","data":None}
    except requests.exceptions.Timeout:
        return {"code":5001,"msg":"请求超时","data":None}

def clear_kb()->dict:
    try:
        resp = requests.delete(f"{BASE_URL}/kb",timeout=TIMEOUT)
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"code":5000,"msg":"无法连接后端服务，请确认uvicorn已启动","data":None}

def chat_stream(user_query:str,messages:list,nick_name:str,nature:str,summary:str="",top_k:int=3):
    """逐条产出 (event, data)，event 为 token / warning / error / done"""
    payload = {
        "user_query":user_query,
        "messages":messages,
        "nick_name":nick_name,
        "nature":nature,
        "summary":summary,
        "top_k":top_k,
    }

    try:
        resp = requests.post(
            f"{BASE_URL}/chat/stream",
            json=payload,
            stream=True,
            timeout=TIMEOUT,
        )
    except requests.exceptions.ConnectionError:
        yield "error",{"code":5000,"msg":"无法连接后端服务，请确认uvicorn已启动","data":None}
        return
    except requests.exceptions.Timeout:
        yield "error",{"code":5001,"msg":"请求超时","data":None}
        return 

    if resp.status_code != 200:
        try:
            detail = resp.json()
        except Exception:
            detail = resp.text
        yield "error",{"code":resp.status_code,"msg":f"请求失败，错误信息：{detail}"}
        return
    resp.encoding = "utf-8"
    event = None
    for line in resp.iter_lines(decode_unicode=True):
        if not line:
            continue
        if line.startswith("event:"):
            event = line[7:]
        elif line.startswith("data:"):
            yield event,json.loads(line[5:])
