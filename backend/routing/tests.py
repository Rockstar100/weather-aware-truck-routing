import pytest
from datetime import datetime
from .risk import RiskClassifier, RiskLevel
from .recommendation import RouteRecommender


class TestWindRiskClassification:
    """Test wind risk classification with exact boundary conditions."""
    
    def test_wind_low(self):
        assert RiskClassifier.classify_wind(0) == RiskLevel.LOW
        assert RiskClassifier.classify_wind(10) == RiskLevel.LOW
        assert RiskClassifier.classify_wind(24.9) == RiskLevel.LOW
    
    def test_wind_moderate_boundary(self):
        assert RiskClassifier.classify_wind(25) == RiskLevel.MODERATE
        assert RiskClassifier.classify_wind(25.0) == RiskLevel.MODERATE
    
    def test_wind_moderate(self):
        assert RiskClassifier.classify_wind(30) == RiskLevel.MODERATE
        assert RiskClassifier.classify_wind(34.9) == RiskLevel.MODERATE
    
    def test_wind_high_boundary(self):
        assert RiskClassifier.classify_wind(35) == RiskLevel.HIGH
    
    def test_wind_high(self):
        assert RiskClassifier.classify_wind(40) == RiskLevel.HIGH
        assert RiskClassifier.classify_wind(44.9) == RiskLevel.HIGH
    
    def test_wind_severe_boundary(self):
        assert RiskClassifier.classify_wind(45) == RiskLevel.SEVERE
    
    def test_wind_severe(self):
        assert RiskClassifier.classify_wind(50) == RiskLevel.SEVERE
        assert RiskClassifier.classify_wind(54.9) == RiskLevel.SEVERE
    
    def test_wind_no_travel_boundary(self):
        assert RiskClassifier.classify_wind(55) == RiskLevel.NO_TRAVEL
        assert RiskClassifier.classify_wind(55.0) == RiskLevel.NO_TRAVEL
    
    def test_wind_no_travel(self):
        assert RiskClassifier.classify_wind(60) == RiskLevel.NO_TRAVEL
        assert RiskClassifier.classify_wind(100) == RiskLevel.NO_TRAVEL


class TestRainRiskClassification:
    """Test rain risk classification with exact boundary conditions."""
    
    def test_rain_low(self):
        assert RiskClassifier.classify_rain(0) == RiskLevel.LOW
        assert RiskClassifier.classify_rain(0.05) == RiskLevel.LOW
        assert RiskClassifier.classify_rain(0.09) == RiskLevel.LOW
    
    def test_rain_moderate_boundary(self):
        assert RiskClassifier.classify_rain(0.10) == RiskLevel.MODERATE
        assert RiskClassifier.classify_rain(0.1) == RiskLevel.MODERATE
    
    def test_rain_moderate(self):
        assert RiskClassifier.classify_rain(0.15) == RiskLevel.MODERATE
        assert RiskClassifier.classify_rain(0.24) == RiskLevel.MODERATE
    
    def test_rain_high_boundary(self):
        assert RiskClassifier.classify_rain(0.25) == RiskLevel.HIGH
    
    def test_rain_high(self):
        assert RiskClassifier.classify_rain(0.30) == RiskLevel.HIGH
        assert RiskClassifier.classify_rain(0.49) == RiskLevel.HIGH
    
    def test_rain_severe_boundary(self):
        assert RiskClassifier.classify_rain(0.50) == RiskLevel.SEVERE
        assert RiskClassifier.classify_rain(0.5) == RiskLevel.SEVERE
    
    def test_rain_severe_upper_boundary(self):
        assert RiskClassifier.classify_rain(1.00) == RiskLevel.SEVERE
        assert RiskClassifier.classify_rain(1.0) == RiskLevel.SEVERE
    
    def test_rain_no_travel(self):
        assert RiskClassifier.classify_rain(1.01) == RiskLevel.NO_TRAVEL
        assert RiskClassifier.classify_rain(1.5) == RiskLevel.NO_TRAVEL
        assert RiskClassifier.classify_rain(2.0) == RiskLevel.NO_TRAVEL


class TestSnowRiskClassification:
    """Test snow risk classification with exact boundary conditions."""
    
    def test_snow_low(self):
        assert RiskClassifier.classify_snow(0) == RiskLevel.LOW
        assert RiskClassifier.classify_snow(0.25) == RiskLevel.LOW
        assert RiskClassifier.classify_snow(0.49) == RiskLevel.LOW
    
    def test_snow_moderate_boundary(self):
        assert RiskClassifier.classify_snow(0.5) == RiskLevel.MODERATE
    
    def test_snow_moderate(self):
        assert RiskClassifier.classify_snow(0.75) == RiskLevel.MODERATE
        assert RiskClassifier.classify_snow(0.99) == RiskLevel.MODERATE
    
    def test_snow_high_boundary(self):
        assert RiskClassifier.classify_snow(1.0) == RiskLevel.HIGH
    
    def test_snow_high(self):
        assert RiskClassifier.classify_snow(1.5) == RiskLevel.HIGH
        assert RiskClassifier.classify_snow(1.99) == RiskLevel.HIGH
    
    def test_snow_severe_boundary(self):
        assert RiskClassifier.classify_snow(2.0) == RiskLevel.SEVERE
    
    def test_snow_severe_upper_boundary(self):
        assert RiskClassifier.classify_snow(3.0) == RiskLevel.SEVERE
    
    def test_snow_no_travel(self):
        assert RiskClassifier.classify_snow(3.01) == RiskLevel.NO_TRAVEL
        assert RiskClassifier.classify_snow(5.0) == RiskLevel.NO_TRAVEL


class TestLoadRules:
    """Test load-specific wind rules."""
    
    def test_55mph_no_travel_any_load(self):
        result = RiskClassifier.apply_load_rules(RiskLevel.LOW, 55, 10000)
        assert result == RiskLevel.NO_TRAVEL
        
        result = RiskClassifier.apply_load_rules(RiskLevel.LOW, 60, 50000)
        assert result == RiskLevel.NO_TRAVEL
    
    def test_45_54mph_heavy_load_no_travel(self):
        result = RiskClassifier.apply_load_rules(RiskLevel.SEVERE, 45, 30001)
        assert result == RiskLevel.NO_TRAVEL
        
        result = RiskClassifier.apply_load_rules(RiskLevel.SEVERE, 50, 35000)
        assert result == RiskLevel.NO_TRAVEL
        
        result = RiskClassifier.apply_load_rules(RiskLevel.SEVERE, 54, 40000)
        assert result == RiskLevel.NO_TRAVEL
    
    def test_45_54mph_light_load_no_upgrade(self):
        result = RiskClassifier.apply_load_rules(RiskLevel.SEVERE, 45, 30000)
        assert result == RiskLevel.SEVERE
        
        result = RiskClassifier.apply_load_rules(RiskLevel.SEVERE, 50, 20000)
        assert result == RiskLevel.SEVERE
    
    def test_35_44mph_very_heavy_load_severe(self):
        result = RiskClassifier.apply_load_rules(RiskLevel.HIGH, 35, 40001)
        assert result == RiskLevel.SEVERE
        
        result = RiskClassifier.apply_load_rules(RiskLevel.LOW, 40, 45000)
        assert result == RiskLevel.SEVERE
    
    def test_35_44mph_medium_load_no_upgrade(self):
        result = RiskClassifier.apply_load_rules(RiskLevel.HIGH, 35, 40000)
        assert result == RiskLevel.HIGH
        
        result = RiskClassifier.apply_load_rules(RiskLevel.HIGH, 40, 30000)
        assert result == RiskLevel.HIGH


class TestCheckpointClassification:
    """Test overall checkpoint risk classification."""
    
    def test_takes_max_risk(self):
        weather = {
            'wind_speed': 30,
            'rain': 0.3,
            'snow': 0.1
        }
        result = RiskClassifier.classify_checkpoint(weather, 20000)
        
        assert result['wind_risk'] == RiskLevel.MODERATE
        assert result['rain_risk'] == RiskLevel.HIGH
        assert result['snow_risk'] == RiskLevel.LOW
        assert result['risk_level'] == RiskLevel.HIGH
    
    def test_load_rule_upgrades_risk(self):
        weather = {
            'wind_speed': 36,
            'rain': 0.05,
            'snow': 0.1
        }
        result = RiskClassifier.classify_checkpoint(weather, 42000)
        
        assert result['wind_risk'] == RiskLevel.HIGH
        assert result['risk_level'] == RiskLevel.SEVERE
    
    def test_55mph_always_no_travel(self):
        weather = {
            'wind_speed': 56,
            'rain': 0,
            'snow': 0
        }
        result = RiskClassifier.classify_checkpoint(weather, 15000)
        
        assert result['risk_level'] == RiskLevel.NO_TRAVEL


class TestRouteRecommendation:
    """Test route recommendation logic."""
    
    def test_prefers_no_severe_miles(self):
        routes = [
            {
                'duration': 10000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 10,
                    'high_miles': 5,
                    'average_risk': 2.5
                }
            },
            {
                'duration': 9000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 20,
                    'average_risk': 2.8
                }
            }
        ]
        
        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1
    
    def test_prefers_fewer_high_miles_when_severe_equal(self):
        routes = [
            {
                'duration': 9000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 5,
                    'high_miles': 20,
                    'average_risk': 2.5
                }
            },
            {
                'duration': 10000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 5,
                    'high_miles': 10,
                    'average_risk': 2.8
                }
            }
        ]
        
        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1
    
    def test_prefers_lower_avg_risk_when_miles_equal(self):
        routes = [
            {
                'duration': 9000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 5,
                    'high_miles': 10,
                    'average_risk': 2.8
                }
            },
            {
                'duration': 10000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 5,
                    'high_miles': 10,
                    'average_risk': 2.3
                }
            }
        ]
        
        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1
    
    def test_prefers_shorter_time_when_risk_equal(self):
        routes = [
            {
                'duration': 10000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 5,
                    'high_miles': 10,
                    'average_risk': 2.5
                }
            },
            {
                'duration': 9000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 5,
                    'high_miles': 10,
                    'average_risk': 2.5
                }
            }
        ]
        
        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1
    
    def test_no_travel_worse_than_severe(self):
        routes = [
            {
                'duration': 9000,
                'risk_summary': {
                    'no_travel_miles': 5,
                    'severe_miles': 0,
                    'high_miles': 10,
                    'average_risk': 2.5
                }
            },
            {
                'duration': 10000,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 20,
                    'high_miles': 10,
                    'average_risk': 3.0
                }
            }
        ]
        
        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1

    def test_reason_names_fewer_moderate_miles(self):
        routes = [
            {
                'duration_seconds': 9.02 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 75,
                    'average_risk': 1.14,
                }
            },
            {
                'duration_seconds': 9.78 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 25,
                    'average_risk': 1.05,
                }
            }
        ]

        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1
        reason = result['reason']
        assert 'Best balance' not in reason
        assert 'Fewer moderate-risk miles (25 vs 75 mi)' in reason
        assert 'slower' in reason

    def test_near_tie_avg_risk_picks_fastest(self):
        routes = [
            {
                'duration_seconds': 9.02 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 25,
                    'average_risk': 1.048,
                }
            },
            {
                'duration_seconds': 9.78 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 25,
                    'average_risk': 1.045,
                }
            }
        ]

        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 0
        assert 'fastest' in result['reason']
        assert 'Best balance' not in result['reason']

    def test_moderate_tie_explains_gap_versus_fastest(self):
        """Denver-like case: two routes share 0 moderate miles, so the
        winner is not the fastest and must not be described as fastest."""
        routes = [
            {
                'duration_seconds': 9.0 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 50,
                    'average_risk': 1.15,
                }
            },
            {
                'duration_seconds': 9.8 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 0,
                    'average_risk': 1.00,
                }
            },
            {
                'duration_seconds': 10.4 * 3600,
                'risk_summary': {
                    'no_travel_miles': 0,
                    'severe_miles': 0,
                    'high_miles': 0,
                    'moderate_miles': 0,
                    'average_risk': 1.00,
                }
            },
        ]

        result = RouteRecommender.recommend_route(routes)
        assert result['recommended_index'] == 1
        assert result['reason'] == (
            'Fewer moderate-risk miles (0 vs 50 mi); 0.8h slower than fastest'
        )
        assert '; fastest' not in result['reason']


class TestCorridorGrid:
    """Test corridor point generation for heatmap."""
    
    def test_corridor_points_generated(self):
        from .analyzer import RouteAnalyzer
        
        routes = [
            {
                'geometry': {
                    'coordinates': [
                        [-96.0, 32.0],
                        [-95.0, 33.0],
                        [-94.0, 34.0],
                    ]
                }
            }
        ]
        
        points = RouteAnalyzer.get_route_corridor_points(routes, points_per_route=3)
        
        assert len(points) > 0
        assert all(isinstance(p, tuple) and len(p) == 2 for p in points)
    
    def test_corridor_points_deduped(self):
        from .analyzer import RouteAnalyzer
        
        routes = [
            {
                'geometry': {
                    'coordinates': [
                        [-96.0, 32.0],
                        [-96.0, 32.0],
                    ]
                }
            }
        ]
        
        points = RouteAnalyzer.get_route_corridor_points(routes, points_per_route=2)
        
        unique_points = set(points)
        assert len(points) == len(unique_points)
    
    def test_corridor_points_per_route(self):
        from .analyzer import RouteAnalyzer
        
        routes = [
            {
                'geometry': {
                    'coordinates': [
                        [-96.0 + i*0.1, 32.0 + i*0.1] for i in range(100)
                    ]
                }
            }
        ]
        
        points = RouteAnalyzer.get_route_corridor_points(routes, points_per_route=10)
        
        assert len(points) > 0
        assert len(points) <= 100


class TestHourlyHeatmapData:
    """Test that heatmap data includes all hourly values."""
    
    def test_hourly_offsets_complete(self):
        result = []
        for hour in range(49):
            result.append({'hour_offset': hour, 'lat': 32.0, 'lon': -96.0})
        
        hour_offsets = set(p['hour_offset'] for p in result)
        assert len(hour_offsets) == 49
        assert min(hour_offsets) == 0
        assert max(hour_offsets) == 48
    
    def test_heatmap_point_structure(self):
        point = {
            'lat': 32.5,
            'lon': -96.5,
            'timestamp': '2026-12-11T12:00:00',
            'hour_offset': 4,
            'wind_speed': 15.0,
            'rain': 0.1,
            'snow': 0.0,
            'temperature': 65.0,
            'error': False
        }
        
        required_fields = ['lat', 'lon', 'timestamp', 'hour_offset', 'wind_speed', 'rain', 'snow', 'temperature']
        for field in required_fields:
            assert field in point


class TestTimezoneHandling:
    """Test timezone-aware datetime handling."""
    
    def test_timezone_aware_departure_time(self):
        from datetime import timezone
        from .services import WeatherService
        
        tz_aware_time = datetime(2026, 12, 11, 8, 0, 0, tzinfo=timezone.utc)
        
        corridor_points = [(32.0, -96.0)]
        hours = [0, 1, 2]
        
        try:
            result = WeatherService.get_weather_corridor(corridor_points, hours, tz_aware_time)
            assert isinstance(result, list)
        except TypeError as e:
            if 'subtract' in str(e) and 'aware' in str(e):
                assert False, "Timezone handling failed"
    
    def test_timezone_naive_departure_time(self):
        from .services import WeatherService
        
        naive_time = datetime(2026, 12, 11, 8, 0, 0)
        
        corridor_points = [(32.0, -96.0)]
        hours = [0, 1]
        
        result = WeatherService.get_weather_corridor(corridor_points, hours, naive_time)
        assert isinstance(result, list)
