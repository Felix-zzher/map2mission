from fastapi import APIRouter, HTTPException
from backend.models.mission import MissionRequest, TextRequest, ReplanRequest
from backend.models.route import RouteResult
from backend.services.routing_service import plan_mission, plan_dynamic_mission
from backend.services.scenario_loader import load_scenario
from backend.services.scenario_builder import build_scenario_from_amap
from backend.integrations.llm.provider import LLMProvider
import traceback

router = APIRouter()

# 1. 基础规划接口（保留）
@router.get("/missions/plan_dynamic", response_model=RouteResult)
def plan_dynamic(keyword: str = "张江人工智能岛"):
    try:
        return plan_dynamic_mission(keyword)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))

# 2. LLM 自然语言解析并直接规划 (新增：一站式 AI 接口)
@router.post("/missions/ai_plan", response_model=RouteResult)
def ai_plan(request: TextRequest):
    try:
        provider = LLMProvider()
        # 让 LLM 提取文本里的核心地点词
        keyword = provider.extract_poi_keyword(request.text)
        print(f"LLM 提取到的搜索关键词: {keyword}")
        
        # 拿着关键词去高德规划
        return plan_dynamic_mission(keyword)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))

# 3. 重规划接口
@router.post("/missions/replan", response_model=RouteResult)
def replan(req: ReplanRequest):
    try:
        scenario = build_scenario_from_amap(req.keyword)
        if req.closed_polygon:
            scenario.constraints.append({
                "id": "c-temporary_closed",
                "type": "RESTRICTED",
                "polygon": req.closed_polygon
            })
        delivery_order = [dp.id for dp in scenario.delivery_points]
        mission = MissionRequest(scenario_id=scenario.id, delivery_order=delivery_order)
        return plan_mission(scenario, mission)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))