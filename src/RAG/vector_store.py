#FASS增删查，本地持久化，检索
import faiss
import numpy as np

index = faiss.IndexFlatL2(1024)  # 使用FlatL2索引，1024维向量
doc_chunks=[]  # 存储文档块的原文


def add_vectors(embedding_list,chunk_list):
    """向量入库以及chunk原文到meta，meta必须和向量顺序对应"""
    global index, doc_chunks
    arr = np.array(embedding_list,dtype=np.float32)
    index.add(arr)  # 将向量添加到索引中
    doc_chunks.extend(chunk_list)  # 将文档块添加到meta中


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