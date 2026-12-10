import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import type { WeatherGridPoint } from '../types';
import { RiskClassifier } from '../utils/riskClassifier';

// @ts-ignore - leaflet.heat has no types
import { HeatLayer } from 'leaflet.heat';

interface WeatherHeatmapProps {
  map: L.Map | null;
  heatmapData: WeatherGridPoint[];
  loadWeight: number;
}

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
      let intensity = 0;

      if (metric === 'risk') {
        // Continuous risk score based on weather conditions
        const windRisk = point.wind_speed / 55; // 55mph = severe
        const rainRisk = point.rain / 1.0; // 1.0 in/hr = severe
        const snowRisk = point.snow / 1.0; // 1.0 in/hr = severe
        intensity = Math.max(windRisk, rainRisk, snowRisk);
      } else if (metric === 'wind') {
        intensity = point.wind_speed / 55; // Normalize to 55mph
      } else if (metric === 'rain') {
        intensity = point.rain / 1.0; // Normalize to 1.0 in/hr
      } else if (metric === 'snow') {
        intensity = point.snow / 1.0; // Normalize to 1.0 in/hr
      }

      // Clamp to [0, 1]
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
        const layer = new HeatLayer(heatPoints, {
          radius: 35,
          blur: 45,
          minOpacity: 0.4,
          max: 0.5, // Lower max so low-risk areas still show as soft green
          gradient: {
            0.0: '#00ff00',
            0.3: '#ffff00',
            0.5: '#ff9900',
            0.7: '#ff0000',
            1.0: '#990000',
          },
        });
        // @ts-ignore - HeatLayer extends L.Layer but types are incomplete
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
