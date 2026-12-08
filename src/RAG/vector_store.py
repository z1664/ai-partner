#FASS增删查，本地持久化，检索
import json
import os

import faiss
import numpy as np

from config import RAG_INDEX_DIR


_INDEX_PATH = os.path.join(RAG_INDEX_DIR,"index.faiss")
_CHUNKS_PATH = os.path.join(RAG_INDEX_DIR,"chunks.json")

index = faiss.IndexFlatL2(1024)  # 使用FlatL2索引，1024维向量
doc_chunks=[]  # 存储文档块的原文


def save_index():
    os.makedirs(RAG_INDEX_DIR,exist_ok=True)
    tmp_index = _INDEX_PATH + ".tmp"
    tmp_chunks = _CHUNKS_PATH + ".tmp"

    faiss.write_index(index,tmp_index)
    with open(tmp_chunks,"w",encoding="utf-8") as f:
        json.dump(doc_chunks,f,ensure_ascii=False)

    #两份写完后才替换正式文件
    os.replace(tmp_index,_INDEX_PATH)
    os.replace(tmp_chunks,_CHUNKS_PATH)


def load_index()->int:
    """启动时把上次的索引读回来；文件不在或损坏就当空库"""
    global index,doc_chunks

    if not (os.path.exists(_INDEX_PATH) and os.path.exists(_CHUNKS_PATH)):
        return 0

    try:
        loaded_index = faiss.read_index(_INDEX_PATH)
        with open(_CHUNKS_PATH,"r",encoding="utf-8") as f:
            loaded_chunks = json.load(f)
    except Exception:
        return 0

    if loaded_index.ntotal != len(loaded_chunks):
        return 0
    
    index = loaded_index
    doc_chunks = loaded_chunks
    return len(doc_chunks)


def add_vectors(embedding_list,chunk_list):
    """向量入库以及chunk原文到meta，meta必须和向量顺序对应"""
    global index, doc_chunks
    arr = np.array(embedding_list,dtype=np.float32)
    index.add(arr)  # 将向量添加到索引中
    doc_chunks.extend(chunk_list)  # 将文档块添加到meta中
    save_index()


def search_vector(query_embedding, top_k=3):
    """检索向量，返回对应的meta"""
    global index, doc_chunks
    if index.ntotal == 0:
        return []  # 如果索引为空，直接返回空列表
    q_arr = np.array([query_embedding],dtype=np.float32)
    _, idx = index.search(q_arr, top_k)  # 获取最近邻的索引
    res = [doc_chunks[i] for i in idx[0]]
    return res

def clear_index():
    """清空向量库重建索引"""
    global index, doc_chunks
    index = faiss.IndexFlatL2(1024)
    doc_chunks = []
    save_index()