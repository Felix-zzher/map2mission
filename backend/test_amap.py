from backend.integrations.amap.client import AMapAdapter

def main():
    print("正在测试高德 POI 搜索...")
    adapter = AMapAdapter()
    
    # 搜索张江附近的“咖啡”店
    pois = adapter.search_poi("咖啡", city="上海")
    
    if not pois:
        print("没搜到结果，或者API调用失败。")
        return

    print(f"成功获取到 {len(pois)} 条真实数据：\n")
    for p in pois:
        print(f"名称: {p['name']}")
        print(f"地址: {p['address']}")
        print(f"坐标: {p['lng']}, {p['lat']}")
        print("-" * 30)

if __name__ == "__main__":
    main()