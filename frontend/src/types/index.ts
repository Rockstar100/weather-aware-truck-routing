export interface Location {
  lat: number;
  lon: number;
  display_name: string;
}

export interface Weather {
  lat: number;
  lon: number;
  timestamp: string;
  wind_speed: number;
  rain: number;
  snow: number;
  temperature: number;
  error?: boolean;
}

export interface Checkpoint {
  id: number;
  lat: number;
  lon: number;
  distance_miles: number;
  eta: string;
  weather?: Weather;
  risk_level?: number;
  risk_level_name?: string;
  risk_reason?: string;
}

export interface RiskSummary {
  low_miles: number;
  moderate_miles: number;
  high_miles: number;
  severe_miles: number;
  no_travel_miles: number;
  average_risk: number;
  max_risk: number;
  max_risk_name: string;
}

export interface Route {
  geometry: {
    type: string;
    coordinates: number[][];
  };
  distance_meters: number;
  distance_miles: number;
  duration_seconds: number;
  duration_hours: number;
  checkpoints: Checkpoint[];
  risk_summary: RiskSummary;
}

export interface RouteAnalysisResponse {
  routes: Route[];
  recommended_index: number;
  recommendation_reason: string;
  origin: Location;
  destination: Location;
  heatmap?: WeatherGridPoint[];
  heatmap_bounds?: {
    min_lat: number;
    max_lat: number;
    min_lon: number;
    max_lon: number;
  };
}

export interface RouteRequest {
  origin: string;
  destination: string;
  departure_time: string;
  load_weight: number;
  checkpoint_interval: number;
}

export interface WeatherGridPoint {
  lat: number;
  lon: number;
  timestamp: string;
  wind_speed: number;
  rain: number;
  snow: number;
  temperature: number;
  hour_offset: number;
  error?: boolean;
}

export interface WeatherHeatmapResponse {
  grid: WeatherGridPoint[];
}

export const RISK_COLORS = {
  1: '#28a745',
  2: '#ffc107', 
  3: '#fd7e14',
  4: '#dc3545',
  5: '#6c1e1e',
};

export const ROUTE_COLORS = ['#007bff', '#28a745', '#ff6b6b'];

export const RISK_NAMES = {
  1: 'Low',
  2: 'Moderate',
  3: 'High',
  4: 'Severe',
  5: 'No Travel',
};
