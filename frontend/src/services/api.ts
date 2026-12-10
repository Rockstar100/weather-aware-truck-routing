import type {
  RouteRequest,
  RouteAnalysisResponse,
  WeatherHeatmapResponse,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000/api' : '/api');

export async function analyzeRoutes(
  request: RouteRequest
): Promise<RouteAnalysisResponse> {
  const response = await fetch(`${API_BASE_URL}/analyze/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Failed to analyze routes');
  }

  return response.json();
}

export async function getWeatherHeatmap(bounds: {
  min_lat: number;
  max_lat: number;
  min_lon: number;
  max_lon: number;
}): Promise<WeatherHeatmapResponse> {
  const response = await fetch(`${API_BASE_URL}/heatmap/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(bounds),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Failed to get weather heatmap');
  }

  return response.json();
}
