import traceback
from fastapi import APIRouter, HTTPException
from backend.models.mission import MissionRequest, TextRequest, ReplanRequest
from backend.models.route import RouteResult
from backend.services.routing_service import (
    plan_mission,
    plan_dynamic_mission,
    plan_preset_mission,
)
from backend.services.scenario_loader import load_scenario
from backend.services.scenario_builder import build_scenario_from_amap
from backend.integrations.llm.provider import LLMProvider

router = APIRouter()


@router.post("/missions/plan", response_model=RouteResult)
def plan(mission: MissionRequest):
    try:
        scenario = load_scenario(mission.scenario_id)
        return plan_mission(scenario, mission, keyword=mission.scenario_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/missions/plan_dynamic", response_model=RouteResult)
def plan_dynamic(keyword: str = "咖啡"):
    try:
        return plan_dynamic_mission(keyword)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/missions/ai_plan", response_model=RouteResult)
def ai_plan(request: TextRequest):
    try:
        provider = LLMProvider()
        keyword = provider.extract_poi_keyword(request.text)
        print(f"LLM 提取到的搜索关键词: {keyword}")
        return plan_dynamic_mission(keyword)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/missions/preset_plan", response_model=RouteResult)
def preset_plan():
    try:
        return plan_preset_mission()
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/missions/replan", response_model=RouteResult)
def replan(req: ReplanRequest):
    try:
        warning_extra = None
        if req.keyword in ("zhangjiang_demo_preset", "zhangjiang_demo", "preset"):
            scenario = load_scenario("zhangjiang_demo")
        else:
            try:
                scenario = build_scenario_from_amap(req.keyword)
            except Exception as e:
                scenario = load_scenario("zhangjiang_demo")
                warning_extra = f"重规划回退本地预置场景: {e}"

        if req.closed_polygon and len(req.closed_polygon) >= 3:
            scenario.constraints.append(
                {
                    "id": "c-temporary_closed",
                    "type": "RESTRICTED",
                    "polygon": req.closed_polygon,
                }
            )

        delivery_order = [dp.id for dp in scenario.delivery_points]
        mission = MissionRequest(
            scenario_id=scenario.id,
            delivery_order=delivery_order,
        )
        res = plan_mission(
            scenario,
            mission,
            keyword=req.keyword,
            is_replanned=True,
        )
        if warning_extra:
            res.warnings.append(warning_extra)
        return res
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))