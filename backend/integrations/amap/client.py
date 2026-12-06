import os
import httpx
from dotenv import load_dotenv

# 加载 .env 里的环境变量
load_dotenv()

AMAP_KEY = os.getenv("AMAP_WEB_SERVICE_KEY")
BASE_URL = "https://restapi.amap.com/v3"


class AMapAdapter:
    def __init__(self):
        if not AMAP_KEY:
            raise ValueError("未找到 AMAP_WEB_SERVICE_KEY，请检查 .env 文件")

    def search_poi(self, keywords: str, city: str = "上海", limit: int = 3):
        """
        调用高德 POI 搜索接口
        """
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
                print(f"高德API报错: {data.get('info')}")
                return []

            results = []
            for poi in data.get("pois", []):
                # 高德返回的经纬度格式是 "经度,纬度"
                lng, lat = map(float, poi["location"].split(","))
                results.append({
                    "id": poi["id"],
                    "name": poi["name"],
                    "address": poi["address"] if isinstance(poi["address"], str) else "未知",
                    "lng": lng,
                    "lat": lat
                })
            return results

        except Exception as e:
            print(f"请求高德API失败: {e}")
            return []