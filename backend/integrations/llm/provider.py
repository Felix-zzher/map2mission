import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()


class LLMProvider:
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

    def parse_mission_intent(self, text: str) -> dict:
        if not self.api_key:
            raise RuntimeError("未配置 DEEPSEEK_API_KEY，无法解析自然语言任务")

        system_prompt = """
        你是一个园区配送机器人的任务解析器。只输出严格 JSON，不要输出 markdown。
        已知配送点 ID：
        dp-001 = A栋
        dp-002 = B栋
        dp-003 = C栋
        输出格式：
        {
            "scenario_id": "zhangjiang_demo",
            "delivery_order": ["dp-001", "dp-002"],
            "warnings": []
        }
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30.0,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            raise RuntimeError(f"LLM 任务解析失败: {str(e)}")

    def extract_poi_keyword(self, text: str) -> str:
        """
        仅负责从自然语言中提取高德 POI 搜索关键词。
        失败必须显式抛错，不静默伪装成功。
        """
        if not self.api_key:
            raise RuntimeError(
                "未配置 DEEPSEEK_API_KEY，无法执行自然语言关键词提取。请使用“预置张江离线场景”。"
            )

        prompt = f"""
        用户想给张江科技园的小型配送任务安排路线。
        请从下面这句话中提取最适合去高德地图搜索的【场所关键词】（例如：星巴克、咖啡、便利店、快递柜、医院）。
        只输出关键词本身，不要标点、不要解释。
        用户说："{text}"
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        }
        try:
            res = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=15.0,
            )
            res.raise_for_status()
            keyword = res.json()["choices"][0]["message"]["content"].strip()
            keyword = keyword.strip("\"'“”‘’。.,， ")
            if not keyword:
                raise RuntimeError("LLM 未返回有效关键词")
            return keyword
        except Exception as e:
            raise RuntimeError(f"LLM 关键词提取失败: {str(e)}")