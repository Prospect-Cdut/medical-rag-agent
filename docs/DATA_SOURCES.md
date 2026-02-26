# DATA_SOURCES（医学语料来源清单）

版本：v0.1
日期：2026-02-21

## 1. 语料选择原则
- 优先公开、权威、可追溯来源
- 优先有明确版权/许可说明的数据
- 先覆盖呼吸系统 + 感染性疾病，避免一开始全科泛化
- 入库前必须本地脱敏，禁止上传可识别患者信息到云端

## 2. 推荐数据源（按优先级）

### A. 官方指南/政策（优先）
1. 国家卫生健康委员会（政策文件检索入口）
   https://www.nhc.gov.cn/ylyjs/pqt/new_list.shtml
2. 国家卫健委诊疗方案示例（小儿肺炎支原体肺炎）
   https://www.nhc.gov.cn/ylyjs/s7653p/202502/f89f7032c3124db7a15641f22ea193ca.shtml

适用：中文临床实践场景、呼吸/感染优先。

### B. 文献数据库（证据增强）
1. PubMed 下载入口
   https://pubmed.ncbi.nlm.nih.gov/download/
2. PubMed Baseline FTP（批量）
   https://ftp.ncbi.nlm.nih.gov/pubmed/baseline/

适用：科研人员模式、证据导向回答。

### C. 药品信息（禁忌/相互作用）
1. openFDA API
   https://open.fda.gov/apis/
2. DailyMed（药品标签结构化数据）
   https://dailymed.nlm.nih.gov/dailymed/spl-resources-all-drug-labels.cfm

适用：药品检索模块，建议先做高频抗感染药清单。

### D. 国际临床指南（英文补充）
1. WHO（结核病指南页面）
   https://www.who.int/publications/i/item/9789240083851
2. NICE（社区获得性肺炎指南）
   https://www.nice.org.uk/guidance/ng138

适用：英文回答与引用增强。

### E. Hugging Face（用于评测补充，不建议直接当唯一知识源）
1. Huatuo Encyclopedia QA
   https://huggingface.co/datasets/FreedomIntelligence/huatuo_encyclopedia_qa
2. Huatuo GPT-o1 SFT Data（大规模）
   https://huggingface.co/datasets/FreedomIntelligence/HuatuoGPT-o1-SFT-data

适用：badcase 对比、问答样本补充、不是权威指南替代。

## 3. 7天冲刺建议语料包（最小可行）
- 中文指南：5~10 篇（呼吸/感染）
- 英文指南：3~5 篇（NICE/WHO）
- PubMed 摘要：50~100 条（关键词限定）
- 药品标签：20~30 个高频感染相关药物

## 4. 建议目录结构
在项目根目录下建立：

```text
data/
  raw/
    guidelines_zh/
    guidelines_en/
    pubmed/
    drugs/
  processed/
  eval/
```

## 5. 入库前检查清单
- [ ] 文件来源可追溯（保留 URL 与下载日期）
- [ ] 许可条款可接受（商业/非商业限制明确）
- [ ] 文本编码正常（UTF-8）
- [ ] 入库前完成脱敏
- [ ] 每个文档附带 metadata（source/title/date/domain/language）

## 6. 下一步行动
1. 你先确定一个本地目录作为语料目录（例如：`C:\medical_corpus`）
2. 我帮你写 `scripts/prepare_corpus.ps1`，自动整理并校验文件
3. 我再写入库脚本，把这批语料接到现有 MCP 检索链路
