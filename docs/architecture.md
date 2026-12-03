\# Map2Mission Architecture



\## 1. 系统定位



Map2Mission 是面向园区无人配送机器人的空间任务编排与部署验证平台。



核心分工：



\- 高德开放平台：提供现实世界空间基础设施（POI、地理编码、路径规划参考、MCP 能力）。

\- Map2Mission：提供机器人任务层，包括业务约束、路径规划、任务验证、动态重规划与部署就绪度报告。



本项目不是机器人导航 Demo，也不是 AI 地图应用。它的核心价值是把“地图空间”转化为“机器人可执行、可验证、可重规划的任务”。



\---



\## 2. 总体架构



```mermaid

flowchart TD

&#x20;   U\[用户] --> MS\[Mission Studio<br/>React + TypeScript]

&#x20;   MS --> NL\[自然语言任务输入]

&#x20;   MS --> MAP\[交互式地图<br/>AMap JS API]

&#x20;   NL --> AG\[Mission Agent<br/>LLM / Agent]

&#x20;   MAP --> AG

&#x20;   AG --> MJ\[Mission JSON]

&#x20;   MJ --> SME\[Spatial Mission Engine]

&#x20;   SME --> CL\[Constraint Layer]

&#x20;   SME --> GB\[Graph Builder]

&#x20;   SME --> AS\[A\* / Dijkstra]

&#x20;   SME --> VA\[Validation]

&#x20;   SME --> RP\[Replanning]

&#x20;   SME --> MR\[Mission Report]

&#x20;   MR --> R\[Route]

&#x20;   MR --> RM\[Risk Map]

&#x20;   MR --> VD\[Validation]

&#x20;   R --> DR\[Deployment Readiness]

&#x20;   RM --> DR

&#x20;   VD --> DR

```



\---



\## 3. 分层边界



\### 3.1 Mission Studio



职责：



\- 地图加载与交互

\- 场景创建：配送中心、配送点、施工区、风险区、临时封闭区

\- 自然语言任务输入

\- 路线、风险图、验证结果展示



技术：React + TypeScript + Vite + AMap JS API。



约束：不承担路径规划逻辑，不直接调用 LLM。



\### 3.2 Mission Agent



职责：



\- 自然语言 → Mission JSON

\- 调用工具获取场景上下文

\- 解释规划结果



技术：统一 `LLMProvider` 接口，模型不写死，可接 DeepSeek / Qwen / OpenAI / Claude。



约束：



\- \*\*LLM 绝对不能成为路径规划器。\*\*

\- LLM 输出必须经过 Mission Validator 校验后才能进入规划引擎。

\- LLM 不直接决定边权、禁行判断、可达性结论。



\### 3.3 Spatial Mission Engine



职责：



\- Constraint Layer：五级约束与边权烘焙

\- Graph Builder：从场景构建路网图

\- Routing：A\* / Dijkstra

\- Validation：任务可执行性、路线合规性、可达性

\- Replanning：临时封闭或动态约束变化后的重规划

\- Mission Report：路线、风险、验证、部署就绪度



约束：全部由确定性代码完成，可单元测试，可复现。



\### 3.4 AMapAdapter



职责：



\- 封装高德 Web Service API / AMap JS API / AMap MCP

\- 输出内部标准数据结构

\- 为场景提供真实空间数据来源



原则：



\- \*\*MCP 是 Agent Tool Adapter，不是核心依赖。\*\*

\- 核心业务链路不依赖 MCP 也能跑通。

\- 高德开放平台能力必须有一条真实调用链路，满足竞赛要求。

\- 适配层输入输出不绑定 MCP 协议，便于回退到 Web Service API 或本地 fixtures。



\### 3.5 LLMProvider



职责：



\- 统一 LLM 调用接口

\- 隔离模型差异

\- 支持替换模型而不重写业务逻辑



约束：只输出 Mission JSON 或解释文本，不输出路径规划结论。



\---



\## 4. 核心数据流



```text

场景数据（AMapAdapter / 本地 fixture）

&#x20;       ↓

Scenario JSON

&#x20;       ↓

Constraint Layer（五级约束）

&#x20;       ↓

Graph Builder（边权烘焙）

&#x20;       ↓

Mission JSON（来自 Mission Agent 或手工输入）

&#x20;       ↓

A\* / Dijkstra

&#x20;       ↓

Route + Cost + Warnings

&#x20;       ↓

Validation

&#x20;       ↓

Mission Report

&#x20;       ↓

Deployment Readiness

```



关键原则：



\- 场景数据与任务数据分离。

\- 约束在进入图之前烘焙，A\* 不关心约束类型。

\- LLM 只生成 Mission JSON，不生成路线。

\- 验证结果必须可解释、可复现。



\---



\## 5. 约束模型



| 类型 | 含义 | 边权处理 |

|---|---|---|

| `NORMAL` | 普通区域 | ×1.0 |

| `SLOW` | 可通行但慢行 | ×1.5 |

| `RISK` | 可通行但高风险 | ×3.0 |

| `RESTRICTED` | 不可通行 | ∞ |

| `TEMPORARY\_CLOSED` | 临时封闭 | ∞ |



第一版成本函数：



```text

cost = distance + risk\_penalty + slow\_penalty

```



系数先全部取 1，便于演示解释；扩展性保留在代码结构中。



\---



\## 6. API 契约草案



\### `GET /health`



返回服务状态。



\### `POST /api/missions/plan`



输入：Mission JSON + Scenario ID



输出：



```json

{

&#x20; "visited\_order": \["base-001", "dp-001", "dp-002", "dp-003", "base-001"],

&#x20; "path": \["n1", "n2", "n3"],

&#x20; "total\_cost": 123.4,

&#x20; "warnings": \[]

}

```



\### 后续接口



\- `POST /api/missions/validate`

\- `POST /api/missions/replan`

\- `GET /api/scenarios/{id}`

\- `POST /api/scenarios`



\---



\## 7. 目录与职责映射



```text

backend/

├── api/              # FastAPI 路由

├── models/           # Pydantic 数据模型

├── spatial/          # 约束、图构建、A\*、Dijkstra

├── services/         # 规划、验证、重规划业务编排

├── integrations/     # AMapAdapter、LLMProvider

├── data/             # 场景、GeoJSON、fixtures

└── tests/            # 确定性算法测试

```



\---



\## 8. 关键设计决策



\### 8.1 为什么 LLM 不做路径规划



路径规划需要可复现、可验证、可解释。LLM 输出不确定，无法保证约束被正确执行。LLM 适合理解意图和生成结构化任务，不适合做图搜索和几何判断。



\### 8.2 为什么 MCP 不是核心依赖



比赛现场最怕外部服务不可用。MCP 放在 Adapter 层，核心链路可用 Web Service API 或本地 fixtures 跑通，保证演示稳定性。



\### 8.3 为什么约束层是核心资产



高德知道道路，但不天然知道机器人业务约束。五级约束、边权烘焙、验证与重规划构成 Map2Mission 的增量价值。



\### 8.4 为什么 V1 做窄



23 天周期内，目标是能跑、能解释、能演示、能 GitHub、能让机器人公司工程师看懂的 MVP，而不是全栈复杂系统。



\---



\## 9. V1 非目标



ROS2、SLAM、Nav2、VLA、强化学习、计算机视觉、目标检测、3DGS、真实机器人控制、实时避障、室内导航、多机器人调度、机器人硬件控制、模型训练、复杂数据库、微服务、Kubernetes。



\---



\## 10. 失败模式与回退策略



| 风险 | 回退策略 |

|---|---|

| MCP 不可用 | 使用 AMap Web Service API 或本地 fixtures |

| LLM 输出不稳定 | Mission Validator 校验 + 手工 Mission JSON |

| 地图 SDK 加载失败 | 前端降级为场景 JSON 编辑与结果展示 |

| 演示现场网络问题 | 本地场景数据 + 预生成结果 |



\---



\## 11. 当前阶段



`v0.0.1-skeleton`：项目骨架、README、架构文档。



下一步：数据模型、约束层、A\* 最小链路、pytest、`POST /api/missions/plan`。

