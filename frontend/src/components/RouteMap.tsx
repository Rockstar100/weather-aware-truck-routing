import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { RouteAnalysisResponse } from '../types';
import { RISK_COLORS } from '../types';
import WeatherHeatmap from './WeatherHeatmap';
import { ErrorBoundary } from './ErrorBoundary';

interface RouteMapProps {
  analysis: RouteAnalysisResponse;
  selectedRouteIndex: number | null;
  loadWeight: number;
}

export default function RouteMap({
  analysis,
  selectedRouteIndex,
  loadWeight,
}: RouteMapProps) {
  const mapRef = useRef<L.Map | null>(null);
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const routeLayersRef = useRef<L.LayerGroup[]>([]);
  const checkpointLayersRef = useRef<L.LayerGroup[]>([]);
  const [mapReady, setMapReady] = useState(false);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapRef.current) {
      mapRef.current = L.map(mapContainerRef.current, {
        center: [39.8283, -98.5795],
        zoom: 4,
      });

      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(mapRef.current);

      setMapReady(true);
    }

    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        setMapReady(false);
      }
    };
  }, []);

  useEffect(() => {
    if (!mapRef.current || !analysis) return;

    // Force map to recalculate size (important for mobile)
    mapRef.current.invalidateSize();

    routeLayersRef.current.forEach((layer) => layer.remove());
    checkpointLayersRef.current.forEach((layer) => layer.remove());
    routeLayersRef.current = [];
    checkpointLayersRef.current = [];

    const bounds = L.latLngBounds([]);

    analysis.routes.forEach((route, routeIndex) => {
      const isSelected =
        selectedRouteIndex === null || selectedRouteIndex === routeIndex;

      const routeLayer = L.layerGroup();
      const checkpointLayer = L.layerGroup();

      const coordinates = route.geometry.coordinates.map(
        (coord) => [coord[1], coord[0]] as [number, number]
      );

      const routeColors = ['#007bff', '#28a745', '#ff6b6b'];
      const lineColor = routeColors[routeIndex % routeColors.length];

      L.polyline(coordinates, {
        color: lineColor,
        weight: isSelected ? 6 : 5,
        opacity: isSelected ? 1 : 0.75,
      }).addTo(routeLayer);

      coordinates.forEach((coord) => bounds.extend(coord));

      if (isSelected) {
        const checkpointStep = route.checkpoints.length > 30 ? 2 : 1;
        route.checkpoints.forEach((checkpoint, idx) => {
          if (idx % checkpointStep !== 0 && idx !== 0 && idx !== route.checkpoints.length - 1) {
            return;
          }
          
          const riskLevel = checkpoint.risk_level || 1;
          const markerColor = RISK_COLORS[riskLevel as keyof typeof RISK_COLORS];

          const marker = L.circleMarker([checkpoint.lat, checkpoint.lon], {
            radius: 5,
            fillColor: markerColor,
            fillOpacity: 0.8,
            color: '#fff',
            weight: 1.5,
          });

          const eta = new Date(checkpoint.eta);
          const popupContent = `
            <div class="checkpoint-popup">
              <h4>Checkpoint ${checkpoint.id + 1}</h4>
              <p><strong>Distance:</strong> ${checkpoint.distance_miles.toFixed(
                1
              )} mi</p>
              <p><strong>ETA:</strong> ${eta.toLocaleString()}</p>
              <p><strong>Risk:</strong> ${checkpoint.risk_level_name || 'N/A'}</p>
              ${checkpoint.risk_reason ? `<p class="risk-reason">${checkpoint.risk_reason}</p>` : ''}
            </div>
          `;

          marker.bindPopup(popupContent);
          marker.addTo(checkpointLayer);
        });
      }

      routeLayer.addTo(mapRef.current!);
      checkpointLayer.addTo(mapRef.current!);
      routeLayersRef.current.push(routeLayer);
      checkpointLayersRef.current.push(checkpointLayer);
    });

    L.marker([analysis.origin.lat, analysis.origin.lon], {
      icon: L.divIcon({
        className: 'custom-marker',
        html: '<div class="marker-icon origin-marker">🚚</div>',
        iconSize: [30, 30],
      }),
    })
      .bindPopup(`<strong>Origin</strong><br/>${analysis.origin.display_name}`)
      .addTo(mapRef.current);

    L.marker([analysis.destination.lat, analysis.destination.lon], {
      icon: L.divIcon({
        className: 'custom-marker',
        html: '<div class="marker-icon dest-marker">🏁</div>',
        iconSize: [30, 30],
      }),
    })
      .bindPopup(
        `<strong>Destination</strong><br/>${analysis.destination.display_name}`
      )
      .addTo(mapRef.current);

    bounds.extend([analysis.origin.lat, analysis.origin.lon]);
    bounds.extend([analysis.destination.lat, analysis.destination.lon]);

    const isNarrow = window.innerWidth <= 1200;
    if (isNarrow) {
      mapRef.current.fitBounds(bounds, {
        paddingTopLeft: [12, 168],
        paddingBottomRight: [12, 100],
      });
    } else {
      mapRef.current.fitBounds(bounds, { padding: [48, 48] });
    }
  }, [analysis, selectedRouteIndex]);

  return (
    <div className="route-map-wrapper">
      <div ref={mapContainerRef} className="route-map" />
      {mapReady && analysis.heatmap && (
        <ErrorBoundary fallback={<div className="heatmap-error">Weather heatmap unavailable</div>}>
          <WeatherHeatmap
            map={mapRef.current}
            heatmapData={analysis.heatmap}
            loadWeight={loadWeight}
          />
        </ErrorBoundary>
      )}
      <div className="map-legend">
        <h4>Routes</h4>
        <div className="legend-item">
          <span
            className="legend-color route-line"
            style={{ backgroundColor: '#007bff', height: '3px', width: '20px' }}
          />
          <span>Route 1</span>
        </div>
        <div className="legend-item">
          <span
            className="legend-color route-line"
            style={{ backgroundColor: '#28a745', height: '3px', width: '20px' }}
          />
          <span>Route 2</span>
        </div>
        <div className="legend-item">
          <span
            className="legend-color route-line"
            style={{ backgroundColor: '#ff6b6b', height: '3px', width: '20px' }}
          />
          <span>Route 3</span>
        </div>
        <h4 style={{ marginTop: '0.75rem' }}>Risk Levels</h4>
        <div className="legend-item">
          <span
            className="legend-color"
            style={{ backgroundColor: RISK_COLORS[1] }}
          />
          <span>Low Risk</span>
        </div>
        <div className="legend-item">
          <span
            className="legend-color"
            style={{ backgroundColor: RISK_COLORS[2] }}
          />
          <span>Moderate Risk</span>
        </div>
        <div className="legend-item">
          <span
            className="legend-color"
            style={{ backgroundColor: RISK_COLORS[3] }}
          />
          <span>High Risk</span>
        </div>
        <div className="legend-item">
          <span
            className="legend-color"
            style={{ backgroundColor: RISK_COLORS[4] }}
          />
          <span>Severe Risk</span>
        </div>
        <div className="legend-item">
          <span
            className="legend-color"
            style={{ backgroundColor: RISK_COLORS[5] }}
          />
          <span>No Travel</span>
        </div>
      </div>
    </div>
  );
}
