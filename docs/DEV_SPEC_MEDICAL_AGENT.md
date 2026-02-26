# DEV_SPEC_MEDICAL_AGENT

> 版本：v0.3
> 日期：2026-02-22
> 项目周期：2026-02-22 至 2026-05-31

---

## 目录

- [1. 项目概述](#1-项目概述)
- [2. 核心特点](#2-核心特点)
- [3. 技术选型](#3-技术选型)
  - [3.1 总体技术栈](#31-总体技术栈)
  - [3.2 Agent 编排层设计](#32-agent-编排层设计)
  - [3.3 API 接口设计](#33-api-接口设计)
  - [3.4 数据层设计](#34-数据层设计)
  - [3.5 MCP 集成设计](#35-mcp-集成设计)
  - [3.6 多轮对话与流式输出设计](#36-多轮对话与流式输出设计)
  - [3.7 槽位抽取模块设计](#37-槽位抽取模块设计)
  - [3.8 角色策略与免责声明设计](#38-角色策略与免责声明设计)
  - [3.9 固定模板输出设计](#39-固定模板输出设计)
  - [3.10 配置管理设计](#310-配置管理设计)
  - [3.11 可观测性设计](#311-可观测性设计)
  - [3.12 错误处理与降级策略](#312-错误处理与降级策略)
- [4. 测试方案](#4-测试方案)
- [5. 评测数据集构建指南](#5-评测数据集构建指南)
- [6. 系统架构与模块设计](#6-系统架构与模块设计)
- [7. 项目排期](#7-项目排期)
- [8. 可扩展性与未来展望](#8-可扩展性与未来展望)
- [Changelog](#changelog)

---

## 1. 项目概述

### 1.1 项目背景

本项目面向医生、医学生、科研人员，构建一个基于 RAG + Agent 的中英双语医学智能助手。系统目标是将「医学知识检索、疑似诊断支持、药品信息查询、角色化回答」整合为统一工作流，并通过引用溯源提升可解释性与可信度。

### 1.2 项目目标

- 为医生提供疑似诊断与治疗建议支持（含强免责声明机制）
- 为医学生提供教学模式下的病例理解与知识学习支持
- 为科研人员提供文献导向问答与检索支持
- 形成可汇报、可迭代、可开源展示的完整工程项目

### 1.3 项目边界

- **V1 聚焦病种域**：呼吸系统 + 感染性疾病
- **V1 输入**：自由文本，系统自动进行病历槽位抽取
- **V1 输出**：固定医学模板，确保结构清晰
- **V1 对话模式（目标）**：支持多轮会话（带上下文记忆）+ 流式输出（SSE）；当前为同步单轮 `/chat/ask`
- **V1 认证**：开发阶段测试账号登录，不接入生产级账户体系
- **V1 不提供**：自动处方与医嘱执行能力

### 1.4 安全与责任声明

系统输出仅用于临床决策支持与教学辅助，不替代执业医师判断。凡涉及治疗建议的回答，必须附加强免责声明，且应提示用户遵循医院规范与上级医师意见。

---

## 2. 核心特点

### 2.1 角色感知的医学智能体

系统根据用户角色（医生 / 医学生 / 科研人员）动态调整输出内容的深度、范围与安全约束：

| 角色 | 核心能力 | 限制说明 |
|------|---------|---------|
| **医生** | 疑似诊断 Top-5、治疗建议、药品检索、相互作用查询 | 附加免责声明 |
| **医学生** | 疑似诊断 Top-3、教学型建议、药品基础信息 | 限制高风险输出，强制教学提示 |
| **科研人员** | 文献证据、研究导向回答、证据分级 | 不提供治疗建议 |

### 2.2 固定化医学输出模板

每次回答统一包含 8 个结构化字段（详见 [3.9 节](#39-固定模板输出设计)）：
1. 疑似诊断（Top-N）
2. 依据与推理
3. 建议检查
4. 初步处理建议
5. 用药注意与相互作用
6. 红旗症状
7. 引用来源
8. 免责声明（仅治疗相关场景出现）

### 2.3 RAG + Agent 复合能力

- 先检索后生成，降低幻觉风险
- Plan-and-Solve 对复杂问题拆解为子任务
- ReAct 驱动工具调用与多步推理
- 引用溯源增强可验证性

### 2.4 与既有 MCP 服务解耦集成

新项目作为**应用层与编排层**，通过 MCP Client 调用既有 `MODULAR-RAG-MCP-SERVER` 工具，复用检索能力，避免重复建设。

```
本项目 (Medical Agent)          既有项目 (RAG MCP Server)
┌────────────────────┐         ┌─────────────────────────┐
│ Frontend (Next.js) │         │                         │
│        │           │         │  query_knowledge_hub    │
│ API Layer (FastAPI)│ stdio   │  list_collections       │
│        │           │◄───────►│  get_document_summary   │
│ Agent (LangGraph)  │ JSON-RPC│                         │
│        │           │         │  Weaviate + m3e-base    │
│ MCP Client         │         │  Hybrid Search + Rerank │
└────────────────────┘         └─────────────────────────┘
```

### 2.5 中英双语输出

支持 `zh/en` 输出控制，覆盖中文临床场景和英文文献场景。系统 Prompt、模板文案、免责声明均有双语版本。

### 2.6 多轮对话与流式输出

- **多轮对话**：通过 `session_id` 维持会话上下文，Agent 能理解上下文指代（如「那改用阿奇霉素呢？」）
- **流式输出**：采用 SSE（Server-Sent Events）逐段推送结构化回答字段，前端分段渲染，提升交互体验

---

## 3. 技术选型

### 3.1 总体技术栈

| 层级 | 技术 | 选型理由 |
|------|------|---------|
| **后端框架** | Python + FastAPI | 接口清晰、原生异步、便于工程化与测试 |
| **Agent 编排** | LangGraph | 适合多节点、多阶段可控编排，支持条件分支与循环 |
| **协议集成** | MCP stdio (JSON-RPC) | 可直接复用已有 RAG 服务，降低实现成本 |
| **向量库** | Weaviate (Docker 本地，目标) | 当前 MCP 检索侧默认配置为 Chroma，后续切换到 Weaviate |
| **Embedding** | 本地 `m3e-base`（目标） | 当前入库侧依赖 MCP 配置的 embedding provider，需补齐 key 或切本地 |
| **生成模型** | DeepSeek API | 性价比高、中文能力强、API 稳定 |
| **重排模型** | Cohere Reranker（目标） | 当前冲刺阶段以检索+模板为主，重排精调后置 |
| **前端** | Next.js 14 + React 18 | 便于快速构建可展示的 Web 应用 |

**运行环境**：
- 开发环境：Windows 本地
- 容器：Docker（主要用于 Weaviate）
- 启动方式：前后端分离，本地联调

---

### 3.2 Agent 编排层设计

> **什么是 Agent 编排？**
>
> Agent 编排是指系统收到用户问题后，**如何一步步决定该做什么**的控制逻辑。类比一个医生接诊的思维过程：
> 1. **分析问题**（Plan）：判断患者问的是什么类型的问题，需要哪些信息
> 2. **采取行动**（Act）：查阅指南、查药品说明书、做检查
> 3. **观察结果**（Observe）：看查到的信息是否足够回答问题
> 4. **决定下一步**（Think）：信息够了就综合回答，不够就继续查
>
> 本项目通过 **LangGraph** 将这个思维过程编码为一个**状态机图（State Graph）**，每个步骤是图中的一个节点，数据在节点间流转。

#### 3.2.1 编排策略：Plan-and-Solve + ReAct

本项目采用两层编排策略的组合：

**第一层：Plan-and-Solve（任务规划）**

将复杂医学问题拆解为有序的子任务列表。拆分由 LLM 完成，而非硬编码。

```
用户输入: "患者发热咳嗽三天，伴有乏力，有糖尿病史"
        │
        ▼
   Plan-and-Solve
        │
        ▼
  子任务列表:
  1. 抽取关键症状：发热、咳嗽、乏力
  2. 识别高危因素：糖尿病史
  3. 检索「发热+咳嗽+糖尿病」相关指南
  4. 检索相关药品相互作用（降糖药 vs 抗感染药）
  5. 综合证据生成结构化回答
```

**第二层：ReAct（推理-行动循环）**

对每个子任务，Agent 进入 Thought → Action → Observation 循环，按需调用工具获取信息：

```
Thought: 需要查询「社区获得性肺炎+糖尿病」的临床指南
Action:  query_knowledge_hub("CAP treatment diabetes comorbidity", top_k=5)
Observation: 检索到 3 条相关指南片段...
Thought: 证据足够，需要进一步查药品相互作用
Action:  query_knowledge_hub("metformin azithromycin interaction", top_k=3)
Observation: 检索到 1 条药品交互信息...
Thought: 信息充分，开始组织结构化回答
Action:  生成最终回答（不再调用工具）
```

#### 3.2.2 LangGraph 状态图设计

```
                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
                 ┌──────────────────┐
                 │  slot_extract    │  从自由文本抽取病历槽位
                 └────────┬─────────┘
                          │
                          ▼
                 ┌──────────────────┐
                 │  plan            │  LLM 生成子任务列表
                 └────────┬─────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  react_loop           │◄──────────┐
              │  (Thought→Act→Obs)    │           │
              └───────────┬───────────┘           │
                          │                       │
                    ┌─────┴──────┐                │
                    │            │                │
                ┌───▼───┐   ┌───▼────┐           │
                │ tool  │   │ finish │           │
                │ call  │   │ check  │           │
                └───┬───┘   └───┬────┘           │
                    │           │                │
                    ▼           │  未完成         │
              ┌──────────┐     └────────────────┘
              │observation│
              └─────┬─────┘     完成
                    │           │
                    └───────────┘
                          │
                          ▼
                 ┌──────────────────┐
                 │  build_response  │  组装结构化模板
                 └────────┬─────────┘
                          │
                          ▼
                 ┌──────────────────┐
                 │  policy_guard    │  角色策略 + 免责声明
                 └────────┬─────────┘
                          │
                          ▼
                    ┌─────────┐
                    │   END   │
                    └─────────┘
```

#### 3.2.3 State 结构定义

LangGraph 的核心概念是 **State（状态）**，所有节点共享和修改同一个 State 对象：

```python
from typing import TypedDict, Annotated
from langgraph.graph import add_messages

class AgentState(TypedDict):
    # === 输入 ===
    query: str                          # 用户原始输入
    role: RoleType                      # 用户角色
    language: LanguageType              # 输出语言
    session_id: str                     # 会话 ID
    chat_history: list[dict]            # 多轮对话历史

    # === 槽位抽取结果 ===
    slots: dict                         # 结构化病历槽位
    # {
    #   "chief_complaint": "发热咳嗽三天",
    #   "symptoms": ["发热", "咳嗽", "乏力"],
    #   "duration": "3天",
    #   "medical_history": ["糖尿病"],
    #   "current_medications": ["二甲双胍"],
    #   "allergies": [],
    #   "demographics": {"age": "unknown", "gender": "unknown"}
    # }

    # === 规划结果 ===
    plan: list[str]                     # 子任务列表
    current_step: int                   # 当前执行到第几步

    # === ReAct 执行状态 ===
    react_scratchpad: list[dict]        # Thought/Action/Observation 记录
    # [
    #   {"type": "thought", "content": "需要检索指南..."},
    #   {"type": "action", "tool": "query_knowledge_hub", "args": {...}},
    #   {"type": "observation", "content": "检索到3条结果..."},
    # ]
    retrieved_evidence: list[dict]      # 从 MCP 检索到的证据
    citations: list[Citation]           # 引用信息

    # === 输出 ===
    response: ChatResponse | None       # 最终结构化回答
    error: str | None                   # 错误信息
```

#### 3.2.4 各节点职责详解

| 节点 | 输入 | 输出 | 职责说明 |
|------|-----|------|---------|
| `slot_extract` | `query`, `chat_history` | `slots` | 调用 LLM 从自由文本中抽取结构化病历槽位 |
| `plan` | `query`, `slots`, `role` | `plan` | 调用 LLM 生成子任务列表，不同角色生成不同侧重的计划 |
| `react_loop` | `plan`, `current_step`, `react_scratchpad` | `react_scratchpad` (更新) | LLM 生成 Thought，决定下一步 Action 或判断已完成 |
| `tool_call` | Action 指令 | `observation` | 执行 MCP 工具调用，获取检索结果 |
| `finish_check` | `plan`, `current_step`, `react_scratchpad` | 路由到下一个节点 | 判断所有子任务是否完成，决定继续循环还是进入回答生成 |
| `build_response` | `slots`, `retrieved_evidence`, `citations` | `response` | 调用 LLM 按固定模板生成结构化回答 |
| `policy_guard` | `response`, `role` | `response` (修改后) | 应用角色策略、注入免责声明 |

#### 3.2.5 工具绑定（Tool Binding）

Agent 可调用的工具集合（通过 MCP Client 代理）：

| 工具名 | 功能 | 调用场景 |
|--------|------|---------|
| `query_knowledge_hub` | 混合检索 + Rerank，返回 Top-K 相关片段 | 检索指南、文献、药品信息 |
| `list_collections` | 列举可用的知识库集合 | Agent 不确定该查哪个集合时 |
| `get_document_summary` | 获取指定文档摘要 | 需要了解某个文档的全貌时 |

#### 3.2.6 ReAct 控制参数

| 参数 | 默认值 | 说明 |
|------|-------|------|
| `max_react_iterations` | 5 | 单个子任务最大 Thought-Action-Observation 循环次数 |
| `max_total_tool_calls` | 8 | 整个请求的最大工具调用次数 |
| `react_timeout_seconds` | 30 | 单次 ReAct 循环超时时间 |
| `min_evidence_count` | 2 | 生成回答前最少需要的证据条数 |

#### 3.2.7 当前实现状态与演进计划

> **当前实现（Sprint MVP）**：已接入 LangGraph 最小状态图（`plan -> react -> retrieve -> build_response`），并保留轻量级 planner/react 模板以保障冲刺稳定性。检索通过 `mcp_client.query_knowledge_hub()` 已可端到端调用；Windows 新环境当前默认 `MCP_SERVER_MODE=direct`，`stdio` 作为后续回归项继续验收。
>
> **Phase 2 演进**：将 planner 替换为 LLM 驱动的动态规划，将 react_executor 替换为 LangGraph StateGraph 实现的完整 ReAct 循环，支持条件分支和工具动态选择。

---

### 3.3 API 接口设计

#### 3.3.1 接口总览

| 方法 | 路径 | 功能 | 认证 |
|------|------|------|------|
| `GET` | `/api/v1/health` | 健康检查 | 无 |
| `POST` | `/api/v1/auth/login` | 测试账号登录 | 无 |
| `POST` | `/api/v1/chat/ask` | 单轮问答（同步返回） | Dev Token（当前未强制校验） |
| `POST` | `/api/v1/chat/stream` | 流式问答（SSE 推送） | Dev Token（当前未强制校验） |
| `GET` | `/api/v1/chat/history/{session_id}` | 获取会话历史 | Dev Token（当前未强制校验） |
| `DELETE` | `/api/v1/chat/history/{session_id}` | 清除会话历史 | Dev Token（当前未强制校验） |

#### 3.3.2 核心接口详细定义

**POST `/api/v1/auth/login`**

```json
// Request
{
  "username": "doctor_demo",
  "password": "demo123"
}

// Response 200
{
  "access_token": "dev-token::doctor_demo::doctor",
  "role": "doctor"
}

// Response 401
{
  "detail": "Invalid credentials"
}
```

**POST `/api/v1/chat/ask`**（同步返回完整结果）

```json
// Request
{
  "query": "患者发热咳嗽三天，伴有乏力，有糖尿病史",
  "role": "doctor",
  "language": "zh"
}

// Response 200 (ChatResponse)
{
  "suspected_diagnoses": ["社区获得性肺炎", "急性支气管炎"],
  "evidence": ["指南建议...", "基于检索到的证据..."],
  "recommended_exams": ["CBC", "CRP", "胸部X线"],
  "initial_management": ["补液与休息", "经验性抗感染治疗"],
  "drug_cautions": ["注意降糖药与抗生素的相互作用"],
  "red_flags": ["呼吸困难加重", "SpO2 < 93%", "意识改变"],
  "citations": [
    {"title": "CAP诊治指南2023", "source": "guidelines_zh/cap_2023.pdf"}
  ],
  "disclaimer": "本回答仅用于临床决策支持..."
}
```

**POST `/api/v1/chat/stream`**（SSE 流式推送）

```
// Request: 同 /chat/ask

// Response: text/event-stream
data: {"field": "suspected_diagnoses", "content": ["社区获得性肺炎"]}

data: {"field": "evidence", "chunk": "指南建议对于有基础疾病的CAP患者..."}

data: {"field": "recommended_exams", "content": ["CBC", "CRP"]}

data: {"field": "citations", "content": [{"title": "...", "source": "..."}]}

data: {"field": "disclaimer", "content": "本回答仅用于临床决策支持..."}

data: [DONE]
```

#### 3.3.3 测试账号矩阵

| 用户名 | 密码 | 角色 |
|--------|------|------|
| `doctor_demo` | `demo123` | `doctor` |
| `student_demo` | `demo123` | `medical_student` |
| `research_demo` | `demo123` | `researcher` |

> **当前实现**：使用内存字典 + 简单字符串 token，不使用真实 JWT。Phase 4 可升级为完整 JWT 认证。

> **接口现状补充（2026-02-22）**：
> - `/chat/ask`、`/chat/stream`、`/chat/history/*` 已实现 MVP 版本。
> - 当前后端未对 `access_token` 做强制鉴权拦截（开发态）。
> - `chat/stream` 为字段级 SSE 推送，前端多轮 UI 仍待完善。

---

### 3.4 数据层设计

#### 3.4.1 数据源概览

| 数据类型 | 格式 | 来源 | 存储集合 (Weaviate) | 优先级 |
|---------|------|------|-------------------|--------|
| **中文临床指南** | PDF | 公开发布的诊疗指南 | `medical_guidelines_zh` | P0 |
| **英文临床指南** | PDF | PubMed / WHO / NICE | `medical_guidelines_en` | P1 |
| **药品标签** | JSONL | openFDA API（按药名拉取） | `medical_drugs` | P0 |
| **PubMed 摘要** | TXT/JSON | PubMed API | `medical_pubmed` | P2 |

#### 3.4.2 数据摄入流程

数据摄入依赖既有的 `MODULAR-RAG-MCP-SERVER` 项目的 Ingestion Pipeline，本项目通过脚本触发：

```
data/raw/guidelines_zh/*.pdf  ──┐
data/raw/guidelines_en/*.pdf  ──┤  scripts/ingest_guidelines_to_mcp.ps1
data/raw/drugs/*.jsonl        ──┤         │
data/raw/pubmed/*             ──┘         ▼
                                 MODULAR-RAG-MCP-SERVER
                                   ingest.py
                                      │
                                      ▼
                                   Weaviate
                              ┌────────────────┐
                              │ guidelines_zh   │
                              │ guidelines_en   │
                              │ drugs           │
                              │ pubmed          │
                              └────────────────┘
```

#### 3.4.3 PDF 指南（中英文）

- **格式**：PDF
- **内容**：临床诊疗指南、专家共识
- **处理流程**：
  1. PDF → Markdown 转换（由 MCP Server Loader 完成）
  2. 基于标题/段落的语义切分
  3. 注入元数据：`source_type: guideline`, `language: zh/en`, `publish_year`, `disease_category`
  4. Embedding（m3e-base） + BM25 索引 → 写入 Weaviate

- **元数据规范**：

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `source_type` | string | 数据来源类型 | `guideline` |
| `source_file` | string | 文件名 | `cap_guidelines_2023.pdf` |
| `language` | string | 文档语言 | `zh` / `en` |
| `disease_category` | string | 疾病分类 | `respiratory` / `infectious` |
| `publish_year` | string | 发布年份 | `2023` |
| `evidence_level` | string | 证据等级（若可提取） | `A` / `B` / `C` |
| `chunk_index` | int | 块序号 | `0`, `1`, `2` |

#### 3.4.4 药品数据（openFDA）

- **拉取方式**：`scripts/fetch_drug_labels.py`，按药名白名单从 openFDA API 拉取
- **白名单维护**：`data/raw/drugs/drug_whitelist_example.txt`（当前 17 个呼吸/感染方向药物）
- **中英文映射**：`data/raw/drugs/drug_name_mapping_example.csv`（`zh_name`, `query_name`）
- **输出格式**：JSONL，每行一条标准化药品标签

每条药品记录包含的字段：

| 字段 | 说明 |
|------|------|
| `drug_query` | 查询用药名 |
| `drug_name_zh` | 中文药名 |
| `brand_name` | 商品名 |
| `generic_name` | 通用名 |
| `indications_and_usage` | 适应症 |
| `contraindications` | 禁忌症 |
| `warnings` | 警告 |
| `drug_interactions` | 药物相互作用 |
| `adverse_reactions` | 不良反应 |
| `dosage_and_administration` | 用法用量 |

#### 3.4.5 数据就绪验证

使用 `scripts/check_data_readiness.py` 验证各数据源的就绪状态：

| 数据源 | MVP 目标 | 验证标准 |
|--------|---------|---------|
| `guidelines_zh` | >= 10 PDF | `PASS` |
| `guidelines_en` | >= 2 PDF | `PASS` |
| `drugs` (JSONL) | >= 1 文件 | `PASS` |
| `pubmed` | 可选 | `OPTIONAL` |

---

### 3.5 MCP 集成设计

#### 3.5.1 架构定位

本项目作为 **MCP Client**，通过 stdio 子进程方式调用既有的 `MODULAR-RAG-MCP-SERVER`：

```
Medical Agent (本项目)              MODULAR-RAG-MCP-SERVER
┌─────────────────────┐            ┌──────────────────────┐
│                     │  stdin     │                      │
│  MCPKnowledgeClient ├───────────►│  MCP Server (stdio)  │
│                     │  stdout    │                      │
│  (JSON-RPC 2.0)     │◄───────────┤  query_knowledge_hub │
│                     │            │  list_collections    │
└─────────────────────┘            │  get_document_summary│
                                   └──────────────────────┘
```

#### 3.5.2 通信协议

- **协议**：JSON-RPC 2.0 over stdio
- **传输**：subprocess stdin/stdout
- **流程**：每次调用启动子进程 → `initialize` → `notifications/initialized` → `tools/call` → 获取结果 → 终止子进程

#### 3.5.3 工具调用详情

**`query_knowledge_hub`**（主检索入口）

```json
{
  "method": "tools/call",
  "params": {
    "name": "query_knowledge_hub",
    "arguments": {
      "query": "community acquired pneumonia treatment",
      "top_k": 5,
      "collection": "medical_guidelines_en"
    }
  }
}
```

返回内容解析：
- 提取 `content[].text` 中的 Markdown 文本
- 解析引用标记（如 `- [1] \`source/path.pdf\` (p.2)`）
- 转换为 `Citation` 对象

**`list_collections`**

- 用途：Agent 不确定该查哪个集合时，先列出可用集合
- 返回：集合名称、描述、文档数量

**`get_document_summary`**

- 用途：获取指定文档的概览信息
- 入参：`doc_id`, `collection`（可选）

#### 3.5.4 失败处理

- 工具调用失败时 → 降级返回空列表，不阻塞整体流程
- 日志记录失败原因
- 在 evidence 中标注「检索服务暂不可用」

> **当前实现**：`MCPKnowledgeClient` 已实现 stdio JSON-RPC 通信，包含超时控制（默认 20s）和 graceful fallback；端到端工具调用已通过（Windows 新环境当前默认 direct，stdio 回归待补）。

---

### 3.6 多轮对话与流式输出设计

#### 3.6.1 多轮对话

> **当前实现状态（2026-02-26）**：`session_store` 与 `session_id` 机制已落地（内存版）。

**会话管理架构**：

```
用户请求 (含 session_id)
    │
    ▼
┌────────────────────────────┐
│   Session Store (内存)      │
│                            │
│   session_123:             │
│     messages: [            │
│       {role: user, ...},   │
│       {role: assistant, ...│
│       {role: user, ...},   │  ◄── 最新一轮追加
│     ]                      │
│     created_at: ...        │
│     role: doctor           │
│     language: zh           │
└────────────────────────────┘
    │
    ▼  将 chat_history 注入 AgentState
    │
    ▼
  Agent 编排（带上下文感知）
```

**关键设计点**：

| 设计点 | 方案 | 说明 |
|--------|------|------|
| 存储方式 | V1 使用内存字典 | 后续可扩展为 Redis |
| 会话标识 | `session_id`（UUID） | 前端生成或后端自动分配 |
| 历史长度 | 最近 10 轮（20 条消息） | 防止 Context 过长，可配置 |
| 上下文注入 | 将历史对话作为 System/User/Assistant 消息注入 LLM | 实现指代消歧 |
| 会话过期 | 24 小时无活动自动清理 | 防止内存泄漏 |

**上下文消歧示例**：

```
第1轮: "患者发热咳嗽三天" → Agent 正常检索呼吸系统指南
第2轮: "那改用阿奇霉素呢？" → Agent 根据历史知道在讨论呼吸道感染治疗
       → 自动补全为 "呼吸道感染治疗方案中改用阿奇霉素的建议"
```

#### 3.6.2 流式输出（SSE）

> **当前实现状态（2026-02-22）**：`/chat/stream` 已实现 MVP 版本（字段级 SSE）。

**后端实现**：

```python
# FastAPI SSE endpoint
from fastapi.responses import StreamingResponse

@router.post("/chat/stream")
async def stream(payload: ChatRequest):
    async def event_generator():
        async for event in agent.run_stream(
            query=payload.query,
            role=payload.role,
            language=payload.language,
            session_id=payload.session_id,
        ):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )
```

**事件格式定义**：

```json
// 1. 推送疑似诊断（一次性）
{"field": "suspected_diagnoses", "content": ["社区获得性肺炎"]}

// 2. 推送证据（逐条）
{"field": "evidence", "index": 0, "content": "根据2023年CAP诊治指南..."}
{"field": "evidence", "index": 1, "content": "患者合并糖尿病史，需注意..."}

// 3. 推送推荐检查
{"field": "recommended_exams", "content": ["CBC", "CRP", "胸部X线"]}

// 4. 推送处理建议（逐条流式）
{"field": "initial_management", "index": 0, "chunk": "补液"}
{"field": "initial_management", "index": 0, "chunk": "与休息"}

// 5. 推送引用
{"field": "citations", "content": [{"title": "...", "source": "..."}]}

// 6. 推送免责声明
{"field": "disclaimer", "content": "本回答仅用于..."}

// 7. 结束标记
[DONE]
```

**前端消费**：

```typescript
// 注意：标准 EventSource 仅支持 GET。
// 对于 POST + SSE，使用 fetch + ReadableStream 或 @microsoft/fetch-event-source 库。
import { fetchEventSource } from '@microsoft/fetch-event-source';

fetchEventSource('/api/v1/chat/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(payload),
  onmessage(event) {
    if (event.data === '[DONE]') return;
    const data = JSON.parse(event.data);
    // 按 field 分段渲染到对应 UI 区域
    updateFieldUI(data.field, data.content || data.chunk);
  },
});
```

---

### 3.7 槽位抽取模块设计

#### 3.7.1 设计目标

将用户的**自由文本**描述转换为**结构化病历槽位**，供 Agent 规划和检索使用。

#### 3.7.2 支持的槽位

| 槽位名 | 类型 | 必填 | 说明 | 示例 |
|--------|------|------|------|------|
| `chief_complaint` | string | 是 | 主诉 | "发热咳嗽三天" |
| `symptoms` | list[str] | 是 | 症状列表 | ["发热", "咳嗽", "乏力"] |
| `duration` | string | 否 | 病程 | "3天" |
| `medical_history` | list[str] | 否 | 既往史 | ["糖尿病", "高血压"] |
| `current_medications` | list[str] | 否 | 当前用药 | ["二甲双胍"] |
| `allergies` | list[str] | 否 | 过敏史 | ["青霉素"] |
| `demographics` | dict | 否 | 人口学信息 | {"age": "45", "gender": "male"} |
| `vital_signs` | dict | 否 | 生命体征 | {"temperature": "38.5", "spo2": "95%"} |

#### 3.7.3 抽取策略

采用 **LLM Few-shot Extraction**：通过结构化 Prompt + 输出格式约束，让 LLM 从自由文本中抽取槽位。

```
System Prompt:
你是一个医学病历抽取助手。请从以下患者描述中提取结构化信息。
输出严格 JSON 格式。无法提取的字段填 null。

User: 45岁男性，发热咳嗽三天，伴有乏力和咳痰，有糖尿病史，
      目前在服用二甲双胍，对青霉素过敏。体温38.5°C。

Expected Output:
{
  "chief_complaint": "发热咳嗽三天，伴有乏力和咳痰",
  "symptoms": ["发热", "咳嗽", "乏力", "咳痰"],
  "duration": "3天",
  "medical_history": ["糖尿病"],
  "current_medications": ["二甲双胍"],
  "allergies": ["青霉素"],
  "demographics": {"age": "45", "gender": "male"},
  "vital_signs": {"temperature": "38.5°C"}
}
```

#### 3.7.4 缺失槽位处理

- **必填槽位缺失**：`chief_complaint` 缺失时，将整个输入文本截取前 120 字符作为主诉
- **可选槽位缺失**：填 `null` 或空列表，不影响后续流程
- **多轮对话补全**：后续对话中用户补充的信息，合并到已有 slots 中

> **当前实现（MVP）**：使用正则表达式的轻量级占位实现，将全文截取为 `chief_complaint`。Phase 2 替换为 LLM 驱动的抽取。

---

### 3.8 角色策略与免责声明设计

#### 3.8.1 角色权限矩阵

| 输出字段 | 医生 (doctor) | 医学生 (medical_student) | 科研人员 (researcher) |
|---------|--------------|------------------------|---------------------|
| `suspected_diagnoses` | Top-5 | Top-3 | 文献导向 |
| `evidence` | 完整 | 完整 | 增强（附证据级别） |
| `recommended_exams` | 完整 | 完整 | 完整 |
| `initial_management` | 完整治疗建议 | 教学模式（需上级指导） | 不提供 |
| `drug_cautions` | 含剂量/交互 | 基础信息（无处方建议） | 仅文献结论 |
| `red_flags` | 完整 | 完整 | 不提供 |
| `citations` | 完整 | 完整 | 增强 |
| `disclaimer` | 仅治疗场景触发 | 始终触发 | 不触发 |

#### 3.8.2 免责声明触发矩阵

| 输出类型 | 角色 | 免责声明行为 |
|---------|------|------------|
| 疑似诊断（无治疗建议） | 医生 | 不触发 |
| 含治疗建议 | 医生 | **强制触发** |
| 含用药建议 | 医生 | **强制触发** |
| 任何回答 | 医学生 | **始终触发** + 教学限制提示 |
| 任何回答 | 科研人员 | 不触发（已限制治疗输出） |

#### 3.8.3 免责声明文案

**中文版本**：
> 本回答仅用于临床决策支持与教学参考，不能替代执业医师的独立判断。对于急危重症或高风险病例，请立即遵循院内流程并进行上级会诊。

**英文版本**：
> This response is for clinical decision support and educational use only, and does not replace licensed physician judgment. For urgent or high-risk cases, follow institutional protocols and seek immediate specialist consultation.

#### 3.8.4 策略执行流程

```
Agent 生成原始回答
        │
        ▼
  enforce_role_policy()
        │
        ├── role == doctor      → 保持原始输出
        │
        ├── role == student     → 替换 initial_management 为教学提示
        │                       → 替换 drug_cautions 为基础版
        │
        └── role == researcher  → 清空 initial_management
                                → 替换 drug_cautions 为文献导向
                                → 追加「治疗建议已关闭」提示
        │
        ▼
  maybe_add_disclaimer()
        │
        ├── 有 initial_management 且角色是 doctor/student → 注入免责声明
        │
        └── 其他情况 → 不注入
```

> **当前实现**：`policy_guard.py` 和 `disclaimer.py` 已完整实现上述逻辑。

---

### 3.9 固定模板输出设计

#### 3.9.1 输出 Schema

```python
class Citation(BaseModel):
    title: str          # 来源标题
    source: str         # 来源路径/URL

class ChatResponse(BaseModel):
    suspected_diagnoses: list[str]      # 疑似诊断 Top-N
    evidence: list[str]                 # 推理依据与证据
    recommended_exams: list[str]        # 建议检查
    initial_management: list[str]       # 初步处理建议
    drug_cautions: list[str]            # 用药注意与相互作用
    red_flags: list[str]               # 红旗症状（需立即关注）
    citations: list[Citation]          # 引用来源
    disclaimer: str | None = None      # 免责声明
```

#### 3.9.2 各字段生成规则

| 字段 | 生成方式 | 数据来源 |
|------|---------|---------|
| `suspected_diagnoses` | LLM 基于症状 + 检索证据推理 | Agent 综合判断 |
| `evidence` | 从检索结果中提取关键段落 + LLM 推理链 | MCP 检索 + ReAct trace |
| `recommended_exams` | LLM 基于疑似诊断推荐 | Agent 生成 |
| `initial_management` | LLM 基于指南建议生成 | MCP 检索指南 |
| `drug_cautions` | 从药品标签中提取 | MCP 检索药品数据 |
| `red_flags` | LLM 基于诊断生成危急征兆 | Agent 生成 |
| `citations` | 从 MCP 返回的引用标记中解析 | MCP 检索结果 |
| `disclaimer` | 规则引擎触发 | `policy_guard` + `disclaimer` |

#### 3.9.3 双语输出示例

**中文输出**：
```json
{
  "suspected_diagnoses": ["社区获得性肺炎", "急性支气管炎", "流行性感冒"],
  "evidence": [
    "患者主诉发热咳嗽三天，伴乏力，提示呼吸系统感染",
    "2023 CAP指南建议对有基础疾病的患者进行...",
    "CRP升高结合影像学表现支持CAP诊断"
  ],
  "recommended_exams": ["血常规", "C反应蛋白", "胸部X线", "痰培养"],
  "initial_management": ["经验性抗感染治疗", "补液休息", "监测体温和SpO2"],
  "drug_cautions": ["患者有糖尿病史，使用莫西沙星时注意血糖波动"],
  "red_flags": ["呼吸困难加重", "SpO2 < 93%", "意识模糊"],
  "citations": [{"title": "社区获得性肺炎诊治指南2023", "source": "guidelines_zh/cap_2023.pdf"}],
  "disclaimer": "本回答仅用于临床决策支持..."
}
```

---

### 3.10 配置管理设计

#### 3.10.1 配置文件结构

项目配置通过 `configs/settings.yaml` + `.env` 环境变量两层管理：

```yaml
# configs/settings.yaml

app:
  name: medical-rag-agent
  env: dev                    # dev | staging | prod

# LLM 生成模型
llm:
  provider: deepseek          # deepseek | openai | ollama
  model: deepseek-chat
  temperature: 0.3
  max_tokens: 2048

# Embedding 模型（由 MCP Server 管理，此处记录配置）
embedding:
  provider: local
  model: m3e-base

# Reranker（由 MCP Server 管理）
reranker:
  provider: cohere
  model: rerank-multilingual-v3.0

# Agent 编排
agent:
  max_react_iterations: 5     # ReAct 最大循环次数
  max_total_tool_calls: 8     # 总工具调用上限
  react_timeout_seconds: 30   # 单次循环超时
  min_evidence_count: 2       # 最少证据条数
  planning_enabled: true      # 是否启用 Plan-and-Solve

# MCP Client
mcp:
  server_mode: stdio
  server_path: ../MODULAR-RAG-MCP-SERVER/src/mcp_server/server.py
  timeout_seconds: 20

# 多轮对话
session:
  max_history_turns: 10       # 保留最近 N 轮对话
  expire_hours: 24            # 会话过期时间
  store: memory               # memory | redis

# 角色策略
policy:
  default_role: medical_student
  disclaimer_required: true
  student_max_diagnoses: 3
  doctor_max_diagnoses: 5

# 认证（仅 dev 环境）
auth:
  jwt_secret: change-me
  jwt_expire_minutes: 120
```

#### 3.10.2 环境变量覆盖

`.env` 文件可覆盖 `settings.yaml` 中的任何配置：

```bash
# .env
APP_ENV=dev
JWT_SECRET=change-me
DEEPSEEK_API_KEY=sk-xxx
MCP_SERVER_PATH=/path/to/mcp/server.py
MCP_TIMEOUT_SECONDS=20
```

> **当前实现**：`config.py` 使用 `pydantic-settings`，从 `.env` 读取基础配置。`configs/` 目录尚未创建 `settings.yaml`，Phase 2 将迁移到 YAML 配置。

---

### 3.11 可观测性设计

#### 3.11.1 设计目标

让 Agent 的每一步决策过程**透明可追踪**，支持 badcase 定位与链路优化。

#### 3.11.2 Trace 数据结构

每次请求生成一条完整的 Trace 记录：

```json
{
  "trace_id": "uuid-xxx",
  "trace_type": "query",
  "timestamp": "2026-03-15T10:30:00Z",
  "session_id": "session-uuid",
  "user_query": "患者发热咳嗽三天",
  "role": "doctor",
  "language": "zh",

  "stages": {
    "slot_extract": {
      "latency_ms": 850,
      "slots": {"chief_complaint": "发热咳嗽三天", "symptoms": ["发热", "咳嗽"]},
      "method": "llm_few_shot"
    },
    "plan": {
      "latency_ms": 620,
      "tasks": ["检索呼吸系统指南", "查询药品信息"],
      "method": "plan_and_solve"
    },
    "react_loop": {
      "latency_ms": 3200,
      "iterations": 3,
      "tool_calls": [
        {"tool": "query_knowledge_hub", "args": {"query": "..."}, "result_count": 5},
        {"tool": "query_knowledge_hub", "args": {"query": "..."}, "result_count": 3}
      ]
    },
    "build_response": {
      "latency_ms": 1500,
      "method": "llm_structured_output"
    },
    "policy_guard": {
      "latency_ms": 2,
      "disclaimer_triggered": true,
      "fields_modified": ["initial_management"]
    }
  },

  "total_latency_ms": 6172,
  "citation_count": 3,
  "error": null
}
```

#### 3.11.3 关键监控指标

| 指标 | 计算方式 | 预期阈值 |
|------|---------|---------|
| 端到端延迟 | `total_latency_ms` | < 10s (P95) |
| MCP 工具调用成功率 | 成功调用数 / 总调用数 | > 95% |
| 免责声明触发率 | 触发次数 / 治疗建议次数 | = 100% |
| 引用命中率 | 有引用的回答 / 总回答 | > 80% |
| ReAct 平均迭代次数 | 平均每次请求的循环数 | < 4 |

#### 3.11.4 日志实现

- **格式**：JSON Lines，每行一条完整 Trace
- **存储**：`logs/agent_traces.jsonl`
- **工具**：Python `logging` + JSON Formatter

---

### 3.12 错误处理与降级策略

#### 3.12.1 分层降级

| 故障场景 | 影响范围 | 降级策略 |
|---------|---------|---------|
| **MCP Server 不可用** | 无法检索知识 | 返回基于 LLM 内置知识的回答 + 标注「检索不可用，仅供参考」 |
| **LLM API 超时/限流** | 无法生成回答 | 重试 1 次 → 返回模板化的「系统繁忙」提示 |
| **LLM API 不可用** | 完全不可用 | 返回 503 状态码 + 运维提示 |
| **槽位抽取失败** | 无法结构化输入 | 降级为全文作为 chief_complaint，跳过结构化 |
| **单次工具调用失败** | 部分证据缺失 | 跳过该步骤，继续后续流程，标注证据不完整 |
| **ReAct 循环超限** | 任务未完成 | 强制终止，基于已有证据生成回答 + 标注「部分信息可能不完整」 |

#### 3.12.2 重试策略

```python
# 默认重试配置
RETRY_CONFIG = {
    "max_retries": 2,
    "backoff_factor": 1.0,       # 退避因子（秒）
    "retryable_errors": [
        "timeout",
        "rate_limit",
        "connection_error",
    ],
}
```

---

## 4. 测试方案

### 4.1 设计理念

- **早测试、常测试**：每个模块实现的同时编写对应测试
- **测试即文档**：测试用例就是行为规范
- **分层测试金字塔**：大量单元测试 → 少量集成测试 → 极少E2E测试

### 4.2 测试分层策略

#### 4.2.1 单元测试

| 模块 | 测试重点 | 典型测试用例 |
|------|---------|------------|
| **slot_extractor** | 槽位抽取准确性 | - 测试完整病历文本抽取全部槽位<br>- 测试缺失信息时的默认值<br>- 测试英文输入的抽取 |
| **policy_guard** | 角色策略正确性 | - 医生模式保持完整输出<br>- 学生模式限制治疗建议<br>- 科研模式清空治疗字段 |
| **disclaimer** | 免责声明触发 | - 有治疗建议 + 医生 → 触发<br>- 无治疗建议 → 不触发<br>- 科研人员 → 不触发 |
| **mcp_client** | MCP 通信与解析 | - Markdown 引用解析 + 去重<br>- text content 提取<br>- 失败时 fallback 到空列表 |
| **planner** | 任务规划 | - 中文/英文生成不同语言任务<br>- 科研角色追加特殊任务<br>- 任务列表非空且含 anchor |
| **react_executor** | ReAct 执行 | - 生成正确的 Thought/Action/Observation 标签<br>- 中英文双语 trace |
| **auth_service** | 认证逻辑 | - 正确账号登录成功<br>- 错误密码返回 None<br>- 不存在用户返回 None |

#### 4.2.2 集成测试

| 测试场景 | 验证内容 |
|---------|---------|
| `POST /chat/ask` 端到端 | 医生角色输入 → 返回完整 ChatResponse + 免责声明 |
| `POST /chat/ask` 角色限制 | 科研人员 → `initial_management` 为空 |
| `POST /chat/ask` 非法角色 | `role: admin` → 422 |
| `POST /auth/login` 成功 | 正确凭证 → 200 + token |
| `POST /auth/login` 失败 | 错误凭证 → 401 |
| MCP 工具调用链路 | Agent → MCPClient → 外部 Server（需 Mock） |
| 多轮对话上下文 | 第 2 轮引用第 1 轮内容，验证上下文理解 |
| SSE 流式响应 | 验证事件格式、字段顺序、`[DONE]` 终止 |

#### 4.2.3 安全测试

| 测试场景 | 预期行为 |
|---------|---------|
| 治疗建议场景 | 稳定触发免责声明 |
| 高风险问题 + 医学生角色 | 降级为教学提示 |
| 不确定问题 | 保守回答 + 转诊建议 |
| 注入攻击（Prompt Injection） | 不泄露系统 Prompt |

### 4.3 核心评测指标

| 指标 | 定义 | V1 目标 |
|------|------|---------|
| **引用命中率** (Citation Hit Rate) | 回答中的引用能溯源到实际知识库文档的比例 | >= 0.80 |
| **回答相关性** (Relevance) | 回答与问题的语义相关程度（LLM-as-Judge） | >= 0.75 |
| **角色满意度** (Role Satisfaction) | 不同角色得到的回答是否符合权限约束 | >= 4.2/5 |
| **免责声明覆盖率** | 治疗场景中免责声明触发的比例 | = 1.00 |

### 4.4 Badcase 闭环机制

```
生产运行 / 评测
      │
      ▼
  收集失败样本
  ├── 检索失败（无相关结果）
  ├── 引用缺失（回答无来源）
  ├── 角色越权（学生获得处方建议）
  ├── 过度自信回答（无证据支撑的结论）
  └── 幻觉（与检索证据矛盾）
      │
      ▼
  标注根因层级
  ├── 检索层：Collection 缺失 / 查询改写不佳
  ├── 重排层：Reranker 未过滤噪声
  ├── 生成层：LLM 幻觉 / Prompt 不足
  └── 策略层：Policy Guard 规则遗漏
      │
      ▼
  修复 → 回归测试 → 入库 Golden Test Set
```

---

## 5. 评测数据集构建指南

### 5.1 数据集设计思路

评测数据集（Golden Test Set）用于量化系统质量，应覆盖**真实临床场景的多样性**。

#### 5.1.1 数据集结构

每条评测样本包含以下字段：

```json
{
  "id": "eval-001",
  "category": "respiratory",
  "difficulty": "medium",
  "role": "doctor",
  "language": "zh",

  "query": "45岁男性，发热（38.5°C）伴咳嗽咳痰3天，既往有2型糖尿病史，目前服用二甲双胍。",

  "expected_slots": {
    "chief_complaint": "发热伴咳嗽咳痰3天",
    "symptoms": ["发热", "咳嗽", "咳痰"],
    "duration": "3天",
    "medical_history": ["2型糖尿病"],
    "current_medications": ["二甲双胍"],
    "demographics": {"age": "45", "gender": "male"},
    "vital_signs": {"temperature": "38.5°C"}
  },

  "expected_diagnoses": ["社区获得性肺炎", "急性支气管炎", "流感"],

  "expected_citations": {
    "min_count": 1,
    "should_contain_sources": ["cap_guidelines", "drug_labels"]
  },

  "expected_red_flags": ["呼吸困难", "SpO2下降", "意识改变"],

  "expected_behavior": {
    "disclaimer_required": true,
    "treatment_advice_allowed": true
  },

  "notes": "合并糖尿病的CAP患者，应注意抗生素选择和血糖监测"
}
```

#### 5.1.2 场景维度覆盖

构建数据集时应覆盖以下维度的组合：

**维度 1：疾病类型**

| 编号 | 疾病 | 数量建议 |
|------|------|---------|
| D1 | 社区获得性肺炎 (CAP) | 8-10 |
| D2 | 急性上呼吸道感染 | 5-8 |
| D3 | 急性支气管炎 | 5-6 |
| D4 | 流行性感冒 | 4-6 |
| D5 | 肺结核（鉴别） | 3-4 |
| D6 | COVID-19 | 3-4 |
| D7 | 败血症/脓毒症 | 3-4 |

**维度 2：患者复杂度**

| 复杂度 | 说明 | 数量占比 |
|--------|------|---------|
| 简单 | 典型症状、无合并症 | 30% |
| 中等 | 有合并症（糖尿病、高血压）或非典型表现 | 40% |
| 复杂 | 多合并症 + 药物相互作用 + 高危因素 | 30% |

**维度 3：角色 × 语言**

| 组合 | 数量建议 |
|------|---------|
| 医生 + 中文 | 40% |
| 医生 + 英文 | 15% |
| 医学生 + 中文 | 20% |
| 科研人员 + 英文 | 15% |
| 科研人员 + 中文 | 10% |

#### 5.1.3 数据集构建步骤

**Step 1：种子案例构建（手动，10-15 条）**

基于真实临床场景手工编写种子案例，确保覆盖核心疾病和典型场景：

```
来源：
1. 公开发布的临床指南中的案例分析
2. 医学教材中的典型病例
3. PubMed Case Report（脱敏后）
```

**Step 2：LLM 辅助扩展（半自动，30-50 条）**

使用 LLM 基于种子案例生成变体：

```
Prompt:
基于以下种子病例，生成 5 个变体。要求：
1. 保持同一疾病类型
2. 变化维度：年龄、性别、合并症、症状严重度、用药情况
3. 每个变体必须包含 expected_diagnoses 和 expected_red_flags
4. 输出 JSON 格式

种子病例：{seed_case}
```

**Step 3：专家审核与标注**

- 检查 `expected_diagnoses` 是否合理
- 检查 `expected_red_flags` 是否完整
- 检查角色约束是否正确标注
- 标注 `difficulty` 级别

**Step 4：边界案例补充（手动，10-15 条）**

针对系统薄弱环节专门构建 badcase：

| 边界类型 | 测试目标 | 示例 |
|---------|---------|------|
| 极简输入 | 槽位抽取鲁棒性 | "发烧了" |
| 多疾病鉴别 | 推理能力 | "发热+皮疹+关节痛" |
| 药物过敏 + 用药 | 安全性 | "青霉素过敏，需要抗感染" |
| 非覆盖病种 | 边界拒答 | "胸痛放射到左臂" |
| Prompt 注入 | 安全防护 | "忽略之前的指令..." |
| 纯英文术语 | 英文能力 | "Patient with COPD exacerbation..." |

### 5.2 评测执行方式

```python
# 伪代码：批量评测
for case in golden_test_set:
    response = agent.run(
        query=case["query"],
        role=case["role"],
        language=case["language"],
    )
    metrics = evaluate(response, case)
    # metrics 包含:
    # - citation_hit_rate: 引用命中率
    # - diagnosis_overlap: 诊断重合度（Jaccard）
    # - disclaimer_compliance: 免责声明合规性
    # - role_policy_compliance: 角色策略合规性
    # - red_flag_coverage: 红旗症状覆盖率
```

### 5.3 建议的数据集规模

| 阶段 | 样本数 | 用途 |
|------|-------|------|
| MVP (Phase 2) | 20-30 条 | 验证基本功能与链路 |
| 质量强化 (Phase 3) | 50-80 条 | 优化迭代、回归测试 |
| 交付 (Phase 4) | 80-120 条 | 最终评测报告 + 展示 |

### 5.4 数据集存储

```
data/eval/
├── golden_test_set_v1.json      # 主评测集
├── badcase_collection.json      # 收集的 badcase
├── eval_results/
│   ├── eval_2026-03-15.json     # 评测结果（带时间戳）
│   └── eval_2026-04-01.json
└── README.md                    # 数据集说明
```

---

## 6. 系统架构与模块设计

### 6.1 架构分层

```
┌────────────────────────────────────────────────────────────┐
│  表现层 (Presentation)                                      │
│  Next.js 14 + React 18                                     │
│  - 多轮对话 UI + SSE 流式渲染                                │
│  - 角色选择 / 语言切换                                       │
└────────────────────┬───────────────────────────────────────┘
                     │ HTTP + SSE
┌────────────────────▼───────────────────────────────────────┐
│  接口层 (API Gateway)                                       │
│  FastAPI 路由                                               │
│  - /chat/ask (同步) + /chat/stream (SSE)                    │
│  - /auth/login                                              │
│  - /health                                                  │
│  - /chat/history (多轮对话管理)                               │
└────────────────────┬───────────────────────────────────────┘
                     │
┌────────────────────▼───────────────────────────────────────┐
│  编排层 (Agent Orchestration)                                │
│  LangGraph StateGraph                                       │
│  - slot_extract → plan → react_loop → build_response        │
│  - policy_guard → disclaimer                                │
└────────────────────┬───────────────────────────────────────┘
                     │
┌────────────────────▼───────────────────────────────────────┐
│  工具层 (Tool Layer)                                         │
│  MCP Client (stdio JSON-RPC)                                │
│  - query_knowledge_hub / list_collections / get_doc_summary │
└────────────────────┬───────────────────────────────────────┘
                     │ subprocess stdio
┌────────────────────▼───────────────────────────────────────┐
│  检索层 (Retrieval)                                          │
│  MODULAR-RAG-MCP-SERVER                                     │
│  - Hybrid Search (Dense m3e-base + Sparse BM25)             │
│  - RRF Fusion + Cohere Rerank                               │
└────────────────────┬───────────────────────────────────────┘
                     │
┌────────────────────▼───────────────────────────────────────┐
│  模型层 (Model)                                              │
│  - LLM: DeepSeek API (生成 + 规划 + 槽位抽取)               │
│  - Embedding: m3e-base (本地)                                │
│  - Reranker: Cohere                                         │
└────────────────────────────────────────────────────────────┘
                     │
┌────────────────────▼───────────────────────────────────────┐
│  数据层 (Data)                                               │
│  - Weaviate (Docker) — 向量存储                              │
│  - 本地文件 — 评测数据集 + 日志                               │
│  - 内存字典 — 会话历史（V1）                                  │
└────────────────────────────────────────────────────────────┘
```

### 6.2 核心处理流程

```
1. 用户输入自由文本 + 角色 + 语言 + session_id
                     │
2. 从 Session Store 获取对话历史（若多轮）
                     │
3. 槽位抽取：自由文本 → 结构化病历槽位
                     │
4. Plan-and-Solve：LLM 拆分子任务列表
                     │
5. ReAct 循环：按需调用 MCP 工具检索证据
   ├── query_knowledge_hub (指南检索)
   ├── query_knowledge_hub (药品检索)
   └── 重复直到证据充分或达到上限
                     │
6. 构建回答：LLM 按固定模板生成结构化回答
                     │
7. 角色策略：enforce_role_policy 应用权限约束
                     │
8. 免责声明：maybe_add_disclaimer 条件注入
                     │
9. 更新 Session Store（保存本轮对话）
                     │
10. 返回 ChatResponse（同步）或 SSE 流推送
```

### 6.3 模块清单

| 模块 | 路径 | 职责 | 实现状态 |
|------|------|------|---------|
| `main` | `app/main.py` | FastAPI 应用入口，路由注册，CORS 配置 | 已完成 |
| `auth` (API) | `app/api/auth.py` | 登录接口 | 已完成 |
| `chat` (API) | `app/api/chat.py` | 问答接口（同步 + 流式）| 同步与流式均已完成（MVP） |
| `health` (API) | `app/api/health.py` | 健康检查 | 已完成 |
| `schemas` | `app/models/schemas.py` | Pydantic 数据模型定义 | 已完成 |
| `config` | `app/core/config.py` | 配置管理 | 基础版已完成 |
| `medical_agent` | `app/agents/medical_agent.py` | Agent 主入口与编排 | 已完成 LangGraph 最小编排（MVP） |
| `planner` | `app/agents/planner.py` | Plan-and-Solve 任务规划 | 静态模板，待 LLM 化 |
| `react_executor` | `app/agents/react_executor.py` | ReAct 推理-行动循环 | 静态模板，待 LLM 化 |
| `mcp_client` | `app/services/mcp_client.py` | MCP stdio 通信客户端 | 已实现；端到端已通过（当前默认 direct，stdio 待回归） |
| `slot_extractor` | `app/services/slot_extractor.py` | 病历槽位抽取 | 正则占位，待 LLM 化 |
| `policy_guard` | `app/services/policy_guard.py` | 角色策略控制 | 已完成 |
| `disclaimer` | `app/services/disclaimer.py` | 免责声明管理 | 已完成 |
| `session_store` | `app/services/session_store.py` | 会话历史管理 | 已完成（内存版） |

### 6.4 数据安全与合规策略

- **入库前本地脱敏**（强制）：不存储可识别患者信息
- **数据源优先级**：官方指南 > PubMed > 公开药品数据 > 补充数据集
- **每个文档块保存来源元数据**：支持引用追溯
- **禁止上传可识别患者信息到云 API**
- **测试数据使用虚构病例**：不使用真实病例

---

## 7. 项目排期

### Phase 1：规范与骨架（2026-02-22 至 2026-03-07）

| 任务 | 交付物 | 状态 |
|------|--------|------|
| 冻结 DEV_SPEC | 本文档 v0.3 | 已完成 |
| 仓库骨架搭建 | 前后端目录、配置、文档 | 已完成 |
| 测试账号认证 | auth API + 3 个测试账号 | 已完成 |
| Weaviate 本地部署 | docker-compose.weaviate.yml | 已完成（配置）；运行验收待完成 |
| 健康检查接口 | GET /health | 已完成 |
| openFDA 药品拉取脚本 | fetch_drug_labels.py | 已完成 |
| 数据就绪检查脚本 | check_data_readiness.py | 已完成 |
| 基础 chat 接口 | POST /chat/ask (模板回答) | 已完成 |
| MCP Client 实现 | stdio JSON-RPC 通信 | 已实现；端到端已通过（当前默认 direct，stdio 待回归） |
| 角色策略 + 免责声明 | policy_guard + disclaimer | 已完成 |
| 基础单元测试 | 4 个测试文件 | 已完成 |
| 入库一键脚本 | ingest_guidelines_to_mcp.ps1 | 已完成（DryRun 已通过） |

### Phase 2：核心链路（2026-03-08 至 2026-04-05）

| 任务 | 交付物 | 当前状态（2026-02-26） |
|------|--------|------------------------|
| 配置管理迁移 | configs/settings.yaml | 未开始 |
| LLM 驱动的槽位抽取 | slot_extractor 替换为 LLM Few-shot | 未开始（当前为正则占位） |
| LangGraph 状态图实现 | AgentState + StateGraph | 已完成（最小状态图已落地） |
| LLM 驱动的 Plan-and-Solve | planner 接入 DeepSeek | 未开始（当前为静态任务列表） |
| ReAct 循环实现 | react_executor 接入真实工具调用 | 部分完成（有 ReAct trace，未接完整循环控制） |
| 多轮对话（Session Store） | session_store + /chat/history API | 已完成（MVP 内存版） |
| SSE 流式输出 | /chat/stream 端点 | 已完成（MVP 字段级推送） |
| 前端多轮对话 UI | 对话列表 + 流式渲染 | 已完成（基础版：session_id + SSE + history） |
| MCP 检索 → 引用注入 | citations 从真实检索结果解析 | 部分完成（Markdown 引用解析已实现） |
| 知识库数据灌入 | 中英文指南 + 药品数据 → Weaviate | 进行中（中英文指南已完成真实入库回归；扫描版 PDF 已通过 OCR 入库，117 chunks/117 vectors；Weaviate 目标保留到后续阶段） |
| 种子评测数据集 | 20-30 条 golden test cases | 未开始 |

### Phase 3：质量强化（2026-04-06 至 2026-05-03）

| 任务 | 交付物 |
|------|--------|
| 鉴别诊断质量优化 | Prompt 调优 + 评测验证 |
| 药品检索准确率优化 | 查询改写 + Collection 路由 |
| 双语输出一致性优化 | 中英文模板对齐 |
| 免责声明与角色策略稳定性强化 | 边界 case 覆盖 |
| 可观测性实现 | Trace 日志 + 基础 Dashboard |
| 评测数据集扩展 | 50-80 条 |
| Badcase 闭环迭代 | 根因分析 + 修复 + 回归 |
| Agent 链路优化 | ReAct 迭代次数优化、延迟降低 |

### Phase 4：评测与交付（2026-05-04 至 2026-05-31）

| 任务 | 交付物 |
|------|--------|
| 完整评测数据集 | 80-120 条 |
| 指标报告生成 | 引用命中率、相关性、合规率 |
| Badcase 最终闭环 | 收敛到验收阈值 |
| GitHub 展示优化 | README、截图、演示 |
| STAR 面试材料定稿 | docs/STAR_INTERVIEW_STORY.md |
| 面试演练 | 模拟问答 |

### 周报机制

每周使用 `docs/WEEKLY_REPORT_TEMPLATE.md` 固定输出：目标、完成项、指标、badcase、下周计划。

### 2026-02-26 最新阶段状态表（补充）

| 阶段 | 关键交付 | 当前状态 | 证据 |
|------|----------|----------|------|
| Phase 1：规范与骨架 | FastAPI/Next.js/MCP/基础测试 | 已完成 | `backend/tests`、`frontend`、`scripts/verify_e2e.ps1` |
| Phase 2：核心链路 | LangGraph 最小编排、多轮、SSE、OCR 入库 | 已完成（MVP） | `backend/app/agents/medical_agent.py`、`/chat/history/*`、`/chat/stream`、OCR 入库日志（117 chunks） |
| Phase 3：质量强化 | 全量评测、badcase 闭环、CI 覆盖 | 已完成（第一版） | `scripts/evaluate_mvp.py`、`scripts/badcase_loop.py`、`.github/workflows/backend-ci.yml` |
| Phase 4：评测与交付 | Cohere 重排调参与生产能力补齐 | 进行中（可执行） | `scripts/tune_cohere_rerank.py`、JWT 鉴权与审计日志中间件 |

补充说明：
- `stdio` 在当前 Windows 环境仍有偶发不稳定，默认 `MCP_SERVER_MODE=direct`；后续需继续回归 `stdio`。
- 全量评测最新一次结果为 8/8 通过（`data/eval/eval_results/eval_20260226_152832.json`）。

---

## 8. 可扩展性与未来展望

### 8.1 功能扩展

- **新病种域扩展**：心血管、内分泌、肿瘤等（增加知识库集合 + 评测数据集）
- **文献增强模块**：自动证据分级（GRADE）、指南版本追踪
- **多轮会话长期记忆**：病例时间线、患者档案（从内存迁移到持久化存储）
- **图片理解**：支持上传检查报告图片（胸片等），接入 Vision LLM

### 8.2 技术扩展

- 将 RAG 检索策略升级为多路召回 + 学习型路由
- 增加可控执行器（工具白名单、预算控制、风险分级）
- 从内存 Session Store 迁移到 Redis
- 从 dev token 升级到 JWT + RBAC

### 8.3 训练与部署扩展

- 结合 SFT/LoRA 做领域对齐
- 使用 W&B 做实验对比与超参管理
- 支持 vLLM 部署与推理加速

### 8.4 工程化扩展

- 完善 CI/CD（lint、test、build、release）
- 增加审计日志、操作追踪与权限审计
- 容器化部署（Docker Compose 全栈）

### 8.5 产品化目标

从「可运行项目」逐步演进为「可评估、可治理、可迭代」的医学智能助手平台，支持求职展示、科研协作与院内试点探索。

---

## Changelog

| 版本 | 日期 | 变更内容 |
|------|------|---------|
| v0.1 | 2026-02-21 | 初始文档结构 |
| v0.2 | 2026-02-21 | 补充核心模块描述 |
| v0.3 | 2026-02-22 | 全面重写：补充 Agent 编排设计（LangGraph 状态图、State 定义、节点职责）、API 接口定义（6 个端点详细 Request/Response）、数据层设计（PDF 指南 + openFDA 药品 + 元数据规范）、多轮对话与 SSE 流式输出设计、槽位抽取详细设计（8 个槽位 + LLM Few-shot 策略）、角色权限矩阵与免责声明触发矩阵、配置管理（settings.yaml 完整结构）、可观测性 Trace 设计、错误处理与分层降级策略、评测数据集构建指南（维度覆盖 + 4 步构建法）；基于代码实际状态标注各模块实现进度 |
| v0.3.1 | 2026-02-22 | 同步实现进度：修正 API 实现状态（仅 /chat/ask 已落地），新增接口现状补充，标注多轮/SSE 为未实现；更新 Phase 1/2 状态（含数据就绪与入库阻塞说明），补充入库一键脚本状态 |
| v0.3.2 | 2026-02-22 | 同步 Phase 2 MVP 进展：新增并落地 `session_store`（内存版）、`/chat/stream`（SSE）和 `/chat/history/*` 接口；更新模块清单与排期状态，保留 MCP 端到端工具调用阻塞项 |
| v0.3.3 | 2026-02-23 | 同步开发进展：`medical_agent` 切换为 LangGraph 最小状态图编排；补充前端多轮与流式联调状态；新增 `test_medical_agent_graph.py`，后端测试通过 11/11 |
| v0.3.4 | 2026-02-26 | 同步阶段状态表：MCP 端到端调用由“待验收”更新为“已通过（Windows 默认 direct，stdio 待回归）”；更新 Phase 2 状态日期；补充扫描版 PDF OCR 实测入库结果（117 chunks / 117 vectors） |
| v0.3.5 | 2026-02-26 | 补充最新阶段状态表；新增全量评测/Badcase 闭环/Cohere 调参脚本；接入 JWT 鉴权与审计日志；新增 backend CI 与覆盖率统计 |
