# Cross-Border B2B AI Lead, RAG & Real-Time Radar Agent (v3.5 Architecture Showcase)

> **垂直行业 AI Agent 全栈工程实践｜实时商机雷达 × 多平台意图拆解 × 双层漏斗大模型评分 × 零依赖双语 BM25 RAG × 代码级防封号合规护栏 × 5 语种 RTL 国际化门户**

> [!NOTE]
> **Privacy & Production Notice（商业合规与闭源声明）**：  
> 本项目的生产业务版本服务于真实跨境贸易、双边供应链撮合与入境商务服务，因涉及真实海外客户线索、国内合作厂商底价库、私有话术及业务配置，生产仓在 GitHub 上保持 **Private（闭源私有）** 维护，所有真实数据隔离保存在本地安全区。  
> 本公开仓库为 **100% 脱敏后的 v3.5 核心技术架构与可运行演示引擎**，所有品牌、联系方式、知识切片及数据集均为虚拟构造的 Mock 数据，仅供技术交流与工程架构展示。

---

## 1. 业务痛点与端到端架构演进

围绕跨境 B2B 获客与全行业双边撮合中的真实工程瓶颈，本项目从单一脚本逐步演进为 **v3.5 端到端 AI Agent 工程闭环**：

1. **线索来源静态滞后** → 构建 **Compliant Real-Time Lead Radar（合规实时商机雷达）**（`src/realtime_radar_demo.py`），通过公开 RSS / Atom 订阅流与 Google Alerts 代理透视社交动态，实现单源故障隔离（避免某平台 HTTP 429 拖垮全局）、MD5 幂等去重与高意向 Webhook 告警。
2. **传统搜索噪音大、抓不到具体要求** → 构建 **Multi-Platform Intent Decomposer（多平台意图拆解器）** + **双模式需求提取器**，支持自然语言拆解 6+ 海外平台检索策略，并从官网多路径或原始求购帖中结构化提取 SKU、合规认证与核心痛点。
3. **LLM 成本高与参数幻觉风险** → 采用 **Dual-Layer Funnel（Layer-1 确定性规则预筛 + Layer-2 低温 JSON Schema 评分）** + **Zero-Dependency Bilingual BM25 RAG（零依赖中英双语 BM25 知识库）**，强制基于 `[KB-XX-XX]` 依据切片生成引文级防幻觉回复。
4. **外联触达极易触发平台封号** → 构建 **Compliance & Anti-Ban Guardrail Engine（代码级防封号合规护栏）**（`src/compliance_guard.py`），在代码层强制执行养号分级每日上限锁、冷却倒计时、72 小时防重复骚扰、批量反雷同去指纹变体及垃圾词预检。
5. **跨国多语种转化与弱网丢单** → 前端采用 **TypeScript 强类型 5 语种 i18n（含阿拉伯语 RTL 双向布局 + `?lang=` 营销深链）** 与 **Zero-Loss Serverless Fallback（无服务器零漏单降级表单）**。

---

## 2. v3.5 全景系统架构图（System Architecture）

```mermaid
flowchart TD
    subgraph Ingestion["1. 合规实时商机雷达 & 多平台意图发现"]
        R1["公开 RSS / Atom & Google Alerts 代理流<br/>(src/realtime_radar_demo.py · 单源故障隔离 + MD5 去重)"] --> E1
        S1["自然语言意图拆解器<br/>(src/intent_search.py · Reddit/LinkedIn/ImportYeti/Maps)"] --> E1
    end

    subgraph Funnel["2. 需求结构化提取与双层漏斗"]
        E1["双模式输入探针<br/>(多路径官网抓取 OR 原始求购帖/询盘正文)"] --> E2["DOM 清洗 + 抗噪正则联系提取 + SKU/认证/痛点解析"]
        E2 --> L1["Layer 1: 确定性规则引擎预筛<br/>(拦截同行与黄页，节省 60%+ Token)"]
        L1 --> L2["Layer 2: LLM 结构化 JSON 评分<br/>(temperature=0.1 · 无Key/超时自动降级)"]
    end

    subgraph RAG["3. 零依赖双语 BM25 RAG 引擎 (src/rag_engine.py)"]
        KB["Markdown 结构化知识卡片<br/>(Section Chunking + Metadata)"] --> BM25["Okapi BM25 双语检索引擎<br/>(CJK Bigram + EN Stemming · Top-K)"]
        E2 --> BM25
        BM25 --> GEN["Citation-Grounded 生成器<br/>(强制附带 [KB-XX] 依据，消除幻觉)"]
    end

    subgraph Guard["4. 代码级防封号护栏 & 多语种前端闭环"]
        L2 --> HITL["Human-in-the-Loop 外联与双边撮合台"]
        GEN --> HITL
        HITL --> AB["Compliance & Anti-Ban Guardrail<br/>(养号配额锁 + 冷却计时 + 72h去重 + 反雷同指纹)"]
        FE["5 语种 RTL 国际化门户 + 零漏单降级表单<br/>(MultiLanguageI18nPattern.tsx & ZeroLossInquiryPattern.tsx)"] --> HITL
    end
```

---

## 3. 核心技术模块一览

| 模块 | 文件路径 | 核心工程亮点 |
| :--- | :--- | :--- |
| **合规实时商机雷达** | `src/realtime_radar_demo.py` | 零登录公开 RSS/Atom 实时采集、单源异常隔离（抗 HTTP 429 限流）、URL 哈希幂等去重、意图打分与高分 Webhook 推送 |
| **零依赖双语 BM25 RAG** | `src/rag_engine.py` | 纯 Python 实现 Markdown 章节分块、CJK 二元词组 + 英文词干混合分词、Okapi BM25（`k1=1.5, b=0.75`）与引文接地生成 |
| **合规防封号护栏引擎** | `src/compliance_guard.py` | 代码级执行养号分级每日限额、发送冷却计时、72 小时防重复骚扰锁、反雷同文案指纹与垃圾词/外链密度体检 |
| **多平台意图拆解** | `src/intent_search.py` | 自然语言拆解 6 路高意图海外检索指令（Reddit 求购帖、LinkedIn 动态、ImportYeti 海关提单、欧美名录与 Google Maps） |
| **双层漏斗评分引擎** | `src/agent_extractor.py`<br>`src/llm_scorer.py` | 抗噪正则过滤（排除 `.png`/`sentry.io` 假邮箱）+ 低温 JSON Schema 强约束评分与优雅降级 |
| **5 语种 RTL + 零漏单前端** | `frontend-architecture/MultiLanguageI18nPattern.tsx`<br>`frontend-architecture/ZeroLossInquiryPattern.tsx` | TypeScript 编译期全语种完整性校验（EN/ZH/AR-RTL/ES/RU）、`?lang=` 深链路由与弱网防丢单多通道降级 |

---

## 4. 目录结构

```text
b2b-ai-agent-showcase/
├── src/
│   ├── realtime_radar_demo.py      # v3.5 合规实时商机雷达（单源容错 + MD5 去重）
│   ├── compliance_guard.py         # v3.0 防封号合规护栏（限额 + 冷却 + 72h防重 + 垃圾词预检）
│   ├── intent_search.py            # v2.0 多平台高意图搜索拆解引擎
│   ├── rag_engine.py               # v2.0 零依赖双语 BM25 RAG 检索与引文接地生成器
│   ├── agent_extractor.py          # 多路径官网抓取、DOM 清洗与 Layer-1 规则预筛
│   ├── llm_scorer.py               # Layer-2 大模型 JSON Schema 评分器（含优雅降级）
│   └── workbench_demo.py           # 脱敏全链路交互演示工作台
├── knowledge_base_demo/            # 100% 脱敏行业演示知识卡片
├── frontend-architecture/
│   ├── MultiLanguageI18nPattern.tsx # v3.5 强类型 5 语种 + 阿拉伯语 RTL 架构示例
│   └── ZeroLossInquiryPattern.tsx   # 无服务器零漏单降级表单组件示例
├── data/
│   └── mock_leads.csv              # 100% 虚拟构造的脱敏演示数据集
├── .gitignore
└── LICENSE
```

---

## 5. 一键本地体验（零第三方依赖，3 秒启动）

```bash
# 启动脱敏交互演示工作台（默认无需 API Key，打开 http://127.0.0.1:8788）
python src/workbench_demo.py

# 单独验证防封号护栏与实时商机雷达解析
python src/compliance_guard.py
python src/realtime_radar_demo.py
```

> 配置环境变量 `LLM_API_KEY`（兼容 DeepSeek / OpenAI 接口）即可无缝切换为真实大模型实时生成模式。
