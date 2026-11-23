#文本递归切片，chunk/overlap
def split_text(
        text:str,  #待切分的文本
        chunk_size:int=500,  #切分后的文本块大小
        chunk_overlap: int = 100,  #相邻chunk的重叠长度
    )->list[str]:
    text = text.strip()
    if not text:
        return []
    chunks:list[str] = []  #最终切好的块列表
    start = 0  # 当前块的起始位置
    text_len = len(text)  
    while start <text_len:
        end = min(start+chunk_size, text_len)
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size-chunk_overlap  #500-100开始
    return chunks

def split_document(text:str, source_name:str,chunk_size:int=100,chunk_overlap:int=100)->list[dict]:
    """在纯文本块的基础上，给每个chunk打上信息，序号，源文件名。"""
    chunk_texts = split_text(text,chunk_size,chunk_overlap)

    chunk_list:list[dict] = []
    for idx, c in enumerate(chunk_texts):
        chunk_list.append({
            "idx":idx,  #块的序号
            "text":c,  #块的文本
            "source":source_name,  #块的源文件名
        })
    return chunk_list