import os
import httpx
from dotenv import load_dotenv

load_dotenv()

AMAP_KEY = os.getenv("AMAP_WEB_SERVICE_KEY")
BASE_URL = "https://restapi.amap.com/v3"

class AMapAdapter:
    def __init__(self):
        if not AMAP_KEY:
            raise ValueError("未找到 AMAP_WEB_SERVICE_KEY，请检查 .env 文件")

    def search_poi(self, keywords: str, city: str = "上海", limit: int = 3):
        url = f"{BASE_URL}/place/text"
        params = {
            "key": AMAP_KEY,
            "keywords": keywords,
            "city": city,
            "offset": limit,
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
                results.append({
                    "id": poi["id"],
                    "name": poi["name"],
                    "lng": lng,
                    "lat": lat
                })
            return results
        except Exception as e:
            print(f"请求高德POI失败: {e}")
            return []

    def get_driving_path(self, origin_lng: float, origin_lat: float, dest_lng: float, dest_lat: float):
        url = f"{BASE_URL}/direction/driving"
        params = {
            "key": AMAP_KEY,
            "origin": f"{origin_lng},{origin_lat}",
            "destination": f"{dest_lng},{dest_lat}",
            "strategy": 0 
        }
        try:
            response = httpx.get(url, params=params, timeout=10.0)
            data = response.json()
            
            if data.get("status") != "1" or not data.get("route", {}).get("paths"):
                print(f"⚠️ 高德未返回路线信息: {data.get('info')}")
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