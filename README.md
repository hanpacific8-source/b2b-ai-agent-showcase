# Cross-Border B2B AI Lead, Requirement & RAG Agent (v2.0 Architecture Showcase)

> **垂直行业 AI Agent 工程实践｜多平台高意图线索透视 × 客户需求结构化提取 × 双层漏斗大模型评分 × 零依赖双语 BM25 RAG 知识库防幻觉外联**

> [!NOTE]
> **Privacy & Production Notice（商业合规与闭源声明）**：  
> 本项目的生产业务版本服务于真实跨境贸易链路，因涉及真实海外客户线索、私有供应链知识库及业务配置，生产仓在 GitHub 上保持 **Private（闭源私有）** 维护。  
> 本公开仓库为 **100% 脱敏后的 v2.0 核心架构与可运行演示引擎**，所有品牌标识、联系方式、知识卡片及 CRM 数据集均为虚拟构造的 Mock 数据，仅供技术交流与工程架构展示。

---

## 1. 业务痛点与 v2.0 架构演进

针对跨境 B2B 主动获客与询盘响应中的四大工程痛点，系统从 v1.0 演进至 **v2.0 端到端 AI Agent + RAG 闭环**：
1. **搜索精准度低（传统盲搜满屏黄页）** → 引入 **Multi-Platform Intent Search（多平台意图透视）**，将自然语言需求拆解为面向 **Reddit 真实求购帖、LinkedIn 寻源动态、ImportYeti 海关进口商、Europages/Thomasnet 与 Google Maps** 的高意图检索指令。
2. **只找到公司、看不到具体需求** → 引入 **Requirement & Pain-Point Extractor（客户需求提取器）**，同时支持官网多路径抓取与原始求购帖/询盘文本输入，结构化提取细分 SKU、合规认证（CE/UL/FCC/SASO/ASTM）及核心痛点。
3. **LLM 幻觉与 Token 成本失控** → 采用 **Dual-Layer Funnel（规则预筛 + 低温 JSON Schema 评分）** + **Zero-Dependency Bilingual BM25 RAG（零依赖中英双语 BM25 知识库检索）**，强制基于 `[KB-XX-XX]` 真实知识切片生成引文级防幻觉草稿。
4. **外联风控与跨国表单丢单** → 采用 **Human-in-the-Loop（人工审批外联台）** 杜绝误发封号，配合前端 **Zero-Loss Serverless Fallback（无服务器多通道降级表单）** 实现询盘 0 丢单。

---

## 2. v2.0 系统架构图（System Architecture）

```mermaid
flowchart TD
    subgraph Discovery["1. 多平台高意图线索发现层 (src/intent_search.py)"]
        A["自然语言目标输入<br/>(中/英产品词 + 市场 + 买家意图)"] --> B["跨平台意图指令拆解<br/>(Reddit / LinkedIn / ImportYeti / Maps)"]
    end

    subgraph Extract["2. 需求结构化提取与双层漏斗 (agent_extractor.py + llm_scorer.py)"]
        B --> C["双模式输入探针<br/>(多路径官网抓取 OR 原始求购帖/询盘文本)"]
        C --> D["DOM 清洗 + 抗噪联系提取 + SKU/认证/痛点结构化"]
        D --> E["Layer 1: 确定性规则引擎预筛<br/>(拦截同行/黄页，节省 60%+ Token)"]
        E --> F["Layer 2: LLM 结构化 JSON 评分<br/>(temperature=0.1, 超时/无Key自动降级)"]
    end

    subgraph RAG["3. 零依赖双语 BM25 RAG 引擎 (src/rag_engine.py)"]
        G["Markdown 私有知识库<br/>(Section Chunking + Metadata)"] --> H["中英双语分词 & Okapi BM25 检索<br/>(CJK Bigram + EN Stemming, Top-K)"]
        D --> H
        H --> I["Citation-Grounded 生成器<br/>(强制附带 [KB-XX] 依据，消除参数幻觉)"]
    end

    subgraph HITL["4. 人机协同外联 & 零漏单前端闭环"]
        F --> J["Human-in-the-Loop 审批工作台<br/>(人工微调 -> 邮件/WhatsApp -> CRM 沉淀)"]
        I --> J
        K["双语 B2B 独立站<br/>(ZeroLossInquiryPattern.tsx)"] --> J
    end
```

---

## 3. 核心技术亮点（AI Agent Engineer Engineering Highlights）

| 模块 | 文件路径 | 核心工程设计 |
| :--- | :--- | :--- |
| **多平台意图拆解** | `src/intent_search.py` | 将自然语言拆解为 Reddit 求购帖、LinkedIn 动态、ImportYeti 海关提单、欧美批发名录与 Google Maps 6 路高意图检索，合法透视大平台公开需求信号 |
| **零依赖双语 BM25 RAG** | `src/rag_engine.py` | 纯 Python 手写 Markdown 分块、CJK 二元词组 + 英文词干混合分词、Okapi BM25（`k1=1.5, b=0.75`）打分排序与引文接地生成，无需 2GB 向量模型即可毫秒级本地检索 |
| **双层意图筛选漏斗** | `src/agent_extractor.py`<br>`src/llm_scorer.py` | Layer 1 抗噪正则过滤（排除 `.png`/`sentry.io` 假邮箱与同行站点）+ Layer 2 低温 JSON Schema 强约束评分与优雅降级 |
| **合规防封号护栏引擎** | `src/compliance_guard.py` | 代码级执行账号养号每日上限锁、发送冷却计时、72 小时防重复骚扰、批量反雷同指纹与垃圾营销词预检，杜绝 AI 外联封号风险 |
| **零漏单前端容错组件** | `frontend-architecture/ZeroLossInquiryPattern.tsx` | React + TypeScript 无服务器询盘提交，跨国网络异常或限流时自动降级为结构化多通道直连分发 |

---

## 4. 目录结构

```text
b2b-ai-agent-showcase/
├── src/
│   ├── intent_search.py            # v2.0 多平台高意图搜客指令拆解引擎
│   ├── agent_extractor.py          # 多路径官网抓取、DOM 清洗、抗噪提取与 Layer-1 规则引擎
│   ├── llm_scorer.py               # Layer-2 大模型 JSON Schema 评分器（含无 Key 降级）
│   ├── rag_engine.py               # v2.0 零依赖中英双语 BM25 RAG 检索与引文接地生成器
│   └── workbench_demo.py           # v2.0 脱敏全链路交互演示工作台
├── knowledge_base_demo/            # 100% 脱敏的行业演示知识卡片 (Markdown Chunking)
├── frontend-architecture/
│   └── ZeroLossInquiryPattern.tsx  # 前端零漏单降级架构示例
├── data/
│   └── mock_leads.csv              # 100% 虚拟构造的脱敏演示数据集
├── .gitignore
└── LICENSE
```

---

## 5. 一键本地体验（零第三方依赖，3 秒启动）

```bash
python src/workbench_demo.py
```

浏览器自动打开 `http://127.0.0.1:8788`，即可现场演示全套 **多平台意图拆解 → 需求结构化提取 → BM25 RAG Top-3 知识召回 → 防幻觉引用草稿生成 → Mock CRM 审批入库** 闭环！

> 配置环境变量 `LLM_API_KEY`（兼容 DeepSeek / OpenAI 接口）即可无缝切换为真实大模型实时生成模式。
