import { useEffect, useRef, useState } from 'react';
import './App.css';

const API_BASE = import.meta.env.DEV ? 'http://localhost:8000' : '';

interface PoiItem {
  id: string;
  name: string;
  lng: number;
  lat: number;
  role: string;
}

interface RouteData {
  visited_order: string[];
  path: string[];
  geometry: number[][];
  total_cost: number;
  warnings: string[];
  keyword?: string;
  distance_m?: number;
  planning_time_ms?: number;
  constraint_summary?: string[];
  pois?: PoiItem[];
  is_replanned?: boolean;
}

function App() {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<any>(null);

  const [textPrompt, setTextPrompt] = useState('帮我找几家星巴克，我要去送快递');
  const [loading, setLoading] = useState(false);
  const [originalData, setOriginalData] = useState<RouteData | null>(null);
  const [routeData, setRouteData] = useState<RouteData | null>(null);
  const [closedPolygon, setClosedPolygon] = useState<number[][] | null>(null);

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

  const truncateName = (name: string, max = 12) => {
    if (!name) return '';
    return name.length > max ? `${name.slice(0, max)}…` : name;
  };

  const renderScene = (
    original: RouteData | null,
    current: RouteData | null,
    polygon: number[][] | null,
    isReplanned: boolean
  ) => {
    const map = mapInstance.current;
    if (!map || !current || !current.geometry || current.geometry.length === 0) return;

    map.clearMap();
    const overlays: any[] = [];

    // 1. 重规划时保留原始路线（虚线浅蓝）
    if (isReplanned && original && original.geometry.length > 1) {
      const originalLine = new window.AMap.Polyline({
        path: original.geometry,
        strokeColor: '#60a5fa',
        strokeWeight: 6,
        strokeOpacity: 0.65,
        strokeStyle: 'dashed',
        lineJoin: 'round',
        showDir: false,
      });
      map.add(originalLine);
      overlays.push(originalLine);
    }

    // 2. 当前路线：原始蓝色，重规划绿色
    const routeColor = isReplanned ? '#22c55e' : '#3b82f6';
    const routeLine = new window.AMap.Polyline({
      path: current.geometry,
      strokeColor: routeColor,
      strokeWeight: 8,
      strokeOpacity: 0.92,
      lineJoin: 'round',
      showDir: true,
    });
    map.add(routeLine);
    overlays.push(routeLine);

    // 3. 封闭区域红框
    if (polygon && polygon.length > 2) {
      const closedArea = new window.AMap.Polygon({
        path: polygon,
        fillColor: '#ef4444',
        fillOpacity: 0.38,
        strokeColor: '#ef4444',
        strokeWeight: 2,
      });
      map.add(closedArea);
      overlays.push(closedArea);
    }

    // 4. 起点 / 终点 / 真实 POI 标签
    const startCoord = current.geometry[0];
    const endCoord = current.geometry[current.geometry.length - 1];

    const startMarker = new window.AMap.Marker({
      position: startCoord,
      content: `<div class="amap-tag tag-start">配送中心 / 起终点</div>`,
      offset: new window.AMap.Pixel(-52, -34),
    });
    map.add(startMarker);
    overlays.push(startMarker);

    const distStartEnd =
      Math.abs(startCoord[0] - endCoord[0]) + Math.abs(startCoord[1] - endCoord[1]);

    if (distStartEnd > 0.00005) {
      const endMarker = new window.AMap.Marker({
        position: endCoord,
        content: `<div class="amap-tag tag-end">终点</div>`,
        offset: new window.AMap.Pixel(-18, -34),
      });
      map.add(endMarker);
      overlays.push(endMarker);
    }

    if (current.pois && current.pois.length > 0) {
      current.pois
        .filter((p) => p.role === 'delivery')
        .forEach((poi, idx) => {
          const poiMarker = new window.AMap.Marker({
            position: [poi.lng, poi.lat],
            content: `<div class="amap-tag tag-poi">${idx + 1}. ${truncateName(
              poi.name
            )}</div>`,
            offset: new window.AMap.Pixel(-44, -28),
          });
          map.add(poiMarker);
          overlays.push(poiMarker);
        });
    }

    map.setFitView(overlays, false);
  };

  const setPlannedState = (data: RouteData) => {
    setOriginalData(data);
    setRouteData(data);
    setClosedPolygon(null);
    renderScene(data, data, null, false);
  };

  const handleAIPlan = async () => {
    if (!mapInstance.current || !textPrompt.trim()) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/missions/ai_plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: textPrompt }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || '未知后端错误');
      }

      const data: RouteData = await res.json();
      if (data.geometry && data.geometry.length > 0) {
        setPlannedState(data);
      } else {
        alert('后端没有报错，但返回路径为空。');
      }
    } catch (error: any) {
      alert(`AI 规划失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handlePresetPlan = async () => {
    if (!mapInstance.current) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/missions/preset_plan`);
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || '预置场景请求失败');
      }
      const data: RouteData = await res.json();
      setTextPrompt('帮我找几家星巴克，我要去送快递');
      setPlannedState(data);
    } catch (error: any) {
      alert(`预置场景失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReplan = async () => {
    if (
      !mapInstance.current ||
      !originalData ||
      !originalData.geometry ||
      originalData.geometry.length < 3
    ) {
      return;
    }
    setLoading(true);

    try {
      const len = originalData.geometry.length;
      const idx = Math.max(1, Math.min(len - 2, Math.floor(len * 0.35)));
      const center = originalData.geometry[idx];
      const delta = 0.00012;

      const polygon = [
        [center[0] - delta, center[1] - delta],
        [center[0] + delta, center[1] - delta],
        [center[0] + delta, center[1] + delta],
        [center[0] - delta, center[1] + delta],
      ];

      const keyword = originalData.keyword || '星巴克';

      const res = await fetch(`${API_BASE}/api/missions/replan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          keyword,
          closed_polygon: polygon,
        }),
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || '重规划失败');
      }

      const data: RouteData = await res.json();
      if (data.geometry && data.geometry.length > 0) {
        setClosedPolygon(polygon);
        setRouteData(data);
        renderScene(originalData, data, polygon, true);
      } else {
        alert('重规划返回空路径。');
      }
    } catch (error: any) {
      alert(`重规划失败: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    if (mapInstance.current) {
      mapInstance.current.clearMap();
    }
    setOriginalData(null);
    setRouteData(null);
    setClosedPolygon(null);
  };

  const formatMeters = (m?: number) => {
    if (m === undefined || m === null) return '--';
    return m >= 1000 ? `${(m / 1000).toFixed(2)} km` : `${Math.round(m)} m`;
  };

  const isReplanned = Boolean(routeData?.is_replanned);
  const deltaCost =
    originalData && routeData && isReplanned
      ? routeData.total_cost - originalData.total_cost
      : 0;
  const deltaPct =
    originalData && routeData && isReplanned && originalData.total_cost > 0
      ? (deltaCost / originalData.total_cost) * 100
      : 0;
  const deltaDist =
    originalData && routeData && isReplanned && originalData.distance_m && routeData.distance_m
      ? routeData.distance_m - originalData.distance_m
      : 0;

  const statusLabel = !routeData
    ? 'READY'
    : isReplanned
    ? 'REPLANNED'
    : 'PLANNED';

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-title-row">
            <h1>Map2Mission</h1>
            <span className="version-pill">v0.1.0</span>
          </div>
          <p className="subtitle">大模型驱动的空间任务编排与重规划</p>
          <div className="status-row">
            <span className={`status-badge status-${statusLabel.toLowerCase()}`}>
              {statusLabel}
            </span>
            <span className="engine-pill">Deterministic A* Engine</span>
          </div>
        </div>

        <section className="card">
          <div className="card-title">任务输入</div>
          <label className="field-label">自然语言指令（LLM 提取 POI 关键词）</label>
          <textarea
            className="prompt-input"
            value={textPrompt}
            onChange={(e) => setTextPrompt(e.target.value)}
            rows={3}
            placeholder="例如：帮我找几家星巴克，我要去送快递"
          />
          <div className="button-row">
            <button
              className="btn btn-primary"
              onClick={handleAIPlan}
              disabled={loading || !textPrompt.trim()}
            >
              {loading ? '解析计算中...' : 'AI 生成任务路线'}
            </button>
            <button
              className="btn btn-preset"
              onClick={handlePresetPlan}
              disabled={loading}
            >
              预置演示场景
            </button>
          </div>
        </section>

        <section className="card">
          <div className="card-title">动态约束与重规划</div>
          <p className="hint-text">
            在原始路线 35% 处注入临时封闭区（RESTRICTED），触发 A* 主辅路切换重规划。
          </p>
          <div className="button-row">
            <button
              className="btn btn-danger"
              onClick={handleReplan}
              disabled={loading || !originalData}
            >
              {loading ? '重规划中...' : '模拟道路临时封闭'}
            </button>
            <button
              className="btn btn-ghost"
              onClick={handleReset}
              disabled={loading}
            >
              重置视图
            </button>
          </div>
        </section>

        <section className="card result-card">
          <div className="card-title-row">
            <span className="card-title">Mission Result</span>
            {isReplanned && (
              <span className="delta-chip">
                Δ成本 {deltaCost >= 0 ? '+' : ''}
                {deltaCost.toFixed(1)} ({deltaPct >= 0 ? '+' : ''}
                {deltaPct.toFixed(1)}%)
              </span>
            )}
          </div>

          <div className="metrics-grid">
            <div className="metric">
              <div className="metric-label">总成本 total_cost</div>
              <div className="metric-value">
                {routeData ? routeData.total_cost.toFixed(1) : '--'}
              </div>
            </div>
            <div className="metric">
              <div className="metric-label">路径长度</div>
              <div className="metric-value">{formatMeters(routeData?.distance_m)}</div>
            </div>
            <div className="metric">
              <div className="metric-label">规划耗时</div>
              <div className="metric-value">
                {routeData?.planning_time_ms !== undefined
                  ? `${routeData.planning_time_ms.toFixed(1)} ms`
                  : '--'}
              </div>
            </div>
            <div className="metric">
              <div className="metric-label">路径增量</div>
              <div className="metric-value">
                {isReplanned
                  ? `${deltaDist >= 0 ? '+' : ''}${Math.round(deltaDist)} m`
                  : '0 m'}
              </div>
            </div>
          </div>

          {(closedPolygon || (routeData?.constraint_summary && routeData.constraint_summary.length > 0)) && (
            <div className="constraint-row">
              <span className="mini-label">约束状态</span>
              <div className="chips">
                {closedPolygon && (
                  <span className="constraint-chip">RESTRICTED ×1（临时封路）</span>
                )}
                {routeData?.constraint_summary?.map((c, i) => (
                  <span key={i} className="constraint-chip">
                    {c}
                  </span>
                ))}
              </div>
            </div>
          )}

          {routeData?.warnings && routeData.warnings.length > 0 && (
            <div className="warnings-box">
              {routeData.warnings.map((w, i) => (
                <div key={i}>⚠ {w}</div>
              ))}
            </div>
          )}
        </section>

        <section className="card legend-card">
          <div className="card-title">图例与架构说明</div>
          <div className="legend-list">
            <div className="legend-item">
              <span className="swatch swatch-original" /> 原始路线（重规划后保留虚线）
            </div>
            <div className="legend-item">
              <span className="swatch swatch-new" /> 重规划绕行路线（绿色）
            </div>
            <div className="legend-item">
              <span className="swatch swatch-closed" /> 临时封闭区 RESTRICTED
            </div>
          </div>
          <p className="hint-text small">
            LLM 仅负责意图与关键词提取；高德 Web API 提供真实 POI 与导航折线；A* + 五级约束 +
            主辅路模型完成确定性规划与重规划。
          </p>
        </section>
      </aside>

      <main className="map-stage">
        <div className="map-overlay-top">
          <div className="overlay-pill">
            <span className="dot dot-blue" />
            原始路线
          </div>
          <div className="overlay-pill">
            <span className="dot dot-green" />
            重规划路线
          </div>
          <div className="overlay-pill">
            <span className="dot dot-red" />
            RESTRICTED 封闭区
          </div>
        </div>
        <div className="map-container" ref={mapRef} />
      </main>
    </div>
  );
}

export default App;