# AI Agentic RAG 企业知识库平台

实训项目：AI Agentic RAG 高级企业知识库平台。仓库分两部分：

- `fastapi-app/`：后端。入库侧负责文档上传、多格式解析、OCR 兜底、父子分块、知识库/文档/分块管理接口；质量卫士负责评估数据集、评估任务、四大指标计算与对比接口，并按接口契约对接检索侧（向量化 + 双索引）与问答大脑。
- `admin-web/`：Vue3 管理后台。知识库/文档/分块三级管理界面，以及质量卫士评估数据集管理与 ECharts 评估看板。

## 技术栈

- Python 3.12 + FastAPI（异步）+ Uvicorn
- SQLAlchemy 2.0 async + aiomysql（MySQL 业务库）
- PostgreSQL + pgvector（向量库，检索侧使用）
- 解析：python-docx / PyMuPDF / python-pptx / openpyxl / BeautifulSoup / markdown
- OCR：RapidOCR（onnxruntime，本地离线）
- 大模型 / 嵌入：LangChain + DashScope（text-embedding-v4，1024 维）

## 目录结构

```
fastapi-app/
├── app/
│   ├── main.py                 # FastAPI 入口、CORS、错误处理、路由注册
│   ├── api/                    # API 层：请求接收、参数校验、统一响应
│   │   ├── kb.py               # 知识库增删改查
│   │   ├── document.py         # 文档上传/列表/详情/预览/重试/删除
│   │   ├── chunk.py            # 分块树/列表/详情/修订
│   │   └── deps.py             # 公共依赖、404 校验、ID 生成
│   ├── core/                   # 配置、错误码
│   ├── common/response.py      # 统一响应与分页封装
│   ├── models/                 # SQLAlchemy 模型：kb / document / chunk
│   ├── schemas/                # Pydantic 入参出参
│   ├── db/                     # 引擎、会话、建表脚本
│   └── services/
│       ├── parsers/            # 多格式解析器工厂 + 各格式解析器
│       ├── chunking/           # 父子分块、专业字段保护
│       └── pipeline/          # 入库流水线、检索侧索引交接客户端
├── scripts/                    # 建库、重置、验证脚本
├── Dockerfile                  # 后端镜像（compose 位于项目根目录）
├── .env                        # 环境变量
└── requirements.txt
```

## 鉴权与账号

- 密码使用 bcrypt 哈希存储，登录成功签发 HS256 JWT（默认 720 分钟有效），后续请求在 `Authorization: Bearer <token>` 头携带。
- 受保护接口（知识库 / 文档 / 分块 / 评估）统一通过 `get_current_user` 依赖校验；`require_admin` 依赖用于需要管理员角色的操作。
- 种子账号（运行 `scripts/seed_admin.py` 写入）：

| 用户名 | 密码 | 角色 |
|---|---|---|
| admin | admin123 | 管理员 |
| demo | demo123 | 普通用户 |

- 鉴权接口：`POST /auth/register`、`POST /auth/login`、`GET /auth/me`。

## 本地启动

1. 创建虚拟环境并安装依赖（清华镜像）：

```powershell
cd fastapi-app
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --no-cache-dir
```

2. 启动数据库（二选一）：

- Docker：`docker compose up -d`
- 或使用本地 MySQL，在 `.env` 中修正 `MYSQL_*` 配置。

3. 建库建表：

```powershell
.\.venv\Scripts\python.exe scripts\create_db.py
.\.venv\Scripts\python.exe -m app.db.init_db
```

4. 启动后端：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

5. 健康检查：<http://127.0.0.1:8000/api/v1/health>；接口文档：<http://127.0.0.1:8000/docs>

## 核心接口（前缀 /api/v1）

| 模块 | 方法 | 路径 |
|---|---|---|
| 知识库 | POST | `/kb` |
| 知识库 | GET | `/kb` |
| 知识库 | GET | `/kb/{kb_id}` |
| 知识库 | PUT | `/kb/{kb_id}` |
| 知识库 | DELETE | `/kb/{kb_id}` |
| 文档 | POST | `/kb/{kb_id}/documents` |
| 文档 | GET | `/kb/{kb_id}/documents` |
| 文档 | GET | `/documents/{document_id}` |
| 文档 | GET | `/documents/{document_id}/preview` |
| 文档 | POST | `/documents/{document_id}/reparse` |
| 文档 | DELETE | `/documents/{document_id}` |
| 分块 | GET | `/documents/{document_id}/chunks/tree` |
| 分块 | GET | `/documents/{document_id}/chunks` |
| 分块 | GET | `/chunks/{chunk_id}` |
| 分块 | PUT | `/chunks/{chunk_id}` |
| 评估数据集 | POST | `/eval/datasets` |
| 评估数据集 | GET | `/eval/datasets` |
| 评估样本 | GET | `/eval/datasets/{dataset_id}/samples` |
| 评估任务 | POST | `/eval/runs` |
| 评估任务 | GET | `/eval/runs` |
| 评估任务 | GET | `/eval/runs/{run_id}` |
| 评估样本得分 | GET | `/eval/runs/{run_id}/samples/{sample_id}` |
| 任务对比 | GET | `/eval/runs:compare` |

检索侧交接接口（由检索侧实现，本服务调用）：`/index/chunks:upsert`、`/index/documents/{id}`、`/index/documents/{id}/status`。

## 前端启动（admin-web）

```powershell
cd admin-web
npm install --registry https://registry.npmmirror.com
npm run dev
```

前端地址：<http://127.0.0.1:5173>，已配置 `/api` 代理到后端 8000。页面包含：知识库管理、文档管理（上传/状态/重试/删除）、分块树预览、评估数据集管理、评估看板（四大指标雷达图、分场景柱状图、历史任务对比）。

## 分块策略

- 父块：按章节/标题边界切分，目标 `chunk_parent_tokens`（默认 800 token），保留完整语义，供生成侧回填上下文。
- 子块：父块内按句子切分，目标 `chunk_child_tokens`（默认 300 token），相邻块保留 `chunk_overlap_tokens`（默认 60 token）重叠。
- 专业字段保护：型号编号、复合英文词（如 `RTX-4090`、`12VHPWR`、`FastAPI`）切分前占位、切分后还原，避免被拆成碎片。
- 溯源元数据：页码、标题路径、来源类型随分块落库，支持答案回溯到文档页码与分块。

## 当前进度

- [x] 后端脚手架、配置、统一响应与错误码
- [x] JWT 登录鉴权：注册 / 登录 / 当前用户，密码 bcrypt 哈希，受保护接口统一校验 token
- [x] MySQL 业务表 + 评估表模型与建表
- [x] 知识库 / 文档 / 分块管理接口
- [x] DOCX / PDF / PPTX / XLSX / Markdown / HTML / TXT 解析器工厂
- [x] PDF 扫描件 OCR 兜底（RapidOCR）
- [x] 父子分块 + 重叠窗口 + 专业字段保护；知识库级分块参数可配置
- [x] 检索侧索引交接客户端（HTTP 契约对接，检索不可达时本地兜底）
- [x] 质量卫士：评估数据集 / 样本 / 评估任务 / 指标汇总 / 多轮对比 / 样本明细接口
- [x] Vue3 管理后台：知识库、文档、分块三级界面与分块树预览
- [x] 质量卫士 ECharts 看板：雷达图、分场景柱状图、历史任务对比
- [x] LLM-as-judge 裁判钩子（配置 Key 后走真实模型，未配置时启发式兜底）
- [x] 评估明细落库：系统答案、命中分块、裁判评语，支持坏例归因
- [x] 接口契约对齐：`dataset_name`、分页 `page/page_size`、检索/问答请求 `filters/enable_rerank/history`、评估参数快照 `child_chunk_tokens/overlap_tokens`
- [x] 单文档 `parse_options` 分块参数覆盖；知识库/文档删除联动清理检索侧索引
- [x] 后端 / 前端 Dockerfile 与根目录 docker-compose（含后端、Web、MySQL、pgvector）
- [x] 评估调优报告框架（在线文档，见下方链接）
- [ ] 检索侧：嵌入、PGVector 向量索引、BM25 倒排、混合检索（另一组）
- [ ] 问答大脑：LangGraph 编排、SSE 流式、多轮对话（另一组）
- [ ] 真实链路接通后复测评估指标并更新报告数值

## 备注

- 检索侧服务地址在 `.env` 的 `RETRIEVAL_SERVICE_URL`。检索侧未启动时，分块仍会完整落入 MySQL，文档状态标记为 completed 并在 `error_msg` 注明索引待同步，不阻塞入库闭环演示。
- 嵌入模型 API Key 在 `.env` 的 `DASHSCOPE_API_KEY` 填写。
- 评估调优报告（框架版）：https://my.feishu.cn/docx/LVymd6ELeoReFPxoPxxcYg0W6Dd
- 容器化部署：在项目根目录 `docker compose up -d`，Web 访问 http://127.0.0.1:8080 ，后端 http://127.0.0.1:8000
