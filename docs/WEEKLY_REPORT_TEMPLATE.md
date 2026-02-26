# 周报模板

- 周期：2026-02-22 ~ 2026-02-28（第 1 周）
- 负责人：项目 owner + Codex 协作
- 仓库：`medical-rag-agent` / `MODULAR-RAG-MCP-SERVER`

## 1. 本周目标
- 完成 7 天 MVP 冲刺主链路
- 打通 MCP 检索与指南入库
- 形成可演示的前后端版本

## 2. 本周完成
- 事项：后端主接口可用（`/health`、`/auth/login`、`/chat/ask`、`/chat/stream`、`/chat/history/*`）
- 事项：LangGraph 最小编排链路接入并通过基础测试
- 事项：角色策略与免责声明机制落地
- 事项：MCP Client 新增 `direct` 模式与 stdio 失败 fallback
- 事项：中英文指南真实入库回归
- 事项：扫描版 PDF（`临床诊疗指南-呼吸.pdf`）OCR 入库成功（117 chunks / 117 vectors）
- 事项：前端支持结构化字段展示与演示样例一键填充

## 3. 指标快照
- 引用命中率：本周以链路打通为主，待下周进入量化评测
- 回答相关性：功能可用，待通过 golden set 做定量评分
- 角色满意度：角色策略生效（doctor/student/researcher 差异化输出）

## 4. badcase 与修复
- 案例：Windows 下 stdio 模式偶发子进程/管道不稳定
- 根因：本地环境差异 + 子进程通信稳定性不足
- 修复：默认切到 `MCP_SERVER_MODE=direct`，并保留 stdio fallback 与后续回归项

## 5. 风险与阻塞
- 风险：当前引用稳定性仍需继续压测与回归
- 风险：pytest/前端 e2e 等自动化体系尚未补齐
- 需要支持：补齐标准评测集与 CI 流程

## 6. 下周计划
- 任务：完成前后端联调验收（角色、语言、模板、引用）
- 任务：补齐 README 复现文档与演示脚本
- 任务：整理首批 badcase 并闭环修复
- 任务：准备 GitHub 演示版提交与里程碑说明

## 7. GitHub 证据
- PR/Commit 链接：待本周合并后补齐
- 截图/日志：本地 ingest/pipeline 成功日志、接口联调截图待整理上传
