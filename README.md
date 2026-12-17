nexus-rag/
├── backend/
│   ├── pyproject.toml                  # uv 依赖管理（替代 requirements.txt）
│   ├── uv.lock                         # 锁版本
│   ├── .env.example                    # 环境变量模板：LLM/MinerU/Milvus/Mongo/MinIO
│   ├── .env                            # 本地真实密钥，不进 Git
│   └── app/
│       ├── __init__.py
│       ├── main.py                     # FastAPI 启动入口，注册路由、CORS、中间件
│       │
│       ├── core/                       # 全局基础设施与横切能力
│       │   ├── __init__.py
│       │   ├── config.py               # 原 atguigu/config/config.py：MineruConfig 等全局/域配置；后续可拆 config/ 目录
│       │   ├── logger.py               # 原 tool/logger.py：统一日志
│       │   ├── exceptions.py           # 自定义业务异常（后续需要再加）
│       │   └── paths.py                # 根目录、runtime、temp、frontend 路径常量
│       │
│       ├── api/                        # FastAPI 路由层：只做参数接收/校验/调用 service
│       │   ├── __init__.py
│       │   ├── deps.py                 # 依赖注入：单例、session、service 获取
│       │   ├── import_router.py        # 文档上传、触发导入流水线、查询任务状态
│       │   └── query_router.py         # 问答接口、SSE 流式输出、会话历史
│       │
│       ├── schemas/                    # Pydantic 请求/响应模型
│       │   ├── __init__.py
│       │   ├── import_schema.py        # 上传请求、导入任务响应
│       │   ├── query_schema.py         # 提问请求、检索结果、SSE 事件
│       │   └── task_schema.py          # 任务/节点状态
│       │
│       ├── services/                   # 业务编排层：把 API 请求接到 LangGraph/任务/存储
│       │   ├── __init__.py
│       │   ├── import_service.py       # 接收文件、MinIO/本地落盘、后台跑导入图
│       │   ├── query_service.py        # 跑查询图、检索+生成、流式返回
│       │   └── task_service.py         # 任务状态表、进度更新
│       │
│       ├── processors/                 # LangGraph 工作流核心（原 import_process 升级）
│       │   ├── __init__.py
│       │   ├── import_process/
│       │   │   ├── __init__.py
│       │   │   ├── base.py             # 原 import_process/base.py：NodeBase 抽象基类
│       │   │   ├── state.py            # 原 import_process/state.py：ImportGraphState
│       │   │   ├── graph.py            # 原 import_process/main_graph.py：StateGraph 构建、节点注册、条件路由、compile
│       │   │   └── nodes/
│       │   │       ├── __init__.py
│       │   │       ├── node_entry.py                # 入口：校验路径/后缀，分流 pdf/md
│       │   │       ├── node_pdf_to_md.py            # MinerU 上传、轮询、下载、解压、改名
│       │   │       ├── node_md_img.py               # 提取图片+上下文、多模态摘要、MinIO、替换 md
│       │   │       ├── node_document_split.py       # 按标题层级切 section，再二次 chunk
│       │   │       ├── node_item_name_recognition.py# 商品名/实体识别
│       │   │       ├── node_bge_embedding.py        # BGE-M3 稠密+稀疏向量化
│       │   │       └── node_import_milvus.py        # 写入 Milvus/Mongo
│       │   │
│       │   └── query_process/          # 查询/问答流水线（后面写）
│       │       ├── __init__.py
│       │       ├── base.py             # 查询节点基类
│       │       ├── state.py            # QueryGraphState：query/history/docs/answer
│       │       ├── graph.py            # 查询 StateGraph
│       │       └── nodes/
│       │           ├── __init__.py
│       │           ├── node_rewrite_query.py        # 查询改写、指代消解
│       │           ├── node_multi_recall.py         # Milvus 稠密/稀疏等多路召回
│       │           ├── node_rerank.py               # BGE-Rerank
│       │           ├── node_generate_answer.py      # Prompt 拼接 + LLM 流式生成
│       │           └── node_evaluate.py             # 可选：RAGAS/日志评估
│       │
│       ├── utils/                      # 外部中间件/模型/纯工具封装（原 tool/ 升级）
│       │   ├── __init__.py
│       │   ├── json_format.py          # 原 tool/json_format.py：日志/调试 JSON 格式化
│       │   ├── minio_client.py         # 原 tool/minio_client_tool.py：MinIO 上传/URL/前缀清理
│       │   ├── milvus_client.py        # 后续：MilvusClient 单例、collection 操作
│       │   ├── mongo_client.py         # 后续：会话历史/文档摘要读写
│       │   ├── llm_client.py           # 后续：ChatOpenAI 兼容 DashScope/DeepSeek
│       │   ├── bge_embedding.py        # 后续：BGE-M3 加载与 encode
│       │   ├── bge_rerank.py           # 后续：FlagReranker
│       │   ├── sse.py                  # 后续：SSE 事件队列
│       │   └── rate_limiter.py         # deque 滑动窗口限流
│       │
│       ├── prompts/                    # 提示词模板单独管理
│       │   ├── __init__.py
│       │   ├── import_prompt.py        # 图片摘要、商品名提取等 prompt
│       │   └── query_prompt.py         # 改写、回答、引用溯源 prompt
│       │
│       └── runtime/                    # 运行时数据目录（gitignore，代码里 paths.py 指向它）
│           ├── uploads/                # 用户上传原始文件
│           └── temp/                   # 解压/中间产物
│
├── frontend/                           # 后续前端：独立目录，不和 backend 混
│   ├── package.json
│   └── src/
│
├── .gitignore                          # 忽略 .env/.venv/runtime/__pycache__/.idea
└── README.md                           # 架构图、技术栈、启动方式