# Map2Mission

**From Maps to Robot Missions**

面向园区无人配送机器人的空间任务编排与部署验证平台。

---

## 这是什么

Map2Mission 把现实世界的地图空间，转化成机器人可以执行、验证、约束和重新规划的任务。

它不是：

- 机器人地图导航系统
- AI 智能地图
- 无人配送路线规划 App

而是：
- 高德负责现实世界空间基础设施
- Map2Mission 负责机器人任务层：约束、规划、验证、重规划

---

## 核心原则

1. **LLM 只做任务理解，不做路径规划。**
   LLM 负责自然语言 → Mission JSON；A*、Dijkstra、空间几何、距离/风险计算、禁行判断、可达性验证全部由确定性代码完成。

2. **AI 负责理解，算法负责证明。**
   任务是否可执行、路线是否绕开施工区、风险成本是否生效，由可测试的代码给出结论，不由 LLM 口头保证。

3. **AMap 是空间数据适配层，MCP 是 Agent Tool Adapter，不是核心依赖。**
   核心业务链路不依赖 MCP 也能跑通；高德开放平台能力通过 AMapAdapter 接入，满足竞赛“基于高德开放平台”的要求。

4. **V1 做窄、做稳、能演示。**
   不追求全栈复杂度，优先保证核心链路可运行、可解释、可测试。

---

## 架构

```mermaid
flowchart TD
    U[用户] --> MS[Mission Studio<br/>React + TypeScript]
    MS --> NL[自然语言任务输入]
    MS --> MAP[交互式地图<br/>AMap JS API]
    NL --> AG[Mission Agent<br/>LLM / Agent]
    MAP --> AG
    AG --> MJ[Mission JSON]
    MJ --> SME[Spatial Mission Engine]
    SME --> CL[Constraint Layer]
    SME --> GB[Graph Builder]
    SME --> AS[A* / Dijkstra]
    SME --> VA[Validation]
    SME --> RP[Replanning]
    SME --> MR[Mission Report]
    MR --> R[Route]
    MR --> RM[Risk Map]
    MR --> VD[Validation]
    R --> DR[Deployment Readiness]
    RM --> DR
    VD --> DR
```

**分层边界：**

- `Mission Studio`：地图交互、任务输入、结果展示
- `Mission Agent`：自然语言 → Mission JSON，不碰路径规划
- `Spatial Mission Engine`：约束烘焙、图构建、A*、验证、重规划
- `AMapAdapter`：封装高德 Web Service API / MCP，输出内部标准数据结构
- `LLMProvider`：统一 LLM 调用接口，模型可替换

---

## 技术栈

| 层 | 选型 |
|---|---|
| Frontend | React + TypeScript + Vite + AMap JS API |
| Backend | Python + FastAPI + Pydantic |
| Spatial | Shapely + GeoPandas + NetworkX |
| Routing | A* / Dijkstra（第一阶段） |
| AI | LLM API，统一 `LLMProvider`，模型不写死 |
| AMap | Web Service API / AMap JS API / AMap MCP（Adapter 层） |

---

## 当前状态

**v0.0.1-skeleton（搭建中）**

已完成：

- [x] 项目骨架与目录结构
- [x] README 与架构文档

开发中：

- [ ] Scenario / Mission / Route 数据模型
- [ ] 五级约束层：NORMAL / SLOW / RISK / RESTRICTED / TEMPORARY_CLOSED
- [ ] 约束感知 A* 最小链路
- [ ] `POST /api/missions/plan` 接口
- [ ] 施工区绕行与风险成本惩罚的 pytest 测试
- [ ] AMapAdapter 真实调用高德开放平台能力
- [ ] 前端地图加载与场景创建
- [ ] Mission Agent 自然语言 → Mission JSON
- [ ] Mission Validator 任务可执行性校验
- [ ] 动态封闭与自动重规划
- [ ] Mission Report 与部署就绪度输出

> 状态按实际进展更新，不要提前勾选。

---

## 目录结构

```text
map2mission/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── docs/
│   └── architecture.md
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── api/
│   ├── models/
│   ├── spatial/
│   ├── services/
│   ├── data/
│   │   └── scenarios/
│   └── tests/
└── frontend/          # 骨架阶段，后续接入
```

---

## 快速开始

### Backend

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\activate

# Git Bash
source .venv/Scripts/activate

pip install -r backend/requirements.txt
pytest -q
uvicorn backend.main:app --reload
```

健康检查：

```powershell
curl.exe http://localhost:8000/health
```

规划一条任务（PowerShell）：

```powershell
curl.exe -X POST http://localhost:8000/api/missions/plan `
  -H "Content-Type: application/json" `
  -d "@backend/data/mission_demo.json"
```

规划一条任务（Git Bash）：

```bash
curl -X POST http://localhost:8000/api/missions/plan \
  -H "Content-Type: application/json" \
  -d @backend/data/mission_demo.json
```

### Frontend（骨架阶段）

```bash
cd frontend
npm install
npm run dev
```

---

## 约束模型

| 类型 | 含义 | 边权处理 |
|---|---|---|
| `NORMAL` | 普通区域 | ×1.0 |
| `SLOW` | 可通行但慢行 | ×1.5 |
| `RISK` | 可通行但高风险 | ×3.0 |
| `RESTRICTED` | 不可通行 | ∞ |
| `TEMPORARY_CLOSED` | 临时封闭 | ∞ |

第一版成本函数保持简单：

```text
cost = distance + risk_penalty + slow_penalty
```

系数先全部取 1，便于演示解释；扩展性保留在代码结构中。

---

## 非目标（V1 不做）

ROS2、SLAM、Nav2、VLA、强化学习、计算机视觉、目标检测、3DGS、真实机器人控制、实时避障、室内导航、多机器人调度、机器人硬件控制、模型训练、复杂数据库、微服务、Kubernetes。

这些不是没有价值，而是会把 MVP 拖死。V1 的目标是：能跑、能解释、能演示、能让机器人公司工程师看懂的 MVP。

---

## 文档

- [架构说明](docs/architecture.md)
- 数据模型、API、算法、演示脚本：后续补充

---

## License

MIT