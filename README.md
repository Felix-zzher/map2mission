# Map2Mission: From Maps to Robot Missions

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.10+-yellow.svg)
![React](https://img.shields.io/badge/React-18-blue.svg)
![AMap](https://img.shields.io/badge/AMap-Web%20API-green.svg)

> 面向无人配送机器人的空间任务编排与部署验证平台。

## 🌐 在线体验地址
👉 **[点击这里体验 Map2Mission 线上版](<https://map2mission.onrender.com/>)**
*(注：采用 Render 免费版部署，如遇冷启动请耐心等待 30-50 秒)*

## 💡 这是什么？
Map2Mission 将现实世界的地图空间，转化为机器人可以执行、验证、约束和重新规划的任务。
**它不仅是一个导航应用，它还是大模型与确定性空间算法之间的“translator与manager”。**

## 🏗️ 项目架构
本项目采用前后端分离架构：
1. **交互层**：React + Vite + 高德 JS API。
2. **Agent层**：接入 DeepSeek V4.1 flash 大模型，负责提取自然语言中的业务意图与 POI 关键词。
3. **适配层**：高德 Web 服务 API，获取真实物理世界的 POI 与底层路网导航折线。
4. **规划引擎**：基于 NetworkX + Shapely 的确定性 A* 算法，支持五级空间约束（正常/慢行/风险/禁行/临时封闭）与独创的“主辅路双线模型”动态重规划。

## 🚀 核心亮点
- **AI 负责理解，算法负责证明**：LLM 只负责解析意图，不参与生成路线，以此规避大模型空间幻觉。
- **真实路网接入**：轨迹完全基于真实地图路网与交通实时信息生成。
- **动态重规划（Replanning）**：在真实路网中模拟“临时封路”，系统依靠确定性算法生成绿色绕行路线。

## 🛠️ 本地运行指南
### 1. 后端 (FastAPI)
```bash
python -m venv .venv
source .venv/Scripts/activate  # Windows
pip install -r requirements.txt
# 配置 .env 文件 (参考 .env.example)
uvicorn backend.main:app --reload