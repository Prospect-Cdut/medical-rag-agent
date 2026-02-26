# SPRINT_DAILY_LOG（7天冲刺）

## Day 1（2026-02-22）
- 今日目标：
- 完成事项：
- 阻塞问题：
- 风险：
- 明日计划：
- 证据链接：

## Day 2（2026-02-23）
- 今日目标：
- 完成事项：
- 阻塞问题：
- 风险：
- 明日计划：
- 证据链接：

## Day 3（2026-02-24）
- 今日目标：
- 完成事项：
- 阻塞问题：
- 风险：
- 明日计划：
- 证据链接：

## Day 4（2026-02-25）
- 今日目标：打通 MCP 检索与知识库入库链路，定位 Windows 新环境问题。
- 完成事项：
  - 重建 `medical-rag-agent/backend/.venv` 与 `MODULAR-RAG-MCP-SERVER/.venv`。
  - MCP Client 增加 `MCP_SERVER_MODE=direct`，并保留 stdio 失败后的 direct fallback。
  - 完成中英文指南批量入库，修复依赖缺失（`mcp`、`markitdown[pdf]`、`openai` 等）。
  - 扫描版 PDF 接入 OCR fallback（RapidOCR + pypdfium2）。
- 阻塞问题：Windows 下 stdio 子进程/管道偶发不稳定，当前先采用 direct 模式规避。
- 风险：OCR 文档处理耗时较长，若误判为卡死容易被人工中断。
- 明日计划：做单文件端到端回归（扫描 PDF -> 分块 -> embedding -> Chroma/BM25）。
- 证据链接：本地命令日志（ingest 与依赖安装记录）。

## Day 5（2026-02-26）
- 今日目标：验证扫描版指南真实入库，并稳定 embedding 请求行为。
- 完成事项：
  - `临床诊疗指南-呼吸.pdf` 端到端导入成功：
    - OCR 提取文本约 `84856 chars`
    - 切分 `117 chunks`
    - Dense embedding `117 vectors (dim=4096)`
    - Chroma 入库 `117 vectors`，BM25 索引 `117 documents`
  - embedding 层新增可配置稳定参数：`request_timeout_seconds`、`max_retries`、`retry_backoff_seconds`。
- 阻塞问题：PyMuPDF 未安装，图像抽取被跳过（不影响文本 OCR 与入库主流程）。
- 风险：多次 `--force` 导入在文档变更时可能产生版本叠加，需要后续清理策略。
- 明日计划：继续前后端联调与引用展示验收，补齐演示样例与周报材料。
- 证据链接：本地命令日志（ingest 成功摘要与 pipeline 分阶段日志）。

## Day 6（2026-02-27）
- 今日目标：
- 完成事项：
- 阻塞问题：
- 风险：
- 明日计划：
- 证据链接：

## Day 7（2026-02-28）
- 今日目标：
- 完成事项：
- 阻塞问题：
- 风险：
- 明日计划：
- 证据链接：
