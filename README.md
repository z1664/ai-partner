# AI-Partner｜基于 RAG 的智能对话助手

Python + FastAPI + Streamlit + FAISS + 智谱 GLM / DeepSeek

## 项目简介

一个支持文档知识库的 AI 对话助手：上传 PDF/TXT 后自动解析、分块、向量化入库，提问时检索相关片段。

**当前版本已从单体应用重构为前后端分离架构**：FastAPI 提供接口层，Streamlit 作为独立前端通过 HTTP 调用。

## 架构

```text
Streamlit 前端 (8501)
      │  HTTP / SSE
      ▼
FastAPI 接口层 (8000)  ← api.py，6 个 REST 接口
      │  函数调用
      ▼
业务层 src/             ← RAG 链路、LLM 客户端、会话管理
      │
      ▼
FAISS 索引 + 本地 JSON   ← 持久化
```


## 接口清单

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | /health | 健康检查 |
| GET | /kb/status | 知识库状态：分块数、文档列表 |
| POST | /kb/upload | 上传文档并入库（multipart） |
| DELETE | /kb | 清空知识库 |
| POST | /chat | 非流式对话 |
| POST | /chat/stream | SSE 流式对话 |

启动后访问 `http://127.0.0.1:8000/docs` 可查看自动生成的交互式接口文档。

## 技术要点

- **检索增强生成**：文档分块 → 向量化 → FAISS 检索 → 拼接 Prompt，回答可溯源
- **流式输出**：SSE 逐 token 推送，定义 `token / warning / error / done` 四类事件，前端按事件类型处理
- **异常分层**：向量侧与模型侧分开，网络 / 超时 / 状态码分开，统一收敛为结构化错误码
- **记忆压缩**：按 token 阈值滚动摘要历史对话，保留最近 6 轮原文，摘要累积合并而非覆盖
- **索引持久化**：临时文件 + 原子替换写盘，启动时校验索引与元数据条数一致，不一致则降级为空库
- **上传去重**：MD5 指纹校验，去重记录与索引同生命周期落盘

## 快速启动

1. 安装依赖

```bash
pip install -r requirements.txt
```

2. 配置环境变量，在根目录新建 `.env`

```bash
DEEPSEEK_API_KEY=你的DeepSeekKey
ZHIPU_API_KEY=你的智谱Key
```

3. 启动 FastAPI 服务

```bash
uvicorn api:app --port 8000
```

4. 另开一个终端，启动 Streamlit 前端

```bash
streamlit run main.py
```


## 设计取舍

- **服务端无状态**：会话历史由前端持有，每次请求随消息体传入。后端不保存会话，任意实例都能处理任意请求。
- **单进程部署**：FAISS 索引驻留进程内存，因此固定单 worker；多 worker 会导致上传与查询命中不同进程。
- **单用户定位**：当前版本未做鉴权与多租户隔离，知识库为全局唯一，适合本地演示与个人使用。

## 迭代记录

- 阶段一：对话框架、多会话管理、前端交互
- 阶段二：RAG 知识库、异常处理、重试机制、日志、MD5 去重
- 阶段三：FastAPI 接口层拆分、SSE 流式、索引持久化

