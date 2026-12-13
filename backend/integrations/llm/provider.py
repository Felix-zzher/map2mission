import os
import httpx
import json
from dotenv import load_dotenv

load_dotenv()

class LLMProvider:
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        
    def parse_mission_intent(self, text: str) -> dict:
        """调用大模型将自然语言转为 Mission JSON"""
        if not self.api_key:
            raise ValueError("未配置 LLM API KEY，请检查 .env 文件")

        system_prompt = """
        你是一个园区配送机器人的任务解析器。请把用户的自然语言转换为严格的 JSON 格式。
        已知配送点 ID 映射：
        dp-001 = A栋
        dp-002 = B栋
        dp-003 = C栋
        
        你必须且只能输出 JSON，不要输出任何 markdown 标记或其他文字。
        格式要求：
        {
            "scenario_id": "zhangjiang_demo",
            "delivery_order": ["dp-001", "dp-002"],
            "warnings": []
        }
        """

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text}
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        }

        try:
            response = httpx.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=30.0)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            return json.loads(content)
        except Exception as e:
            raise RuntimeError(f"LLM 解析失败: {str(e)}")

    # ====== 下面是新增的提取关键词方法 ======
    def extract_poi_keyword(self, text: str) -> str:
        """让 LLM 从自然语言中提取用于高德搜索的关键词（例如：咖啡、商场、医院）"""
        if not self.api_key:
            return "咖啡"  # 没 Key 时默认兜底

        prompt = f"""
        用户想给机器人安排一个配送任务。请从下面这句话中，提取出最适合去高德地图搜索的【场所关键词】（比如：咖啡、便利店、医院、地铁站、商场）。
        只输出这个词，不要输出任何标点符号或其他文字。
        用户说："{text}"
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}", 
            "Content-Type": "application/json"
        }
        payload = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        }
        try:
            res = httpx.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=15.0)
            keyword = res.json()["choices"][0]["message"]["content"].strip()
            return keyword
        except Exception as e:
            print(f"LLM 提取关键词失败: {e}")
            return "咖啡"