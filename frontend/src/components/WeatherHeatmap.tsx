import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import type { WeatherGridPoint } from '../types';

interface WeatherHeatmapProps {
  map: L.Map | null;
  heatmapData: WeatherGridPoint[];
  loadWeight: number;
}

type RGB = [number, number, number];

const COLOR_STOPS: [number, RGB][] = [
  [0, [134, 239, 172]],
  [0.28, [34, 197, 94]],
  [0.48, [234, 179, 8]],
  [0.68, [249, 115, 22]],
  [0.86, [220, 38, 38]],
  [1, [127, 29, 29]],
];

function colorForIntensity(t: number): [number, number, number, number] {
  const x = Math.min(1, Math.max(0, t));
  let i = 0;
  while (i < COLOR_STOPS.length - 1 && COLOR_STOPS[i + 1][0] < x) i += 1;
  const [t0, c0] = COLOR_STOPS[i];
  const [t1, c1] = COLOR_STOPS[Math.min(i + 1, COLOR_STOPS.length - 1)];
  const u = t1 === t0 ? 0 : (x - t0) / (t1 - t0);
  const r = Math.round(c0[0] + (c1[0] - c0[0]) * u);
  const g = Math.round(c0[1] + (c1[1] - c0[1]) * u);
  const b = Math.round(c0[2] + (c1[2] - c0[2]) * u);
  const alpha = Math.round(255 * (0.4 + 0.45 * x));
  return [r, g, b, alpha];
}

// Max-intensity corridor layer. leaflet.heat adds overlapping kernels, so a
// calm corridor and a windy one both saturate to the same red. This keeps the
// strongest nearby sample, so the colour tracks the forecast hour.
const CorridorHeatLayer = L.Layer.extend({
  initialize(this: { _points: [number, number, number][] }, points: [number, number, number][]) {
    this._points = points;
  },
  onAdd(this: any, map: L.Map) {
    this._map = map;
    const canvas = document.createElement('canvas');
    canvas.className = 'leaflet-heatmap-layer leaflet-layer';
    this._canvas = canvas;
    map.getPanes().overlayPane?.appendChild(canvas);
    this._draw = () => this._paint();
    map.on('moveend zoom viewreset resize', this._draw);
    this._paint();
  },
  onRemove(this: any, map: L.Map) {
    map.off('moveend zoom viewreset resize', this._draw);
    this._canvas.remove();
  },
  _paint(this: any) {
    const map = this._map;
    const canvas = this._canvas;
    const size = map.getSize();
    const origin = map.containerPointToLayerPoint([0, 0]);
    L.DomUtil.setPosition(canvas, origin);
    canvas.width = size.x;
    canvas.height = size.y;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, size.x, size.y);

    const lat = map.getCenter().lat;
    const metersPerPixel =
      (40075016.686 * Math.cos((lat * Math.PI) / 180)) / (256 * 2 ** map.getZoom());
    const radius = Math.max(16, Math.min(42, 32000 / metersPerPixel));
    const width = size.x;
    const height = size.y;
    const grid = new Float32Array(width * height);

    for (const [latP, lonP, intensity] of this._points) {
      const shown = Math.max(intensity, 0.08);
      const pt = map.latLngToContainerPoint([latP, lonP]);
      const minX = Math.max(0, Math.floor(pt.x - radius));
      const maxX = Math.min(width - 1, Math.ceil(pt.x + radius));
      const minY = Math.max(0, Math.floor(pt.y - radius));
      const maxY = Math.min(height - 1, Math.ceil(pt.y + radius));
      const r2 = radius * radius;
      for (let y = minY; y <= maxY; y += 1) {
        const dy = y - pt.y;
        for (let x = minX; x <= maxX; x += 1) {
          const dx = x - pt.x;
          const dist2 = dx * dx + dy * dy;
          if (dist2 > r2) continue;
          const falloff = 1 - Math.sqrt(dist2) / radius;
          const value = shown * (0.45 + 0.55 * falloff);
          const idx = y * width + x;
          if (value > grid[idx]) grid[idx] = value;
        }
      }
    }

    const image = ctx.createImageData(width, height);
    const pixels = image.data;
    for (let i = 0; i < grid.length; i += 1) {
      const t = grid[i];
      if (t < 0.04) continue;
      const [r, g, b, a] = colorForIntensity(t);
      const offset = i * 4;
      pixels[offset] = r;
      pixels[offset + 1] = g;
      pixels[offset + 2] = b;
      pixels[offset + 3] = a;
    }
    ctx.putImageData(image, 0, 0);
  },
});

export default function WeatherHeatmap({
  map,
  heatmapData,
  loadWeight,
}: WeatherHeatmapProps) {
  const [currentHour, setCurrentHour] = useState(0);
  const [isVisible, setIsVisible] = useState(true);
  const [metric, setMetric] = useState<'risk' | 'wind' | 'rain' | 'snow'>('risk');
  const heatLayerRef = useRef<any>(null);

  useEffect(() => {
    if (!map || !heatmapData || heatmapData.length === 0) return;

    if (heatLayerRef.current) {
      map.removeLayer(heatLayerRef.current);
    }

    if (!isVisible) return;

    const hourData = heatmapData.filter((point) => point.hour_offset === currentHour);

    const heatPoints: [number, number, number][] = hourData.map((point) => {
      // Scale to the range drivers actually see. Dividing by 55 mph crushed
      // 5–25 mph into the same green band, so the slider looked frozen.
      let intensity = 0;
      if (metric === 'risk') {
        const windRisk = point.wind_speed / 28;
        const rainRisk = point.rain / 0.4;
        const snowRisk = point.snow / 0.4;
        intensity = Math.max(windRisk, rainRisk, snowRisk);
      } else if (metric === 'wind') {
        intensity = point.wind_speed / 28;
      } else if (metric === 'rain') {
        intensity = point.rain / 0.4;
      } else if (metric === 'snow') {
        intensity = point.snow / 0.4;
      }

      intensity = Math.min(Math.max(intensity, 0), 1);
      return [point.lat, point.lon, intensity];
    });

    // Remove old layer if exists
    if (heatLayerRef.current && map) {
      map.removeLayer(heatLayerRef.current);
      heatLayerRef.current = null;
    }

    if (heatPoints.length > 0) {
      try {
        const Layer = CorridorHeatLayer as unknown as new (points: [number, number, number][]) => L.Layer;
        const layer = new Layer(heatPoints);
        layer.addTo(map);
        heatLayerRef.current = layer;
      } catch (error) {
        console.error('Failed to create heat layer:', error);
      }
    }

    return () => {
      if (heatLayerRef.current && map) {
        map.removeLayer(heatLayerRef.current);
      }
    };
  }, [map, heatmapData, currentHour, isVisible, metric, loadWeight]);

  if (!heatmapData || heatmapData.length === 0) return null;

  const maxHour = Math.max(...heatmapData.map((p) => p.hour_offset));
  
  const forecastTime = heatmapData.find((p) => p.hour_offset === currentHour)?.timestamp;
  const forecastDate = forecastTime ? new Date(forecastTime) : null;
  const forecastDisplay = forecastDate 
    ? forecastDate.toLocaleString('en-US', { 
        month: 'short', 
        day: 'numeric', 
        hour: 'numeric', 
        minute: '2-digit',
        timeZoneName: 'short'
      })
    : `+${currentHour}h`;

  return (
    <div className="heatmap-controls">
      <div className="heatmap-header">
        <h4>Weather Forecast</h4>
        <label className="toggle-switch">
          <input
            type="checkbox"
            checked={isVisible}
            onChange={(e) => setIsVisible(e.target.checked)}
          />
          <span className="toggle-slider"></span>
        </label>
      </div>

      {isVisible && (
        <>
          <div className="metric-selector">
            <button
              className={metric === 'risk' ? 'active' : ''}
              onClick={() => setMetric('risk')}
            >
              Overall Risk
            </button>
            <button
              className={metric === 'wind' ? 'active' : ''}
              onClick={() => setMetric('wind')}
            >
              Wind
            </button>
            <button
              className={metric === 'rain' ? 'active' : ''}
              onClick={() => setMetric('rain')}
            >
              Rain
            </button>
            <button
              className={metric === 'snow' ? 'active' : ''}
              onClick={() => setMetric('snow')}
            >
              Snow
            </button>
          </div>

          <div className="hour-slider">
            <label>
              <span className="forecast-label">Forecast Time:</span>
              <span className="forecast-time">{forecastDisplay}</span>
            </label>
            <input
              type="range"
              min="0"
              max={maxHour}
              value={currentHour}
              onChange={(e) => setCurrentHour(Number(e.target.value))}
              className="slider"
            />
            <div className="slider-labels">
              <span>Now</span>
              <span>+{maxHour}h</span>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
