#组装检索链路，防幻觉Prompt模板，对外统一入口
#import streamlit as st

from src.logger import logger

from .loader import loader_file
from .splitter import split_document
from .embedding import get_embedding_batch,get_embedding
from .vector_store import add_vectors,search_vector,clear_index
import hashlib



class DuplicateFileError(Exception):
    """自定义异常类，用于表示文件重复上传的错误"""
    pass

def get_file_md5(file_bytes:bytes)->str:
    # 计算文件md5指纹
    md5 = hashlib.md5()
    md5.update(file_bytes)
    return md5.hexdigest()

def upload_and_index(uploaded_file,chunk_size=500,chunk_overlap=100,uploaded_md5=None):
    """上传文件，分块，向量化，faiss入库
       uploaded_md5: 去重表{MD5:文件名}，用于防止重复上传
    """

    if uploaded_md5 is None:
        uploaded_md5 = {}

    #读取文件全部字节
    file_bytes = uploaded_file.read()
    #计算文件md5
    file_md5 = get_file_md5(file_bytes)
    file_name = uploaded_file.name
    #
    if file_md5 in uploaded_md5:
        existed_name = uploaded_md5[file_md5]
        raise DuplicateFileError(f"文件已上传过，请勿重复上传-{existed_name}")
    uploaded_file.seek(0)

    try:
        # 1. 加载文件内容
        text = loader_file(uploaded_file)
        if not text:
            raise Exception("上传文件内容为空,请检查文档")
        # 2. 分块
        chunk_dicts = split_document(text,source_name=uploaded_file.name,chunk_size=chunk_size,chunk_overlap=chunk_overlap)
        if len(chunk_dicts)==0:
            raise Exception("上传文件分块为空，请检查文档")
        # 取出纯文本，批量向量化
        chunk_texts = [item["text"] for item in chunk_dicts]
        # 3. 向量化
        vecs = get_embedding_batch(chunk_texts)
        # 4. 入库
        add_vectors(vecs,chunk_dicts)
        uploaded_md5[file_md5] = file_name
        logger.info(f"文件{file_name}md5={file_md5}已加入上传记录")
        return len(chunk_dicts)
    except Exception as e:
        raise Exception(f"上传入库异常-{str(e)}")


def get_rag_context(query:str,top_k=3)->str:
    """用户提问，检索，拼接成参考上下文字符串，空的时候返回空字符串"""
    query_vec = get_embedding(query)
    hit_chunks = search_vector(query_vec,top_k)
    if not hit_chunks:
        return ""
    context_lines = []
    for c in hit_chunks:
        line = f"【参考文档:{c['source']},块序号:{c['idx']}】\n{c['text']}"
        context_lines.append(line)
    # 拼接成参考资料文本
    context = "\n\n".join(context_lines)
    return context

