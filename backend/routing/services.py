import time
import requests
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta, timezone
from django.core.cache import cache
import hashlib
import json


def format_utc_timestamp(dt: datetime) -> str:
    """Format datetime as proper UTC ISO string with Z suffix."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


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
        
        if results and not any(item.get('error') for item in results):
            cache.set(cache_key, results, timeout=3600)
        return results
    
    @staticmethod
    def _fetch_weather_batch(coordinates: List[Tuple[float, float, datetime]]) -> List[Dict]:
        """
        Fetch weather for a batch of coordinates using Open-Meteo multi-location API.
        Uses comma-separated lat/lon for efficiency.
        """
        if not coordinates:
            return []
        
        # Group by unique (lat, lon) since multiple timestamps might share coords
        coord_map = {}
        for lat, lon, timestamp in coordinates:
            key = (round(lat, 2), round(lon, 2))
            if key not in coord_map:
                coord_map[key] = []
            coord_map[key].append((lat, lon, timestamp))
        
        unique_coords = list(coord_map.keys())
        
        try:
            # Batch request with comma-separated coordinates
            lats = ','.join(str(lat) for lat, lon in unique_coords)
            lons = ','.join(str(lon) for lat, lon in unique_coords)
            
            data = WeatherService._request_forecast({
                'latitude': lats,
                'longitude': lons,
                'hourly': 'temperature_2m,wind_speed_10m,precipitation,rain,snowfall',
                'temperature_unit': 'fahrenheit',
                'wind_speed_unit': 'mph',
                'precipitation_unit': 'inch',
                'timezone': 'UTC',
                'forecast_days': 3
            })
            
            # Open-Meteo returns array for multi-location, single object for one location
            results = []
            
            if isinstance(data, list):
                # Multi-location array response
                for idx, key in enumerate(unique_coords):
                    if idx >= len(data):
                        # Missing data
                        for orig_lat, orig_lon, timestamp in coord_map[key]:
                            results.append({
                                'lat': orig_lat,
                                'lon': orig_lon,
                                'timestamp': format_utc_timestamp(timestamp),
                                'wind_speed': 0,
                                'rain': 0,
                                'snow': 0,
                                'temperature': 0,
                                'error': True
                            })
                        continue
                    
                    location_data = data[idx]
                    for orig_lat, orig_lon, timestamp in coord_map[key]:
                        weather = WeatherService._extract_weather_at_time(location_data, timestamp)
                        weather['lat'] = orig_lat
                        weather['lon'] = orig_lon
                        weather['timestamp'] = format_utc_timestamp(timestamp)
                        results.append(weather)
            else:
                # Single location object response
                key = unique_coords[0]
                for orig_lat, orig_lon, timestamp in coord_map[key]:
                    weather = WeatherService._extract_weather_at_time(data, timestamp)
                    weather['lat'] = orig_lat
                    weather['lon'] = orig_lon
                    weather['timestamp'] = format_utc_timestamp(timestamp)
                    results.append(weather)
            
            return results
            
        except Exception as e:
            print(f"Weather API batch error: {e}")
            # Return error entries for all coordinates
            results = []
            for lat, lon, timestamp in coordinates:
                results.append({
                    'lat': lat,
                    'lon': lon,
                    'timestamp': format_utc_timestamp(timestamp),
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
        
        target_time = timestamp.replace(minute=0, second=0, microsecond=0, tzinfo=None)
        target_str = target_time.strftime('%Y-%m-%dT%H:%M')
        
        try:
            index = times.index(target_str)
        except ValueError:
            closest_index = 0
            min_diff = float('inf')
            for i, time_str in enumerate(times):
                time_obj = datetime.fromisoformat(time_str).replace(tzinfo=None)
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
    def get_weather_corridor(corridor_points: List[Tuple[float, float]], hours_ahead: List[int], base_time: datetime) -> List[Dict]:
        """
        Get weather data for corridor points at all requested hours.
        corridor_points: list of (lat, lon) tuples
        hours_ahead: list of hour offsets from base_time (0-48)
        base_time: departure time for the trip
        Returns list of weather data with hour_offset for each point-hour combination.
        """
        if base_time.tzinfo is not None:
            base_time = base_time.replace(tzinfo=None)
        
        # Include hash of coordinates to avoid collision between different routes
        coords_str = json.dumps([(round(lat, 1), round(lon, 1)) for lat, lon in corridor_points], sort_keys=True)
        coords_hash = hashlib.md5(coords_str.encode()).hexdigest()[:8]
        cache_key = f"corridor_{coords_hash}_{base_time.strftime('%Y%m%d%H')}"
        cached = cache.get(cache_key)
        if cached:
            return WeatherService._with_departure_timestamps(cached, base_time)
        
        result = []
        
        # Batch with comma-separated coordinates (Open-Meteo supports up to ~100 locations)
        batch_size = 50
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        def fetch_batch(batch_points):
            """Fetch weather for a batch of coordinates in a single API call."""
            lats = ','.join(str(lat) for lat, lon in batch_points)
            lons = ','.join(str(lon) for lat, lon in batch_points)
            
            try:
                data = WeatherService._request_forecast({
                    'latitude': lats,
                    'longitude': lons,
                    'hourly': 'temperature_2m,wind_speed_10m,precipitation,rain,snowfall',
                    'temperature_unit': 'fahrenheit',
                    'wind_speed_unit': 'mph',
                    'precipitation_unit': 'inch',
                    'timezone': 'UTC',
                    'forecast_days': 3
                })
                
                # Open-Meteo returns an ARRAY for multi-location (one object per coord)
                # or a single object for one coord
                batch_result = []
                
                if isinstance(data, list):
                    # Multi-location: array of objects
                    for idx, (lat, lon) in enumerate(batch_points):
                        if idx >= len(data):
                            # Missing data for this location
                            for hour_offset in hours_ahead:
                                timestamp = base_time + timedelta(hours=hour_offset)
                                batch_result.append({
                                    'lat': lat,
                                    'lon': lon,
                                    'timestamp': format_utc_timestamp(timestamp),
                                    'hour_offset': hour_offset,
                                    'wind_speed': 0,
                                    'rain': 0,
                                    'snow': 0,
                                    'temperature': 0,
                                    'error': True
                                })
                            continue
                        
                        location_data = data[idx]
                        hourly = location_data.get('hourly', {})
                        times = hourly.get('time', [])
                        
                        if not times:
                            for hour_offset in hours_ahead:
                                timestamp = base_time + timedelta(hours=hour_offset)
                                batch_result.append({
                                    'lat': lat,
                                    'lon': lon,
                                    'timestamp': format_utc_timestamp(timestamp),
                                    'hour_offset': hour_offset,
                                    'wind_speed': 0,
                                    'rain': 0,
                                    'snow': 0,
                                    'temperature': 0,
                                    'error': True
                                })
                            continue
                        
                        for hour_offset in hours_ahead:
                            timestamp = base_time + timedelta(hours=hour_offset)
                            target_str = timestamp.strftime('%Y-%m-%dT%H:%M')
                            
                            try:
                                time_index = times.index(target_str)
                            except ValueError:
                                # Find closest time
                                time_index = 0
                                min_diff = float('inf')
                                for t_idx, time_str in enumerate(times):
                                    time_obj = datetime.fromisoformat(time_str).replace(tzinfo=None)
                                    diff = abs((time_obj - timestamp).total_seconds())
                                    if diff < min_diff:
                                        min_diff = diff
                                        time_index = t_idx
                            
                            wind_speed = hourly.get('wind_speed_10m', [])[time_index] if time_index < len(hourly.get('wind_speed_10m', [])) else 0
                            rain = hourly.get('rain', [])[time_index] if time_index < len(hourly.get('rain', [])) else 0
                            snowfall_cm = hourly.get('snowfall', [])[time_index] if time_index < len(hourly.get('snowfall', [])) else 0
                            temperature = hourly.get('temperature_2m', [])[time_index] if time_index < len(hourly.get('temperature_2m', [])) else 0
                            
                            batch_result.append({
                                'lat': lat,
                                'lon': lon,
                                'timestamp': format_utc_timestamp(timestamp),
                                'hour_offset': hour_offset,
                                'wind_speed': wind_speed or 0,
                                'rain': rain or 0,
                                'snow': (snowfall_cm or 0) / 2.54,
                                'temperature': temperature or 0,
                                'error': False
                            })
                else:
                    # Single location: single object
                    lat, lon = batch_points[0]
                    hourly = data.get('hourly', {})
                    times = hourly.get('time', [])
                    
                    for hour_offset in hours_ahead:
                        timestamp = base_time + timedelta(hours=hour_offset)
                        target_str = timestamp.strftime('%Y-%m-%dT%H:%M')
                        
                        try:
                            time_index = times.index(target_str)
                        except ValueError:
                            time_index = 0
                            min_diff = float('inf')
                            for t_idx, time_str in enumerate(times):
                                time_obj = datetime.fromisoformat(time_str).replace(tzinfo=None)
                                diff = abs((time_obj - timestamp).total_seconds())
                                if diff < min_diff:
                                    min_diff = diff
                                    time_index = t_idx
                        
                        wind_speed = hourly.get('wind_speed_10m', [])[time_index] if time_index < len(hourly.get('wind_speed_10m', [])) else 0
                        rain = hourly.get('rain', [])[time_index] if time_index < len(hourly.get('rain', [])) else 0
                        snowfall_cm = hourly.get('snowfall', [])[time_index] if time_index < len(hourly.get('snowfall', [])) else 0
                        temperature = hourly.get('temperature_2m', [])[time_index] if time_index < len(hourly.get('temperature_2m', [])) else 0
                        
                        batch_result.append({
                            'lat': lat,
                            'lon': lon,
                            'timestamp': format_utc_timestamp(timestamp),
                            'hour_offset': hour_offset,
                            'wind_speed': wind_speed or 0,
                            'rain': rain or 0,
                            'snow': (snowfall_cm or 0) / 2.54,
                            'temperature': temperature or 0,
                            'error': False
                        })
                
                return batch_result
                
            except Exception as e:
                print(f"Weather API batch error: {e}")
                # Return error entries for all points
                batch_result = []
                for lat, lon in batch_points:
                    for hour_offset in hours_ahead:
                        timestamp = base_time + timedelta(hours=hour_offset)
                        batch_result.append({
                            'lat': lat,
                            'lon': lon,
                            'timestamp': format_utc_timestamp(timestamp),
                            'hour_offset': hour_offset,
                            'wind_speed': 0,
                            'rain': 0,
                            'snow': 0,
                            'temperature': 0,
                            'error': True
                        })
                return batch_result
        
        # Fetch batches in parallel
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = []
            for i in range(0, len(corridor_points), batch_size):
                batch = corridor_points[i:i + batch_size]
                futures.append(executor.submit(fetch_batch, batch))
            
            for future in as_completed(futures):
                result.extend(future.result())
        
        if result and not any(item.get('error') for item in result):
            cache.set(cache_key, result, timeout=3600)
        return result

    @staticmethod
    def _request_forecast(params: Dict):
        """Call Open-Meteo, retrying a failed request once."""
        last_error = None
        for attempt in range(2):
            try:
                response = requests.get(
                    WeatherService.BASE_URL,
                    params=params,
                    timeout=15
                )
                response.raise_for_status()
                return response.json()
            except Exception as error:
                last_error = error
                if attempt == 0:
                    time.sleep(0.5)
        raise last_error

    @staticmethod
    def _with_departure_timestamps(records: List[Dict], base_time: datetime) -> List[Dict]:
        """Keep cached hourly weather, but label it for this departure."""
        shifted = []
        for record in records:
            item = dict(record)
            hour_offset = item.get('hour_offset', 0) or 0
            item['timestamp'] = format_utc_timestamp(base_time + timedelta(hours=hour_offset))
            shifted.append(item)
        return shifted
