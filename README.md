# Map2Mission

**From Maps to Robot Missions**

Map2Mission 是一个面向园区配送任务的空间路径规划原型。它把地点检索、局部道路图、任务访问顺序和临时通行约束放在同一条流程里：先生成一条基准路线，再人为设置封闭区域，观察规划器能否在现有图网络中找到不经过该区域的替代路线。

- 在线演示：<https://map2mission.onrender.com/>
- 代码仓库：<https://github.com/Felix-zzher/map2mission>
- 当前演示区域：上海张江科技园附近的局部范围

> 这是一个软件原型和算法演示项目，不是可直接部署到真实无人配送车上的导航系统。当前路网来自高德驾车导航折线采样，不包含完整的人行道、非机动车道、单行线和机器人通行权限信息。

## 项目做什么

当前版本主要展示三个相互衔接的功能。

1. **地点检索与任务输入**：用户可以输入自然语言描述。DeepSeek 模型当前只负责提取适合检索的 POI 关键词，随后由高德 Web 服务搜索张江中心附近的地点。检索到的 POI 会吸附到本地道路图节点；只有吸附距离不超过 150 米的地点才会被采用。
2. **多站点路径规划**：系统以演示起点为出发点，按照既定访问顺序依次经过配送访问点，最后返回起点。两点之间的路径由 NetworkX 的 A* 算法计算。
3. **临时封闭与重新规划**：前端在原始路线附近生成一个矩形封闭区。后端使用 Shapely 判断道路边是否与封闭多边形相交，将相交边从本轮规划图中排除，再执行 A* 搜索。页面同时展示原始路线、重新规划路线和封闭区域，便于比较。

如果只是想稳定体验规划和封路流程，可以选择“预置离线场景”。该模式读取仓库中的本地 JSON，不需要调用高德 Web 服务或 DeepSeek。不过，当前地图画面仍通过高德 JS API 加载，因此网页地图显示本身仍需要网络和有效的 JS API 配置。

## 当前数据与路网构建

仓库中的张江预置道路图由 `scripts/build_zhangjiang_real_roads.py` 生成。脚本在张江中心附近设置了 11 个采样路点，针对路点组合请求高德驾车路径折线，并使用两种路径策略获取道路形状参考。随后按不超过约 15 米的间隔加密折线，将距离不超过 12 米的采样点合并为图节点，最后保留最大连通分量并写入 `backend/data/scenarios/zhangjiang_road_graph.json`。

当前预置图包含 **692 个节点和 713 条边**；对应的 `zhangjiang_demo.json` 设置了 **1 个演示起点和 3 个配送访问点**。图文件记录的来源为 `AMap driving polyline cache`。这里的“道路图”是由导航折线整理出的局部图结构，不能等同于完整的城市道路数据库，也不能据此推断机器人可以在这些道路上合法或安全通行。

POI 搜索以 `(121.599, 31.204)` 为中心进行 3 公里范围过滤，城市参数为上海，并启用 `citylimit`。POI 会按与中心点的距离排序；动态场景取排序后的首个有效 POI 作为演示起点，其余有效 POI 作为访问点。若 POI 到最近路网节点的距离超过 150 米，该 POI 会被过滤；有效点不足时，系统返回提示而不是强行吸附。

## 规划与约束

路网由节点和边组成。每条边的基础权重按相邻节点坐标估算距离，再根据边与约束区域的空间关系调整：

| 约束类型 | 当前处理方式 |
| --- | --- |
| `NORMAL` | 距离权重 × 1.0 |
| `SLOW` | 距离权重 × 1.5 |
| `RISK` | 距离权重 × 3.0 |
| `RESTRICTED` | 排除相交边 |
| `TEMPORARY_CLOSED` | 排除相交边 |

目前页面中的“模型加权成本”是图搜索使用的累计权重，不代表货币成本、实际能耗或真实行驶时间；“仿真路径长度”按路线几何坐标估算；“图构建与 A* 耗时”不包括外部 POI 检索和 LLM 请求耗时。

## 技术组成

- **前端**：React 19、TypeScript、Vite、高德地图 JS API
- **后端**：Python、FastAPI、Pydantic
- **空间与图计算**：NetworkX、Shapely
- **外部服务**：高德 Web 服务 API、DeepSeek Chat Completions API
- **部署配置**：Render，配置文件为 `render.yaml`

前后端通过 FastAPI 接口交互。规划算法在后端执行，前端负责输入、地图显示和路线结果呈现。

## 本地运行

### 运行环境

- Python 3.10 或更高版本
- Node.js 22 LTS
- npm

### 1. 配置后端环境

在项目根目录创建虚拟环境并安装依赖：

```bash
python -m venv .venv

# Windows PowerShell
.\\.venv\\Scripts\\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

复制根目录环境变量模板：

```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

根据需要填写：

```dotenv
AMAP_WEB_SERVICE_KEY=你的高德Web服务Key
DEEPSEEK_API_KEY=你的DeepSeek_API_Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

`AMAP_WEB_SERVICE_KEY` 用于动态 POI 搜索；`DEEPSEEK_API_KEY` 用于自然语言关键词提取。使用本地预置场景进行后端规划时，这两个服务端 Key 都不是必需的。

### 2. 配置前端地图

复制 `frontend/.env.example` 为 `frontend/.env`：

```bash
# Windows PowerShell
Copy-Item frontend/.env.example frontend/.env

# macOS / Linux
cp frontend/.env.example frontend/.env
```

填写高德 Web 端（JS API）Key 和安全密钥：

```dotenv
VITE_AMAP_JS_KEY=你的高德Web端JS_API_Key
VITE_AMAP_SECURITY_CODE=你的高德JS_API安全密钥
```

这些 `VITE_` 变量会在 Vite 构建时注入前端页面。不要把真实 Key 提交到 Git 仓库。

### 3. 启动后端与前端

先在项目根目录启动 FastAPI：

```bash
uvicorn backend.main:app --reload --port 8000
```

再打开另一个终端，启动前端开发服务器：

```bash
cd frontend
npm ci
npm run dev
```

按 Vite 输出的本地地址打开页面。开发模式下前端请求 `http://localhost:8000` 的后端接口。

### 4. 运行测试与构建

在项目根目录运行后端测试：

```bash
pytest -q
```

构建前端：

```bash
cd frontend
npm ci
npm run build
```

测试文件位于 `backend/tests/`，覆盖 A* 避开禁行边、约束权重、预置场景可规划性，以及封闭前后路线变化等情形。README 只说明仓库中现有的测试覆盖范围；实际运行结果以本地执行输出为准。

## 主要接口

| 方法 | 接口 | 用途 |
| --- | --- | --- |
| `GET` | `/health` | 服务健康检查 |
| `POST` | `/api/missions/plan` | 根据场景 ID 和访问顺序执行规划 |
| `GET` | `/api/missions/plan_dynamic` | 通过 POI 关键词构建动态场景并规划 |
| `POST` | `/api/missions/ai_plan` | 提取自然语言中的 POI 关键词后规划 |
| `GET` | `/api/missions/preset_plan` | 读取本地张江预置场景并规划 |
| `POST` | `/api/missions/replan` | 加入临时封闭多边形后重新规划 |

## 目前的边界

Map2Mission 关注的是空间图上的任务级路径规划和约束变化演示。当前版本仍有明确限制：

- 路网由高德**驾车**导航折线采样构建，并非面向配送机器人的步行或骑行网络；图使用无向 `Graph`，没有完整表达单行方向、转向限制和道路设施属性。
- 采样路点和折线构成的是张江附近的局部路网骨架，不代表完整覆盖张江所有道路。节点合并、折线采样和最大连通分量筛选也可能改变局部拓扑。
- 多站点访问顺序由输入场景给定，A* 只求解相邻访问点之间的路径，不负责 TSP/VRP 意义上的全局访问顺序优化。
- 临时封闭测试从演示任务起点重新计算整条任务路线，不包含机器人实时定位、当前速度、剩余任务状态或真实运动控制。
- 当前没有真实机器人试运行，也没有对通行合法性、避障安全性或配送效率作实地验证。

因此，页面中的绕行结果应理解为：在当前简化图结构和模拟约束下，A* 能够避开指定封闭区域并给出替代路径。它不是实际道路通行许可或机器人导航安全证明。

## 数据来源与使用说明

- 高德开放平台 Web 服务：用于 POI 关键词检索，以及生成当前预置路网时获取驾车路径折线参考。相关使用应遵守高德开放平台的服务协议和数据使用规则。
- 本地场景文件：`backend/data/scenarios/zhangjiang_demo.json` 与 `backend/data/scenarios/zhangjiang_road_graph.json`。
- 路网生成脚本：`scripts/build_zhangjiang_real_roads.py`。

当前仓库没有声明统一的 MIT 许可证；README 不将高德返回或衍生数据视为可任意再分发的开放数据。使用、保存或对外发布第三方服务数据前，应先核对对应平台的授权范围。

## 参考文档

- [高德地图 Web 服务 API：搜索 POI](https://lbs.amap.com/api/webservice/guide/api-advanced/search)
- [高德地图 Web 服务 API：路径规划](https://lbs.amap.com/api/webservice/guide/api/direction)
- [NetworkX：`astar_path`](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.astar.astar_path.html)
- [Shapely：`intersects`](https://shapely.readthedocs.io/en/stable/reference/shapely.intersects.html)
