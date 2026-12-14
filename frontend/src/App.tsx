import { useEffect, useRef, useState } from 'react';
import './App.css';

// 修复：自动判断本地环境or线上Render环境
const API_BASE = import.meta.env.DEV ? 'http://localhost:8000' : '';

function App() {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<any>(null);
  
  const [textPrompt, setTextPrompt] = useState("帮我找几家星巴克，我要去送快递");
  const [keyword, setKeyword] = useState("星巴克");
  const [loading, setLoading] = useState(false);
  const [routeData, setRouteData] = useState<any>(null);

  useEffect(() => {
    if (!mapRef.current || mapInstance.current) return;
    const map = new window.AMap.Map(mapRef.current, {
      zoom: 14,
      center: [121.60, 31.20],
      viewMode: '3D',
      mapStyle: 'amap://styles/normal',
    });
    mapInstance.current = map;
  }, []);

  const renderRoute = (geometry: number[][], color = "#3366FF") => {
    if (!mapInstance.current || !geometry || geometry.length === 0) return;
    const map = mapInstance.current;

    const polyline = new window.AMap.Polyline({
      path: geometry,
      strokeColor: color,
      strokeWeight: 8,
      strokeOpacity: 0.9,
      lineJoin: 'round',
      showDir: true,
    });
    map.add(polyline);

    const startCoord = geometry[0];
    const endCoord = geometry[geometry.length - 1];

    new window.AMap.Marker({
      position: startCoord,
      icon: new window.AMap.Icon({ size: new window.AMap.Size(24, 34), image: '//a.amap.com/jsapi_demos/static/demo-center/icons/poi-marker-red.png' }),
      label: { content: "起点", direction: 'top' }
    }).setMap(map);

    new window.AMap.Marker({
      position: endCoord,
      icon: new window.AMap.Icon({ size: new window.AMap.Size(24, 34), image: '//a.amap.com/jsapi_demos/static/demo-center/icons/poi-marker-default.png' }),
      label: { content: "终点", direction: 'top' }
    }).setMap(map);

    map.setFitView();
  };

  const handleAIPlan = async () => {
    if (!mapInstance.current) return;
    setLoading(true);
    try {
      // 使用 API_BASE
      const res = await fetch(`${API_BASE}/api/missions/ai_plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: textPrompt })
      });
      
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "未知后端错误");
      }
      
      const data = await res.json();
      if (data.geometry && data.geometry.length > 0) {
        mapInstance.current.clearMap(); 
        setRouteData(data);
        // 简单提取关键词用于重规划（根据你的大模型返回情况可调整）
        if (textPrompt.includes("星巴克")) setKeyword("星巴克");
        else if (textPrompt.includes("医院")) setKeyword("医院");
        else if (textPrompt.includes("商场")) setKeyword("商场");
        
        renderRoute(data.geometry, "#3366FF");
      } else {
        alert("后端没有报错，但返回的路径为空。");
      }
    } catch (error: any) {
      alert(`❌ AI 规划失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReplan = async () => {
    if (!mapInstance.current || !routeData || routeData.geometry.length < 2) return;
    setLoading(true);

    try {
      const midIndex = Math.floor(routeData.geometry.length * 0.33);
      const center = routeData.geometry[midIndex];
      const delta = 0.0001; 
      const closedPolygon = [
        [center[0] - delta, center[1] - delta],
        [center[0] + delta, center[1] - delta],
        [center[0] + delta, center[1] + delta],
        [center[0] - delta, center[1] + delta]
      ];

      // 使用 API_BASE
      const res = await fetch(`${API_BASE}/api/missions/replan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          keyword: keyword,
          closed_polygon: closedPolygon
        })
      });
      
      if (!res.ok) throw new Error("重规划失败");
      
      const data = await res.json();
      if (data.geometry && data.geometry.length > 0) {
        mapInstance.current.clearMap(); 
        renderRoute(data.geometry, "#00FF00");
        
        const polygon = new window.AMap.Polygon({
          path: closedPolygon,
          fillColor: "#FF0000",
          fillOpacity: 0.5,
          strokeColor: "#FF0000",
          strokeWeight: 2
        });
        mapInstance.current.add(polygon);
        
        setRouteData(data);
        alert("✅ 重新规划成功！路线已从辅路绕过红区。");
      }
    } catch (error: any) {
      alert(`❌ 重规划失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <div className="sidebar">
        <h2>Map2Mission</h2>
        <p className="subtitle">大模型驱动的空间任务编排</p>
        
        <div className="input-group">
          <label>输入自然语言任务（交给 LLM 解析）:</label>
          <textarea 
            value={textPrompt} 
            onChange={(e) => setTextPrompt(e.target.value)} 
            rows={3}
            style={{ padding: '10px', borderRadius: '6px', background: '#2a2a40', color: 'white', border: '1px solid #555', outline: 'none', resize: 'none' }}
          />
        </div>

        <button onClick={handleAIPlan} disabled={loading || !textPrompt}>
          {loading ? "AI 解析与计算中..." : "1. AI 生成任务路线"}
        </button>

        <button 
          onClick={handleReplan} 
          disabled={loading}
          style={{ marginTop: '10px', background: '#ff4d4f', color: 'white' }}
        >
          {loading ? "重规划中..." : "2. 模拟道路临时封闭"}
        </button>

        <div className="tips">
          <p>💡 架构说明：</p>
          <p>1. LLM 解析意图，提取 POI 关键词。</p>
          <p>2. 高德 API 获取真实 POI 与路网。</p>
          <p>3. 约束感知 A* 计算初始路径。</p>
          <p>4. 突发封路，A* 自动绕行辅路。</p>
        </div>
      </div>

      <div className="map-container" ref={mapRef}></div>
    </div>
  );
}

export default App;