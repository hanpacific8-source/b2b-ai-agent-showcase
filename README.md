# Cross-Border B2B AI Lead & Inquiry Agent (Architecture & Demo Showcase)

> **垂直行业 AI Agent 工程实践｜面向跨境 B2B 获客、官网自动背调、双层大模型意图评分与人机协同外联闭环**

> [!NOTE]
> **Privacy & Production Notice（商业合规与闭源声明）**：  
> 本项目的生产业务版本服务于真实跨境贸易链路，因涉及真实海外客户线索、私有供应链知识库及业务配置，生产仓在 GitHub 上保持 **Private（闭源私有）** 维护。  
> 本公开仓库为 **100% 脱敏后的核心技术架构与可运行演示引擎**，所有联系方式、品牌标识及数据集均为虚拟 Mock 数据，仅供技术交流与工程架构展示。

---

## 1. 业务痛点与系统目标

在真实跨境 B2B 业务中，传统主动获客与独立站询盘承接面临三大工程瓶颈：
1. **搜索噪音大**：通用搜索引擎充斥着 B2B 平台目录、电商零售页与同行供应商，人工筛选有效海外采购商（Importer / Distributor / Contractor）效率极低。
2. **背调与联系提取耗时**：平均排查一家海外公司官网、识别买家真实身份、翻找有效采购邮箱与 WhatsApp 号码需耗时 15 分钟以上。
3. **LLM 成本与风控平衡**：若将全部原始网页无脑输入大模型会产生巨额 Token 浪费；若由 AI 完全无人值守自动群发冷邮件或即时通讯消息，极易因幻觉误判或反垃圾策略导致企业邮箱/账号封禁。

本项目通过 **「规则引擎 + LLM 结构化打分双层漏斗」** 与 **「人机协同（Human-in-the-Loop）工作台」**，将单家潜客官网背调与定制开发信起草耗时压缩至 **10 秒以内**。

---

## 2. 系统总体架构（System Architecture）

```mermaid
flowchart TD
    subgraph Discovery["1. 精准线索发现与抓取层"]
        A["Search Dork 生成器<br/>(排除 B2B 平台与同行噪音)"] --> B["多路径官网探针<br/>(/, /contact, /about, /contacto)"]
        B --> C["DOM 清洗 & 抗噪正则提取<br/>(过滤静态资源/监控域名假邮箱)"]
    end

    subgraph Funnel["2. 双层意图筛选漏斗 (Dual-Layer Funnel)"]
        C --> D["Layer 1: 本地确定性规则引擎<br/>(识别 Importer/Wholesaler vs 同行信号)"]
        D -- "疑似同行 / 低质量页直接拦截<br/>(节省 60%+ LLM Token)" --> X["丢弃 / 标记低优先级"]
        D -- "通过预筛" --> E["Layer 2: LLM 结构化评分器<br/>(DeepSeek/OpenAI JSON Schema 强制输出)"]
        E -- "API 超时或无 Key 时" --> F["自动优雅降级至规则评分"]
    end

    subgraph HITL["3. 人机协同外联与零漏单前端闭环"]
        E --> G["多语种定制话术引擎<br/>(EN / ES 痛点切入 + 低门槛 CTA)"]
        F --> G
        G --> H["Human-in-the-Loop 审批台<br/>(人工微调 -> 邮件/WhatsApp -> CRM 沉淀)"]
        I["双语 B2B 独立站<br/>(React + TS + Tailwind)"] --> J["Zero-Loss 无服务器防漏单表单<br/>(API 优先 -> 自动降级多渠道分发)"]
        J --> H
    end
```

---

## 3. 核心工程亮点（Engineering Highlights）

| 模块 | 核心设计 | 解决的实际工程问题 |
| :--- | :--- | :--- |
| **双层评分漏斗** (`src/llm_scorer.py`) | Layer 1 本地规则引擎毫秒级预筛 + Layer 2 大模型低温（`temperature=0.1`）强制 JSON Schema 输出 | 剔除 60% 以上无效黄页与同行页面，大幅压缩 LLM Token 成本，并在 API 异常时自动优雅降级 |
| **抗噪多路径官网提取** (`src/agent_extractor.py`) | 首页 + `/contact` + `/about` + `/contacto` 自动补全探测，配合静态资源后缀与监控域名黑名单清洗 | 解决单页抓取漏邮箱、`logo@2x.png` / `sentry.io` 误匹配及非规范 SSL 证书卡死问题 |
| **人机协同审批 (HITL)** (`src/workbench_demo.py`) | AI 完成 90% 搜寻、背调、评分与多语种初稿起草，最后 10% 由人工一键微调并触发外联 | 杜绝大模型幻觉导致的错发与海外社媒/邮箱封号风险 |
| **零漏单前端容错架构** (`frontend-architecture/`) | 独立站询盘表单优先异步调用无服务器 API，异常/限流时无缝切换结构化多通道兜底分发面板 | 保障跨国弱网环境下 B2B 高价值询盘 0 丢单 |

---

## 4. 目录结构

```text
b2b-ai-agent-showcase/
├── src/
│   ├── agent_extractor.py          # 多路径官网抓取、DOM 清洗、抗噪联系提取与 Layer-1 规则引擎
│   ├── llm_scorer.py               # Layer-2 大模型结构化 JSON 评分器（支持 DeepSeek/OpenAI + 无 Key 降级演示）
│   └── workbench_demo.py           # 脱敏可视化人机协同工作台（零第三方依赖，一键启动）
├── frontend-architecture/
│   └── ZeroLossInquiryPattern.tsx  # React + TypeScript 无服务器防漏单多通道降级组件示例
├── data/
│   └── mock_leads.csv              # 100% 虚拟构造的脱敏演示线索数据集
├── .gitignore
└── LICENSE
```

---

## 5. 快速本地体验（无需安装任何第三方依赖）

本项目演示核心基于 Python 3 标准库实现，克隆后即可直接启动脱敏 Demo 工作台：

```bash
# 1. 启动本地脱敏演示工作台（默认无需 API Key，自动启用规则+模拟结构化评分模式）
python src/workbench_demo.py
```

浏览器自动打开 `http://127.0.0.1:8788` 即可体验：
- 精准排除同行噪音的 B2B 搜索指令构造；
- 输入任意公开企业官网，实时演示 DOM 清洗、邮箱/社媒提取与双层漏斗结构化评分 JSON 输出；
- 基于脱敏 Mock 数据集的 CRM 状态流转与多语种话术生成。

> 如需测试真实大模型 JSON Schema 评分，仅需配置环境变量即可无缝切换：
> ```bash
> export LLM_API_KEY="your-deepseek-or-openai-key"
> export LLM_BASE_URL="https://api.deepseek.com/v1"
> export LLM_MODEL="deepseek-chat"
> python src/workbench_demo.py
> ```

---

## 6. 后续架构演进规划（Roadmap）

- [ ] **RAG 企业知识库接入**：将产品规格表、认证标准与历史案例向量化，消除开发信与询盘回复中的参数幻觉。
- [ ] **Tool Calling / MCP 化改造**：将搜索、官网抓取、海关/社媒信号验证封装为标准 MCP Tools，由 Agent 自主规划调用链。
- [ ] **Eval 评估闭环**：追踪不同目标市场与 Prompt 策略的真实邮件/消息回复率，驱动 Prompt 自动迭代优化。
