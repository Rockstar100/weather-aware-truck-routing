import requests
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from django.core.cache import cache
import hashlib
import json


class GeocodingService:
    """Geocode addresses using Nominatim."""
    
    BASE_URL = "https://nominatim.openstreetmap.org"
    
    @staticmethod
    def geocode(address: str) -> Optional[Dict]:
        """
        Geocode an address to lat/lon.
        Returns dict with lat, lon, display_name or None if not found.
        """
        try:
            response = requests.get(
                f"{GeocodingService.BASE_URL}/search",
                params={
                    'q': address,
                    'format': 'json',
                    'limit': 1
                },
                headers={'User-Agent': 'TruckRoutingApp/1.0'},
                timeout=10
            )
            response.raise_for_status()
            results = response.json()
            
            if results:
                return {
                    'lat': float(results[0]['lat']),
                    'lon': float(results[0]['lon']),
                    'display_name': results[0]['display_name']
                }
            return None
        except Exception as e:
            print(f"Geocoding error: {e}")
            return None


class RoutingService:
    """Get route alternatives using OSRM."""
    
    BASE_URL = "https://router.project-osrm.org"
    
    @staticmethod
    def get_routes(origin: Tuple[float, float], destination: Tuple[float, float], num_routes: int = 3) -> List[Dict]:
        """
        Get route alternatives from origin to destination.
        Returns list of routes with geometry, distance (meters), duration (seconds).
        """
        lat1, lon1 = origin
        lat2, lon2 = destination
        
        try:
            response = requests.get(
                f"{RoutingService.BASE_URL}/route/v1/driving/{lon1},{lat1};{lon2},{lat2}",
                params={
                    'alternatives': 'true',
                    'steps': 'true',
                    'geometries': 'geojson',
                    'overview': 'full'
                },
                timeout=30
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get('code') != 'Ok':
                return []
            
            routes = data.get('routes', [])
            
            if len(routes) < num_routes:
                routes = RoutingService._generate_alternative_routes(
                    origin, destination, routes, num_routes
                )
            
            return routes[:num_routes]
            
        except Exception as e:
            print(f"Routing error: {e}")
            return []
    
    @staticmethod
    def _generate_alternative_routes(
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        existing_routes: List[Dict],
        target_count: int
    ) -> List[Dict]:
        """
        Generate additional route alternatives using waypoints when OSRM returns fewer than requested.
        """
        routes = existing_routes.copy()
        lat1, lon1 = origin
        lat2, lon2 = destination
        
        mid_lat = (lat1 + lat2) / 2
        mid_lon = (lon1 + lon2) / 2
        
        distance = ((lat2 - lat1)**2 + (lon2 - lon1)**2)**0.5
        offset_scale = max(0.3, min(2.0, distance * 0.1))
        
        offsets = [
            (offset_scale, 0),
            (-offset_scale, 0),
            (0, offset_scale),
            (0, -offset_scale),
            (offset_scale * 0.7, offset_scale * 0.7),
            (-offset_scale * 0.7, offset_scale * 0.7),
            (offset_scale * 0.7, -offset_scale * 0.7),
            (-offset_scale * 0.7, -offset_scale * 0.7),
        ]
        
        for offset_lat, offset_lon in offsets:
            if len(routes) >= target_count:
                break
            
            waypoint_lat = mid_lat + offset_lat
            waypoint_lon = mid_lon + offset_lon
            
            try:
                response = requests.get(
                    f"{RoutingService.BASE_URL}/route/v1/driving/{lon1},{lat1};{waypoint_lon},{waypoint_lat};{lon2},{lat2}",
                    params={
                        'geometries': 'geojson',
                        'overview': 'full'
                    },
                    timeout=30
                )
                response.raise_for_status()
                data = response.json()
                
                if data.get('code') == 'Ok' and data.get('routes'):
                    route = data['routes'][0]
                    if not RoutingService._is_duplicate_route(route, routes, threshold=0.1):
                        routes.append(route)
            except:
                continue
        
        return routes
    
    @staticmethod
    def _is_duplicate_route(new_route: Dict, existing_routes: List[Dict], threshold: float = 0.05) -> bool:
        """Check if a route is too similar to existing routes."""
        new_distance = new_route.get('distance', 0)
        new_duration = new_route.get('duration', 0)
        
        for route in existing_routes:
            dist_diff = abs(route.get('distance', 0) - new_distance) / max(new_distance, 1)
            dur_diff = abs(route.get('duration', 0) - new_duration) / max(new_duration, 1)
            
            if dist_diff < threshold and dur_diff < threshold:
                return True
        
        return False


class WeatherService:
    """Get weather forecasts using Open-Meteo."""
    
    BASE_URL = "https://api.open-meteo.com/v1/forecast"
    
    @staticmethod
    def get_weather_batch(coordinates: List[Tuple[float, float, datetime]]) -> List[Dict]:
        """
        Get weather forecasts for multiple coordinates with timestamps.
        Each coordinate is (lat, lon, timestamp).
        Returns list of weather data dicts.
        """
        if not coordinates:
            return []
        
        cache_key = WeatherService._generate_cache_key(coordinates)
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        results = []
        
        batch_size = 10
        for i in range(0, len(coordinates), batch_size):
            batch = coordinates[i:i + batch_size]
            batch_results = WeatherService._fetch_weather_batch(batch)
            results.extend(batch_results)
        
        cache.set(cache_key, results, timeout=3600)
        return results
    
    @staticmethod
    def _fetch_weather_batch(coordinates: List[Tuple[float, float, datetime]]) -> List[Dict]:
        """Fetch weather for a batch of coordinates."""
        results = []
        
        for lat, lon, timestamp in coordinates:
            try:
                response = requests.get(
                    WeatherService.BASE_URL,
                    params={
                        'latitude': lat,
                        'longitude': lon,
                        'hourly': 'temperature_2m,wind_speed_10m,precipitation,rain,snowfall',
                        'temperature_unit': 'fahrenheit',
                        'wind_speed_unit': 'mph',
                        'precipitation_unit': 'inch',
                        'timezone': 'auto',
                        'forecast_days': 3
                    },
                    timeout=10
                )
                response.raise_for_status()
                data = response.json()
                
                weather = WeatherService._extract_weather_at_time(data, timestamp)
                weather['lat'] = lat
                weather['lon'] = lon
                weather['timestamp'] = timestamp.isoformat()
                results.append(weather)
                
            except Exception as e:
                print(f"Weather API error for {lat},{lon}: {e}")
                results.append({
                    'lat': lat,
                    'lon': lon,
                    'timestamp': timestamp.isoformat(),
                    'wind_speed': 0,
                    'rain': 0,
                    'snow': 0,
                    'temperature': 0,
                    'error': True
                })
        
        return results
    
    @staticmethod
    def _extract_weather_at_time(data: Dict, timestamp: datetime) -> Dict:
        """Extract weather data closest to the given timestamp."""
        hourly = data.get('hourly', {})
        times = hourly.get('time', [])
        
        if not times:
            return {
                'wind_speed': 0,
                'rain': 0,
                'snow': 0,
                'temperature': 0,
                'error': True
            }
        
        target_time = timestamp.replace(minute=0, second=0, microsecond=0)
        target_str = target_time.strftime('%Y-%m-%dT%H:%M')
        
        try:
            index = times.index(target_str)
        except ValueError:
            closest_index = 0
            min_diff = float('inf')
            for i, time_str in enumerate(times):
                time_obj = datetime.fromisoformat(time_str)
                diff = abs((time_obj - target_time).total_seconds())
                if diff < min_diff:
                    min_diff = diff
                    closest_index = i
            index = closest_index
        
        wind_speed = hourly.get('wind_speed_10m', [])[index] or 0
        precipitation = hourly.get('precipitation', [])[index] or 0
        rain = hourly.get('rain', [])[index] or 0
        snowfall_cm = hourly.get('snowfall', [])[index] or 0
        temperature = hourly.get('temperature_2m', [])[index] or 0
        
        snow_inch = snowfall_cm / 2.54
        
        return {
            'wind_speed': wind_speed,
            'rain': rain,
            'snow': snow_inch,
            'temperature': temperature,
            'error': False
        }
    
    @staticmethod
    def _generate_cache_key(coordinates: List[Tuple[float, float, datetime]]) -> str:
        """Generate a cache key for a set of coordinates."""
        data_str = json.dumps(
            [(round(lat, 2), round(lon, 2), ts.isoformat()[:13]) for lat, lon, ts in coordinates],
            sort_keys=True
        )
        return f"weather_{hashlib.md5(data_str.encode()).hexdigest()}"
    
    @staticmethod
    def get_weather_grid(bounds: Dict, hours_ahead: List[int], base_time: datetime) -> List[Dict]:
        """
        Get weather grid for heatmap visualization.
        bounds: {'min_lat', 'max_lat', 'min_lon', 'max_lon'}
        hours_ahead: list of hour offsets from base_time (0-48)
        base_time: departure time for the trip
        Returns list of grid points with weather at each time.
        """
        cache_key = f"grid_{bounds['min_lat']:.1f}_{bounds['max_lat']:.1f}_{bounds['min_lon']:.1f}_{bounds['max_lon']:.1f}_{base_time.strftime('%Y%m%d%H')}"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        max_grid_points = 8
        lat_range = bounds['max_lat'] - bounds['min_lat']
        lon_range = bounds['max_lon'] - bounds['min_lon']
        
        lat_count = min(max_grid_points, max(3, int(lat_range / 1.0) + 1))
        lon_count = min(max_grid_points, max(3, int(lon_range / 1.0) + 1))
        
        lats = [bounds['min_lat'] + (lat_range * i / (lat_count - 1)) for i in range(lat_count)]
        lons = [bounds['min_lon'] + (lon_range * i / (lon_count - 1)) for i in range(lon_count)]
        
        hour_sample = [0, 6, 12, 18, 24, 36, 48]
        
        grid_points = []
        for lat in lats:
            for lon in lons:
                for hour in hour_sample:
                    timestamp = base_time + timedelta(hours=hour)
                    grid_points.append((lat, lon, timestamp))
        
        weather_data = WeatherService.get_weather_batch(grid_points)
        
        result = []
        for i, weather in enumerate(weather_data):
            weather_copy = weather.copy()
            hour_idx = i % len(hour_sample)
            weather_copy['hour_offset'] = hour_sample[hour_idx]
            result.append(weather_copy)
        
        cache.set(cache_key, result, timeout=3600)
        return result
