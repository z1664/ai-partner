# AI-Partner｜基于 RAG 的智能知识库问答助手

> 
> Python + Streamlit + FAISS + 智谱 GLM

## 项目亮点（放在最前面，面试官第一眼看到）

**检索增强生成 RAG**：基于文档检索，缓解大模型幻觉，回答可溯源
**容错体系**：网络断开、接口超时、连接异常全捕获，友好提示，不崩溃
**接口自动重试**：tenacity 指数退避重试，应对瞬时网络抖动
**文档 MD5 去重**：指纹校验，避免同一文件重复向量化，节约 token 成本
**滚动日志系统**：按大小自动切割日志，防止日志文件无限膨胀
**多会话隔离**：支持新建、切换、删除对话，会话上下文独立
**轻量化架构**：无重型中间件，开箱即用

> 
> 迭代说明：
> 阶段一：基础对话框架、会话管理、前端交互
> 阶段二：RAG 知识库、异常处理、重试机制、日志系统、MD5 去重、检索优化

## 技术栈

```
Python 3.10+
Streamlit        交互式Web前端
zhipuai          智谱GLM大模型SDK
FAISS-CPU        向量检索引擎
NumPy            向量数值计算
PyPDF            PDF文档解析
tenacity         接口重试装饰器
python-dotenv    环境变量管理
logging          滚动日志
hashlib          文件MD5指纹计算
```

## 项目架构

```
ai_partner/
├── main.py                 # 程序入口、Streamlit页面、会话调度
├── requirements.txt        # 依赖声明
├── .gitignore              # 敏感文件、缓存忽略配置
├── .env                    # API密钥（本地配置，不上传仓库）
├── src/
│   ├── session_manager.py  # 会话上下文组装
│   ├── session_store.py    # 会话持久化
│   ├── llm_client.py       # LLM调用、流式对话封装
│   ├── ui.py               # UI组件渲染
│   ├── logger.py           # 滚动日志模块
│   └── RAG/
│       ├── loader.py       # PDF文档加载解析
│       ├── splitter.py     # 文本分块策略
│       ├── embedding.py    # 向量化接口（带重试）
│       ├── vector_store.py # FAISS向量库增删清空
│       └── rag_chain.py    # RAG统一入口、MD5去重、检索链路
├── assets/                 # Logo资源
└── logs/                   # 自动生成日志目录
```

## 快速启动

1. 拉取代码

```
git clone https://github.com/z1664/ai-partner.git
cd ai_partner
```

2. 安装依赖

```
pip install -r requirements.txt
```

3. 配置环境变量，根目录新建 `.env`

```
ZHIPU_API_KEY=你的智谱Key
```

> 
> 密钥文件已加入 gitignore，避免密钥泄露

4. 启动服务

```
streamlit run main.py
```

## 使用流程

1. 网页端新建对话会话，支持多会话切换
2. 上传 PDF 知识库文件，自动解析、分块、向量化入库；重复文件自动拦截
3. 提问时自动检索相关文档片段，拼接约束 Prompt 交给大模型
4. 流式输出回答，断网 / 接口异常时捕获异常并给出友好提示
5. 支持一键清空知识库向量索引

## 工程化思考

1. **当前版本定位：轻量化演示版本**
向量库存储在内存，程序重启向量丢失；会话状态托管在 Streamlit session，适合单用户演示。
1. **后续工程化改造方案（你可以主动讲）**
   - 持久化：FAISS 落地存储，或者替换为 Chroma/Milvus 向量数据库
   - 数据层：引入 SQLite，持久化会话、文档元信息、上传记录，支持多用户
   - UI 瑕疵：原生上传组件状态同步问题，可自定义上传组件维护文件列表
   - 高级检索：增加 Rerank 重排、关键词 + 向量混合检索，提升检索精度
2. **稳定性设计思路**
网络请求增加指数退避重试；区分业务异常和网络异常；日志滚动防止磁盘打满；文件 MD5 去重控制接口成本。

## 项目总结

本项目完整实现一套**轻量化 RAG 问答应用**，从文档解析、向量化、检索、大模型生成到前端交互闭环。
在实现基础功能之外，重点做了**稳定性、容错、成本控制**的工程优化，是面向落地思路的 AI 应用开发实践。