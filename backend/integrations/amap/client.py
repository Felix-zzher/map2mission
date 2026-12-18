import os
import math
import httpx
from dotenv import load_dotenv

load_dotenv()

AMAP_KEY = os.getenv("AMAP_WEB_SERVICE_KEY")
BASE_URL = "https://restapi.amap.com/v3"


def _distance_m(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    mid_lat = (lat1 + lat2) / 2
    dx = (lng2 - lng1) * 111_000 * math.cos(math.radians(mid_lat))
    dy = (lat2 - lat1) * 111_000
    return math.hypot(dx, dy)


class AMapAdapter:
    def __init__(self):
        if not AMAP_KEY:
            raise ValueError("未找到 AMAP_WEB_SERVICE_KEY，请检查 .env 文件")

    def search_poi(
        self,
        keywords: str,
        city: str = "上海",
        limit: int = 6,
        center=(121.599, 31.204),
        radius_m: float = 3000.0,
    ):
        """
        限制在张江科技园中心 radius_m 米范围内搜索 POI。
        """
        url = f"{BASE_URL}/place/text"
        params = {
            "key": AMAP_KEY,
            "keywords": keywords,
            "city": city,
            "citylimit": "true",
            "offset": min(max(limit * 3, 10), 25),
            "page": 1,
            "extensions": "base",
        }
        try:
            response = httpx.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            if data.get("status") != "1":
                return []

            results = []
            for poi in data.get("pois", []):
                lng, lat = map(float, poi["location"].split(","))
                d = _distance_m(lng, lat, center[0], center[1])
                if d <= radius_m:
                    results.append(
                        {
                            "id": poi["id"],
                            "name": poi["name"],
                            "lng": lng,
                            "lat": lat,
                            "distance_m_from_center": round(d, 1),
                        }
                    )

            results.sort(key=lambda x: x["distance_m_from_center"])
            return results[:limit]
        except Exception as e:
            print(f"请求高德POI失败: {e}")
            return []

    def get_driving_path(
        self,
        origin_lng: float,
        origin_lat: float,
        dest_lng: float,
        dest_lat: float,
    ):
        """
        当前版本仅使用驾车折线作为真实导航轨迹参考（非机器人真实步行/骑行路网）。
        未来 Research Edition 再替换为 OSM/Overture 或高德骑行/步行接口。
        """
        url = f"{BASE_URL}/direction/driving"
        params = {
            "key": AMAP_KEY,
            "origin": f"{origin_lng},{origin_lat}",
            "destination": f"{dest_lng},{dest_lat}",
            "strategy": 0,
        }
        try:
            response = httpx.get(url, params=params, timeout=10.0)
            data = response.json()
            if data.get("status") != "1" or not data.get("route", {}).get("paths"):
                print(f"高德未返回路线信息: {data.get('info')}")
                return []

            steps = data["route"]["paths"][0]["steps"]
            path_coords = []
            for step in steps:
                polyline = step["polyline"]
                for coord in polyline.split(";"):
                    lng, lat = map(float, coord.split(","))
                    path_coords.append((lng, lat))
            return path_coords
        except Exception as e:
            print(f"请求高德路线异常: {e}")
            return []