import { useEffect, useRef, useState } from 'react';
import './App.css';

function App() {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<any>(null);
  const [keyword, setKeyword] = useState("咖啡");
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
      title: "起点",
      icon: new window.AMap.Icon({ size: new window.AMap.Size(24, 34), image: '//a.amap.com/jsapi_demos/static/demo-center/icons/poi-marker-red.png' }),
      label: { content: "起点", direction: 'top' }
    }).setMap(map);

    new window.AMap.Marker({
      position: endCoord,
      title: "终点",
      icon: new window.AMap.Icon({ size: new window.AMap.Size(24, 34), image: '//a.amap.com/jsapi_demos/static/demo-center/icons/poi-marker-default.png' }),
      label: { content: "终点", direction: 'top' }
    }).setMap(map);

    map.setFitView();
  };

  const handlePlan = async () => {
    if (!mapInstance.current) return;
    setLoading(true);
    try {
      const res = await fetch(`http://localhost:8000/api/missions/plan_dynamic?keyword=${keyword}`);
      
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "未知后端错误");
      }
      
      const data = await res.json();
      if (data.geometry && data.geometry.length > 0) {
        mapInstance.current.clearMap(); 
        setRouteData(data);
        renderRoute(data.geometry, "#3366FF");
      } else {
        alert("后端没有报错，但返回的路径为空。");
      }
    } catch (error: any) {
      alert(`❌ 生成路线失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReplan = async () => {
    if (!mapInstance.current || !routeData || routeData.geometry.length < 2) return;
    setLoading(true);

    try {
      // 取 1/3 处的点，避开刚好盖住 n_dp1 终点
      const midIndex = Math.floor(routeData.geometry.length * 0.33);
      const center = routeData.geometry[midIndex];
      
      // 红框改小（约 20米宽），只盖住主路，放辅路一条生路
      const delta = 0.0001; 
      const closedPolygon = [
        [center[0] - delta, center[1] - delta],
        [center[0] + delta, center[1] - delta],
        [center[0] + delta, center[1] + delta],
        [center[0] - delta, center[1] + delta]
      ];

      const res = await fetch(`http://localhost:8000/api/missions/replan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          keyword: keyword,
          closed_polygon: closedPolygon
        })
      });
      
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "未知后端错误");
      }
      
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
      } else {
        alert("⚠️ 真实路网中，终点被完全封死，无法规划新路线。");
      }
    } catch (error: any) {
      console.error(error);
      alert(`❌ 重规划失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <div className="sidebar">
        <h2>Map2Mission</h2>
        <p className="subtitle">空间任务编排与部署验证</p>
        
        <div className="input-group">
          <label>搜索真实高德 POI:</label>
          <input type="text" value={keyword} onChange={(e) => setKeyword(e.target.value)} />
        </div>

        <button onClick={handlePlan} disabled={loading || !keyword}>
          {loading ? "计算中..." : "1. 生成真实导航路线"}
        </button>

        <button 
          onClick={handleReplan} 
          disabled={loading}
          style={{ marginTop: '10px', background: '#ff4d4f', color: 'white' }}
        >
          {loading ? "重规划中..." : "2. 模拟真实路段临时封闭"}
        </button>

        <div className="tips">
          <p>💡 演示说明：</p>
          <p>1. 基于高德底层真实路网规划蓝色路线。</p>
          <p>2. 点击封路，在真实街道中心生成红区。</p>
          <p>3. A* 算法在真实路网上计算绿色绕行路线。</p>
        </div>
      </div>

      <div className="map-container" ref={mapRef}></div>
    </div>
  );
}

export default App;