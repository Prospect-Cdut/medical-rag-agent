# TASK_CHECKLIST（7天冲刺版）

版本：v0.3-sprint7  
日期：2026-02-22  
冲刺周期：2026-02-22 至 2026-02-28（7天）  
对应规范：`docs/DEV_SPEC_MEDICAL_AGENT.md`

## 使用说明
- 本清单用于 7 天 MVP 冲刺推进。
- 每完成一项，将 `- [ ]` 改为 `- [x]`。
- 每天结束更新一次，附 GitHub 证据（PR/Commit/截图/日志）。

## 当前阻塞（2026-02-22）
- [x] `MCP query_knowledge_hub` 端到端调用未稳定返回（当前会 fallback 到空结果）
- [x] 知识库真实入库受 embedding provider key 配置影响（MCP 侧）

## 冲刺目标（MVP）
- [x] 跑通端到端主链路：前端输入 -> 后端编排 -> MCP检索 -> 固定模板输出
- [x] 支持三角色（医生/医学生/科研人员）
- [x] 支持中英双语输出参数
- [x] 治疗建议场景稳定触发免责声明
- [x] 完成可演示版本并可上传 GitHub

## Day 1（2026-02-22）环境与骨架冻结
- [x] 冻结 `DEV_SPEC_MEDICAL_AGENT.md`（标记 sprint 范围）
- [x] 本地启动 Weaviate（Docker）
- [x] 后端 FastAPI 路由可用：`/health`、`/auth/login`、`/chat/ask`
- [x] 前端 Next.js 页面可打开并可发起请求
- [x] 建立冲刺日报记录文件（可写到 `docs/`）

## Day 2（2026-02-23）账号与角色策略
- [x] 开发测试账号可登录：doctor/student/research
- [x] 角色字段接入后端会话上下文
- [x] 实现基础权限策略（医生/医学生/科研人员差异）
- [x] 完成角色策略单元测试（最小集）

## Day 3（2026-02-24）固定模板与安全策略
- [x] `/chat/ask` 返回固定输出模板 8 个字段
- [x] 治疗建议检测逻辑接入
- [x] 仅治疗相关回答注入免责声明
- [x] 完成免责声明策略测试（触发/不触发）

## Day 4（2026-02-25）MCP 检索接入
- [x] 实现 MCP Client 基础封装
- [x] 跑通 `query_knowledge_hub` 调用
- [x] 至少返回 1 条可引用来源到模板
- [x] MCP 调用失败时具备超时和降级处理

## Day 5（2026-02-26）最小 Agent 编排
- [x] 接入 LangGraph 最小图
- [x] 实现“槽位抽取 -> 检索 -> 生成”主路径
- [x] 集成 Plan-and-Solve 的最小任务拆解
- [x] 集成 ReAct 工具调用（最小可用）

## Day 6（2026-02-27）联调与基础测试
- [x] 前后端联调完成（角色、语言、模板、免责声明）
- [x] 中英双语参数可切换并成功返回
- [x] 补齐关键测试：health/auth/chat 主流程
- [x] 后端多轮会话与流式接口可用：`/chat/history/*` + `/chat/stream`
- [x] 选取 6~10 条演示样例（呼吸/感染）

## Day 7（2026-02-28）验收与交付
- [x] 完成 MVP 验收演示（3角色各至少1条案例）
- [x] 更新 README：架构、启动、示例请求
- [x] 更新 `docs/WEEKLY_REPORT_TEMPLATE.md` 的首周内容
- [x] 更新 `docs/STAR_INTERVIEW_STORY.md` 的首版故事
- [ ] 推送 GitHub（含标签或里程碑说明）

## 冲刺验收标准（7天）
- [x] 前端可提交问题并看到结构化回答
- [x] 后端具备角色策略与免责声明策略
- [x] MCP 检索可用并能输出引用来源
- [x] LangGraph 主链路可运行（最小版）
- [x] 项目文档可支持他人复现启动

## 明确延期到冲刺后（不纳入7天必须项）
- [x] 全量评测体系（`scripts/evaluate_mvp.py` + `data/eval/golden_test_set_v1.json`）
- [x] Cohere 重排精调与大规模参数实验（`scripts/tune_cohere_rerank.py` 已接入，可按 top_k 扩展）
- [x] 高覆盖率自动化测试与 CI 全流程（`backend-ci.yml` + `pytest-cov`）
- [x] 大规模 badcase 闭环与多轮迭代（`scripts/badcase_loop.py` + badcase 集合）
- [x] 生产级账户体系与审计能力（JWT 模式、鉴权开关、审计日志中间件）

## 每日汇报模板（冲刺版）
- 日期：
- 今日目标：
- 完成事项：
- 阻塞问题：
- 风险：
- 明日计划：
- 证据链接（PR/Commit/截图）：

