#txt,pdf文档加载，编码兼容处理
#pypdf 是读取 PDF的第三方库

from pypdf import PdfReader  #自动解析pdf

def loader_txt(file)->str:
    """
    读取txt文件
    ：param file： streamlit 上传得到的文件对象
    ：return：解码后的纯文本字符串
    """
    raw_bytes = file.read()  # 读取文件拿到二进制字节流  ，需要decode成字符串
    text = raw_bytes.decode("utf-8",errors="ignore")  # 解码成 utf-8,乱码直接跳过
    return text

def loader_pdf(file)->str:
    """
    读取pdf文件
    ：param file： streamlit 上传得到的pdf文件对象
    ：return：所有页面文字拼接成纯文本
    """
    reader = PdfReader(file)
    page_texts = []    # 用列表保存所有页面的文字
    for page in reader.pages:  # 遍历每一页
        page_text = page.extract_text()   # extract_text()获取每一页的文字
        if page_text:
            page_texts.append(page_text)
    return "\n".join(page_texts)

def loader_file(file)->str:
    """
    加载文件，根据文件后缀名判断文件类型
    ：param file： streamlit 上传得到的文件对象
    ：return：解码后的纯文本字符串
    """
    filename = file.name.lower()
    if filename.endswith(".txt"):
        return loader_txt(file)
    elif filename.endswith(".pdf"):
        return loader_pdf(file)
    else:
        raise ValueError(f"不支持的文件格式:{filename}")  # 抛出异常

