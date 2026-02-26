# 医学 RAG 智能体

这是一个面向医生、医学生与科研人员的中英双语医学助手项目。

- 项目周期：2026-02-22 到 2026-05-31
- 技术栈：FastAPI、LangGraph、MCP Client、Weaviate、Next.js
- V1 范围：医学问答、鉴别诊断提示、药品信息检索、角色化回答

## 当前状态

项目骨架已初始化。详细执行规范见 `docs/DEV_SPEC_MEDICAL_AGENT.md`。

当前已完成：
- 后端主链路：`/chat/ask`、`/chat/stream`、`/chat/history/*`
- LangGraph 最小编排链路（plan -> react -> retrieve -> build_response）
- 角色策略与免责声明策略
- MCP 检索接入（Windows 新环境默认 direct）
- 指南真实入库回归（含扫描版 PDF OCR）

## 系统架构（当前实现）

```
Frontend (Next.js)
  -> Backend API (FastAPI)
     -> MedicalAgent (LangGraph MVP)
        -> MCPKnowledgeClient (direct / stdio)
           -> MODULAR-RAG-MCP-SERVER
              -> Chroma + BM25
```

## 快速启动

### 1）启动 Weaviate（Docker）

```powershell
cd infra
docker compose -f docker-compose.weaviate.yml up -d
```

### 2）启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
uvicorn app.main:app --reload --port 8000
```

### 3）启动前端

```powershell
cd frontend
npm install
npm run dev
```

### 4）访问地址

- 前端：http://localhost:3000
- 后端 OpenAPI：http://localhost:8000/docs

## 接口示例

### 1）同步问答 `/api/v1/chat/ask`

```bash
curl -X POST "http://localhost:8000/api/v1/chat/ask" ^
  -H "Content-Type: application/json" ^
  -d "{\"query\":\"患者发热咳嗽3天，伴乏力\",\"role\":\"doctor\",\"language\":\"zh\"}"
```

### 2）流式问答 `/api/v1/chat/stream`

```bash
curl -N -X POST "http://localhost:8000/api/v1/chat/stream" ^
  -H "Content-Type: application/json" ^
  -d "{\"query\":\"Summarize evidence for CAP\",\"role\":\"researcher\",\"language\":\"en\"}"
```

### 3）会话历史 `/api/v1/chat/history/{session_id}`

```bash
curl "http://localhost:8000/api/v1/chat/history/<session_id>"
```

## 一键端到端回归

后端启动后，可执行：

```powershell
cd <your-workspace>\medical-rag-agent
.\scripts\verify_e2e.ps1 -ApiBase http://localhost:8000
```

如需强制校验引用存在：

```powershell
.\scripts\verify_e2e.ps1 -ApiBase http://localhost:8000 -RequireCitation
```

## 评测与 badcase 闭环

运行评测（基于 `data/eval/golden_test_set_v1.json`）：

```powershell
cd <your-workspace>\medical-rag-agent
python scripts\evaluate_mvp.py --api-base http://localhost:8000
```

输出：
- `data/eval/eval_results/eval_*.json`
- `data/eval/badcase_collection.json`

标记 badcase 已修复：

```powershell
python scripts\badcase_loop.py --mark-resolved case_doctor_zh_001 case_student_en_001
```

## Cohere 重排精调（实验脚本）

> 在 MCP 侧切换 Cohere rerank 配置（开/关）后，分别运行下列脚本做 A/B 对比。

```powershell
cd <your-workspace>\medical-rag-agent\backend
python ..\scripts\tune_cohere_rerank.py --dataset ..\data\eval\golden_test_set_v1.json --top-k-list 3,5,8,10
```

输出：
- `data/eval/eval_results/cohere_tuning_report.json`

## 认证与审计

- 默认 `AUTH_MODE=dev`，可切换 `AUTH_MODE=jwt`
- `REQUIRE_AUTH_ON_CHAT=true` 时，`/chat/ask` 和 `/chat/stream` 需要 Bearer token
- 审计日志默认写入 `./logs/audit.jsonl`

## 新电脑初始化（Windows）

1）准备兄弟仓库目录（推荐）：
- `agent_rag/medical-rag-agent`
- `agent_rag/MODULAR-RAG-MCP-SERVER`

2）安装 MCP 仓库依赖（否则会报 `No module named 'mcp'`）：

```powershell
cd ..\MODULAR-RAG-MCP-SERVER
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

3）在本仓库创建 `.env`（从 `.env.example` 复制）并设置：
- `MCP_SERVER_MODE=direct`（Windows 新环境建议先用 direct）
- `MCP_SERVER_PATH=<你的绝对路径>/MODULAR-RAG-MCP-SERVER/src/mcp_server/server.py`
- `MCP_SERVER_WORKDIR=<你的绝对路径>/MODULAR-RAG-MCP-SERVER`
- 可选：`MCP_PYTHON_BIN=<你的绝对路径>/MODULAR-RAG-MCP-SERVER/.venv/Scripts/python.exe`

> 说明：当前 Windows 环境建议优先 `direct`。后续环境稳定后，请切回 `stdio` 做协议一致性验证（将 `MCP_SERVER_MODE` 改为 `stdio` 并回归 `/chat/ask`、`/chat/stream`）。

4）先做连通性检查：

```powershell
cd .\medical-rag-agent
.\scripts\ingest_guidelines_to_mcp.ps1 -DryRun
```

## 默认测试账号

- `doctor_demo / demo123`
- `student_demo / demo123`
- `research_demo / demo123`

## 药品数据（openFDA 按药名筛选）

不建议在 7 天冲刺里处理 DailyMed 全量月包（2GB+）。优先按药名白名单拉取：

```powershell
cd <your-workspace>\medical-rag-agent
python scripts\fetch_drug_labels.py `
  --drug-list data\raw\drugs\drug_whitelist_example.txt `
  --out data\raw\drugs\openfda_drug_labels.jsonl `
  --per-drug 5
```

输出文件：
- `data/raw/drugs/openfda_drug_labels.jsonl`
- `data/raw/drugs/openfda_missed_drugs.txt`

中文医院场景建议使用“中文名映射英文查询词”方式：

```powershell
cd <your-workspace>\medical-rag-agent
python scripts\fetch_drug_labels.py `
  --mapping-csv data\raw\drugs\drug_name_mapping_example.csv `
  --out data\raw\drugs\openfda_drug_labels.jsonl `
  --per-drug 5
```

说明：
- `zh_name` 用于中文展示
- `query_name` 用于 openFDA 检索（英文通用名命中率更高）

## 语料检查与指南入库

先检查当前数据就绪度：

```powershell
cd <your-workspace>\medical-rag-agent
python scripts\check_data_readiness.py
```

将中英文指南入库到现有 MCP RAG：

```powershell
cd <your-workspace>\medical-rag-agent
.\scripts\ingest_guidelines_to_mcp.ps1 -DryRun
.\scripts\ingest_guidelines_to_mcp.ps1
```

## 目录结构

- `docs/`：开发规范、周报模板、STAR 面试稿模板
- `backend/`：FastAPI + Agent 编排骨架
- `frontend/`：Next.js 页面骨架
- `infra/`：本地基础设施 docker 配置
- `configs/`：配置模板

## 说明

系统可给出疑似诊断与治疗建议，但在涉及治疗建议时必须输出强免责声明。
