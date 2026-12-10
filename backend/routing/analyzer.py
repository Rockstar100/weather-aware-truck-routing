from typing import List, Dict, Tuple
from datetime import datetime, timedelta, timezone
import math
from .services import GeocodingService, RoutingService, WeatherService
from .risk import RiskClassifier, RiskLevel
from .recommendation import RouteRecommender


class RouteAnalyzer:
    """Main analyzer for route planning with weather risk assessment."""
    
    METERS_TO_MILES = 0.000621371
    
    @staticmethod
    def analyze_routes(
        origin: str,
        destination: str,
        departure_time: datetime,
        load_weight: float,
        checkpoint_interval_miles: float = 25
    ) -> Dict:
        """
        Analyze routes from origin to destination.
        
        Returns dict with:
        - routes: list of analyzed routes with checkpoints
        - recommended_index: index of recommended route
        - recommendation_reason: explanation
        - origin_coords: geocoded origin
        - destination_coords: geocoded destination
        """
        origin_data = GeocodingService.geocode(origin)
        dest_data = GeocodingService.geocode(destination)
        
        if not origin_data or not dest_data:
            return {
                'error': 'Could not geocode origin or destination',
                'origin_found': origin_data is not None,
                'destination_found': dest_data is not None
            }
        
        origin_coords = (origin_data['lat'], origin_data['lon'])
        dest_coords = (dest_data['lat'], dest_data['lon'])
        
        raw_routes = RoutingService.get_routes(origin_coords, dest_coords, num_routes=3)
        
        if not raw_routes:
            return {
                'error': 'No routes found',
                'origin': origin_data,
                'destination': dest_data
            }
        
        analyzed_routes = []
        for route in raw_routes:
            analyzed = RouteAnalyzer._analyze_single_route(
                route,
                departure_time,
                load_weight,
                checkpoint_interval_miles
            )
            analyzed_routes.append(analyzed)
        
        recommendation = RouteRecommender.recommend_route(analyzed_routes)
        
        return {
            'routes': analyzed_routes,
            'recommended_index': recommendation['recommended_index'],
            'recommendation_reason': recommendation['reason'],
            'origin': origin_data,
            'destination': dest_data
        }
    
    @staticmethod
    def _analyze_single_route(
        route: Dict,
        departure_time: datetime,
        load_weight: float,
        checkpoint_interval_miles: float
    ) -> Dict:
        """Analyze a single route with weather checkpoints."""
        geometry = route.get('geometry', {}).get('coordinates', [])
        distance_meters = route.get('distance', 0)
        duration_seconds = route.get('duration', 0)
        
        distance_miles = distance_meters * RouteAnalyzer.METERS_TO_MILES
        
        checkpoints = RouteAnalyzer._generate_checkpoints(
            geometry,
            distance_meters,
            duration_seconds,
            departure_time,
            checkpoint_interval_miles
        )
        
        weather_coords = [
            (cp['lat'], cp['lon'], cp['eta'])
            for cp in checkpoints
        ]
        weather_data = WeatherService.get_weather_batch(weather_coords)
        
        for i, checkpoint in enumerate(checkpoints):
            weather = weather_data[i]
            risk_info = RiskClassifier.classify_checkpoint(weather, load_weight)
            
            # Convert to UTC and format properly
            eta = checkpoint['eta']
            if eta.tzinfo is None:
                eta = eta.replace(tzinfo=timezone.utc)
            checkpoint['eta'] = eta.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            checkpoint['weather'] = weather
            checkpoint['risk_level'] = risk_info['risk_level']
            checkpoint['risk_level_name'] = risk_info['risk_level_name']
            checkpoint['risk_reason'] = risk_info['reason']
        
        risk_summary = RouteAnalyzer._calculate_risk_summary(
            checkpoints,
            checkpoint_interval_miles
        )
        
        return {
            'geometry': route.get('geometry'),
            'distance_meters': distance_meters,
            'distance_miles': distance_miles,
            'duration_seconds': duration_seconds,
            'duration_hours': duration_seconds / 3600,
            'checkpoints': checkpoints,
            'risk_summary': risk_summary
        }
    
    @staticmethod
    def _generate_checkpoints(
        geometry: List[List[float]],
        total_distance_meters: float,
        total_duration_seconds: float,
        departure_time: datetime,
        interval_miles: float
    ) -> List[Dict]:
        """Generate checkpoints along the route at specified intervals."""
        if not geometry:
            return []
        
        interval_meters = interval_miles / RouteAnalyzer.METERS_TO_MILES
        
        checkpoints = []
        accumulated_distance = 0
        next_checkpoint_distance = 0
        
        checkpoint_id = 0
        checkpoints.append({
            'id': checkpoint_id,
            'lat': geometry[0][1],
            'lon': geometry[0][0],
            'distance_miles': 0,
            'eta': departure_time
        })
        checkpoint_id += 1
        
        for i in range(len(geometry) - 1):
            p1 = geometry[i]
            p2 = geometry[i + 1]
            segment_distance = RouteAnalyzer._haversine_distance(
                p1[1], p1[0], p2[1], p2[0]
            )
            
            while accumulated_distance + segment_distance >= next_checkpoint_distance + interval_meters:
                remaining = next_checkpoint_distance + interval_meters - accumulated_distance
                fraction = remaining / segment_distance if segment_distance > 0 else 0
                
                lat = p1[1] + (p2[1] - p1[1]) * fraction
                lon = p1[0] + (p2[0] - p1[0]) * fraction
                
                checkpoint_distance = (next_checkpoint_distance + interval_meters) * RouteAnalyzer.METERS_TO_MILES
                progress = (next_checkpoint_distance + interval_meters) / total_distance_meters
                elapsed_seconds = progress * total_duration_seconds
                eta = departure_time + timedelta(seconds=elapsed_seconds)
                
                checkpoints.append({
                    'id': checkpoint_id,
                    'lat': lat,
                    'lon': lon,
                    'distance_miles': checkpoint_distance,
                    'eta': eta
                })
                checkpoint_id += 1
                next_checkpoint_distance += interval_meters
            
            accumulated_distance += segment_distance
        
        checkpoints.append({
            'id': checkpoint_id,
            'lat': geometry[-1][1],
            'lon': geometry[-1][0],
            'distance_miles': total_distance_meters * RouteAnalyzer.METERS_TO_MILES,
            'eta': departure_time + timedelta(seconds=total_duration_seconds)
        })
        
        return checkpoints
    
    @staticmethod
    def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in meters using Haversine formula."""
        R = 6371000
        
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)
        
        a = math.sin(delta_phi / 2) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    @staticmethod
    def _calculate_risk_summary(checkpoints: List[Dict], interval_miles: float) -> Dict:
        """Calculate summary statistics for route risk."""
        if not checkpoints:
            return {}
        
        risk_counts = {
            RiskLevel.LOW: 0,
            RiskLevel.MODERATE: 0,
            RiskLevel.HIGH: 0,
            RiskLevel.SEVERE: 0,
            RiskLevel.NO_TRAVEL: 0
        }
        
        total_risk = 0
        
        for i in range(len(checkpoints) - 1):
            risk_level = checkpoints[i].get('risk_level', RiskLevel.LOW)
            risk_counts[risk_level] += 1
            total_risk += risk_level
        
        num_segments = len(checkpoints) - 1
        avg_risk = total_risk / num_segments if num_segments > 0 else 0
        
        return {
            'low_miles': risk_counts[RiskLevel.LOW] * interval_miles,
            'moderate_miles': risk_counts[RiskLevel.MODERATE] * interval_miles,
            'high_miles': risk_counts[RiskLevel.HIGH] * interval_miles,
            'severe_miles': risk_counts[RiskLevel.SEVERE] * interval_miles,
            'no_travel_miles': risk_counts[RiskLevel.NO_TRAVEL] * interval_miles,
            'average_risk': avg_risk,
            'max_risk': max((cp.get('risk_level', RiskLevel.LOW) for cp in checkpoints), default=RiskLevel.LOW),
            'max_risk_name': str(max((cp.get('risk_level', RiskLevel.LOW) for cp in checkpoints), default=RiskLevel.LOW))
        }
    
    @staticmethod
    def get_route_corridor_points(routes: List[Dict], points_per_route: int = 18) -> List[Tuple[float, float]]:
        """
        Sample points along each route plus a perpendicular buffer (~30 km each side).
        Offsets follow the local route direction so the samples read as a corridor
        instead of stacking on the same pixels.
        """
        corridor_points = set()
        lateral_offsets_km = (-30.0, 0.0, 30.0)
        km_per_deg_lat = 111.0

        for route in routes:
            coords = route.get('geometry', {}).get('coordinates', [])
            if len(coords) < 2:
                continue

            route_length = len(coords)
            step = max(1, route_length // points_per_route)

            for i in range(0, route_length, step):
                lon, lat = coords[i]
                nxt = min(i + max(step, 1), route_length - 1)
                lon2, lat2 = coords[nxt]

                dy_km = (lat2 - lat) * km_per_deg_lat
                dx_km = (lon2 - lon) * km_per_deg_lat * math.cos(math.radians(lat))
                length = math.hypot(dx_km, dy_km) or 1.0
                # Unit vector perpendicular to the route segment
                px, py = -dy_km / length, dx_km / length
                cos_lat = math.cos(math.radians(lat)) or 1.0

                for offset_km in lateral_offsets_km:
                    point_lat = round(lat + (py * offset_km) / km_per_deg_lat, 2)
                    point_lon = round(lon + (px * offset_km) / (km_per_deg_lat * cos_lat), 2)
                    corridor_points.add((point_lat, point_lon))

        return list(corridor_points)
    
    @staticmethod
    def get_weather_heatmap_corridor(routes: List[Dict], departure_time: datetime) -> List[Dict]:
        """
        Get weather data along route corridor for heatmap visualization.
        Returns weather data for all 49 hours (0-48) at points along the routes.
        """
        corridor_points = RouteAnalyzer.get_route_corridor_points(routes)
        hours = list(range(0, 49))
        return WeatherService.get_weather_corridor(corridor_points, hours, departure_time)
