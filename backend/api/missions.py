from fastapi import APIRouter, HTTPException
from backend.models.mission import MissionRequest, TextRequest, ReplanRequest
from backend.models.route import RouteResult
from backend.services.routing_service import plan_mission, plan_dynamic_mission
from backend.services.scenario_loader import load_scenario
from backend.services.scenario_builder import build_scenario_from_amap
from backend.integrations.llm.provider import LLMProvider
import traceback

router = APIRouter()

@router.post("/missions/plan", response_model=RouteResult)
def plan(mission: MissionRequest):
    try:
        scenario = load_scenario(mission.scenario_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return plan_mission(scenario, mission)

@router.get("/missions/plan_dynamic", response_model=RouteResult)
def plan_dynamic(keyword: str = "张江人工智能岛"):
    try:
        return plan_dynamic_mission(keyword)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/missions/parse")
def parse_text(request: TextRequest):
    try:
        provider = LLMProvider()
        mission_json = provider.parse_mission_intent(request.text)
        return mission_json
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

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
        # 这行会在你的后端终端里打印出红色的详细报错
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))