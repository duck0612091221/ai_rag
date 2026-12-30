# AI Agentic RAG 高级企业知识库平台

实训项目。两组并行开发，本仓库包含本组（知识中枢入库侧 + 质量卫士）的后端与管理后台；检索侧与问答大脑由另一组交付，通过既定 HTTP 接口对接。

## 两组分工边界

| 模块 | 归属 | 内容 |
|---|---|---|
| 知识中枢 · 入库侧 | 本组 | 文档上传、格式解析、OCR 兜底、父子分块、知识库/文档/分块管理后台 |
| 知识中枢 · 检索侧 | 另一组 | 文本嵌入、PGVector 向量索引、BM25 倒排索引、混合检索 + RRF 融合、重排序 |
| 问答大脑 | 另一组 | 查询改写、检索调用、重排、生成、幻觉校验、兜底、SSE 流式、多轮会话 |
| 质量卫士 | 本组 | 评估数据集、四大指标、LLM-as-judge、评估看板、参数调优对比 |

调用链：管理后台 → 入库侧后端 → 解析/OCR/父子分块 →（交接）检索侧建索引；问答大脑调用检索侧生成答案；质量卫士拉取检索与生成结果计算指标并出看板。

## 仓库结构

```
ai_rag/
├── fastapi-app/            # 后端 FastAPI（异步）
│   ├── app/
│   │   ├── api/            # 路由：auth / kb / document / chunk / eval
│   │   ├── core/           # 配置、鉴权、错误码
│   │   ├── models/        # SQLAlchemy 模型：user/kb/document/chunk/eval
│   │   ├── schemas/        # Pydantic 入参出参
│   │   ├── db/             # 引擎、会话、建表
│   │   └── services/
│   │       ├── parsers/    # 多格式解析器工厂（docx/pdf/pptx/xlsx/md/html/txt）
│   │       ├── chunking/   # 父子分块、专业字段保护
│   │       ├── pipeline/   # 入库流水线、检索侧索引交接客户端
│   │       └── eval/       # 评估引擎、指标、LLM 裁判钩子
│   ├── scripts/            # 建库、种子数据、迁移、验证脚本
│   ├── tests/              # 后端单元测试（14 项）
│   ├── Dockerfile
│   └── requirements.txt
├── admin-web/              # Vue3 + Element Plus + ECharts 管理后台
│   └── src/
│       ├── api/            # 前端接口封装
│       ├── layouts/        # 主框架（用户信息 / 退出）
│       └── views/           # 登录、知识库、文档、分块、评估数据集、评估看板
├── docker-compose.yml      # mysql / pgvector / backend / web 四服务
└── .gitignore
```

## 本地启动

### 1. 后端

```powershell
cd fastapi-app
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env   # 按本地环境填写 MySQL / 模型 Key 等
.\.venv\Scripts\python.exe scripts\create_db.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 健康检查：http://127.0.0.1:8000/api/v1/health
- 接口文档（Swagger）：http://127.0.0.1:8000/docs

### 2. 前端

```powershell
cd admin-web
npm install
npm run dev
```

- 前端地址：http://127.0.0.1:5173 ，已配置 `/api` 代理到后端 8000。

### 3. 数据库

- 业务元数据：MySQL（`ai_rag` 库，utf8mb4）。
- 向量库：PostgreSQL + pgvector，由检索侧使用；本侧默认不强制依赖。

## 环境变量

复制 `fastapi-app/.env.example` 为 `.env`，主要项：

| 变量 | 说明 |
|---|---|
| `MYSQL_HOST/PORT/USER/PASSWORD/DB` | MySQL 连接 |
| `RETRIEVAL_SERVICE_URL` | 检索侧服务地址（默认 `http://127.0.0.1:8001`） |
| `DASHSCOPE_API_KEY` | 嵌入 / 裁判大模型 Key，留空时走本地兜底 |
| `CHUNK_PARENT_TOKENS / CHUNK_CHILD_TOKENS / CHUNK_OVERLAP_TOKENS` | 全局分块默认参数 |
| `JWT_SECRET / JWT_ALGORITHM / JWT_EXPIRE_MINUTES` | 登录鉴权配置 |

> `.env` 不纳入 Git；仓库只保留 `.env.example`。

## 演示账号

| 用户名 | 密码 | 角色 |
|---|---|---|
| admin | admin123 | 管理员 |
| demo | demo123 | 普通用户 |

账号由 `scripts/seed_admin.py` 写入；演示环境专用，部署前请修改密码。

## 接口约定

- 基础路径：`/api/v1`；统一响应信封 `{ code, message, data }`；分页 `data = { list, total, page, page_size }`。
- 完整字段口径以双方约定的接口文档为准：[API 接口文档 v1.0](https://my.feishu.cn/docx/ICTldr2l9oizY9xgjH3cgru36uc)。
- 入库侧 → 检索侧交接：`/index/chunks:upsert`、`/index/documents/{id}`、`/index/documents/{id}/status`。
- 质量卫士 → 检索侧/问答侧：`/retrieval/search`、`/chat/completion`。

## 测试

```powershell
cd fastapi-app
.\.venv\Scripts\python.exe -m pytest
```

覆盖：密码哈希与 JWT 签发/校验/篡改、分块器与字段保护、四大指标计算、鉴权依赖。

## 当前状态与降级说明

- 本组闭环：上传 → 哈希去重 → 解析 → OCR 兜底 → 父子分块 → 落 MySQL → 管理后台预览；质量卫士数据集/任务/指标/看板/对比可用。
- 检索侧或问答侧未启动时，交接与检索调用自动降级：分块仍完整入库，文档标记 `completed` 并在 `error_msg` 注明索引待同步；评估检索退化为本地关键词匹配，裁判打分退化为启发式规则，不阻塞演示。
- 待另一组接通后：嵌入向量、双索引、混合检索 + RRF、重排序、LangGraph 编排、SSE 流式、多轮对话；接通后需用真实链路复测评估指标并更新调优报告。

## 容器化

项目根目录：

```powershell
docker compose up -d
```

包含 mysql、pgvector、backend、web 四个服务；Web 默认经 nginx 暴露，后端 8000。
