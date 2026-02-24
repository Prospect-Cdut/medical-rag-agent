# 医学 RAG 智能体

这是一个面向医生、医学生与科研人员的中英双语医学助手项目。

- 项目周期：2026-02-22 到 2026-05-31
- 技术栈：FastAPI、LangGraph、MCP Client、Weaviate、Next.js
- V1 范围：医学问答、鉴别诊断提示、药品信息检索、角色化回答

## 当前状态

项目骨架已初始化。详细执行规范见 `docs/DEV_SPEC_MEDICAL_AGENT.md`。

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

## 默认测试账号

- `doctor_demo / demo123`
- `student_demo / demo123`
- `research_demo / demo123`

## 药品数据（openFDA 按药名筛选）

不建议在 7 天冲刺里处理 DailyMed 全量月包（2GB+）。优先按药名白名单拉取：

```powershell
cd c:\Users\24633\Desktop\medical-rag-agent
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
cd c:\Users\24633\Desktop\medical-rag-agent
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
cd c:\Users\24633\Desktop\medical-rag-agent
python scripts\check_data_readiness.py
```

将中英文指南入库到现有 MCP RAG：

```powershell
cd c:\Users\24633\Desktop\medical-rag-agent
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
