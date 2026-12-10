import pytest
from unittest.mock import patch, Mock
from datetime import datetime
from routing.services import WeatherService


@pytest.mark.django_db
class TestWeatherBatching:
    """Test Open-Meteo multi-location array response handling."""
    
    def test_multi_location_array_response(self):
        """Test that fetch_batch handles Open-Meteo's array response for multiple locations."""
        
        # Mock response for 2 locations
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {
                'latitude': 32.8,
                'longitude': -96.8,
                'hourly': {
                    'time': ['2026-12-10T00:00', '2026-12-10T01:00', '2026-12-10T02:00'],
                    'wind_speed_10m': [10.5, 12.3, 15.8],
                    'rain': [0.0, 0.1, 0.25],
                    'snowfall': [0.0, 0.0, 0.0],
                    'temperature_2m': [45.2, 44.8, 43.5]
                }
            },
            {
                'latitude': 41.9,
                'longitude': -87.6,
                'hourly': {
                    'time': ['2026-12-10T00:00', '2026-12-10T01:00', '2026-12-10T02:00'],
                    'wind_speed_10m': [22.1, 25.5, 28.0],
                    'rain': [0.0, 0.0, 0.0],
                    'snowfall': [2.54, 5.08, 7.62],  # cm
                    'temperature_2m': [28.4, 27.1, 25.9]
                }
            }
        ]
        
        with patch('routing.services.requests.get', return_value=mock_response):
            corridor_points = [(32.8, -96.8), (41.9, -87.6)]
            hours_ahead = [0, 1, 2]
            base_time = datetime(2026, 12, 10, 0, 0)
            
            result = WeatherService.get_weather_corridor(corridor_points, hours_ahead, base_time)
            
            # Should have 2 locations × 3 hours = 6 records
            assert len(result) == 6
            
            # Check first location (Dallas)
            dallas_records = [r for r in result if r['lat'] == 32.8]
            assert len(dallas_records) == 3
            assert dallas_records[0]['wind_speed'] == 10.5
            assert dallas_records[1]['rain'] == 0.1
            assert dallas_records[2]['wind_speed'] == 15.8
            assert all(r['error'] == False for r in dallas_records)
            
            # Check second location (Chicago)
            chicago_records = [r for r in result if r['lat'] == 41.9]
            assert len(chicago_records) == 3
            assert chicago_records[0]['wind_speed'] == 22.1
            assert chicago_records[2]['snow'] == pytest.approx(7.62 / 2.54, rel=0.01)  # cm to inches
            assert all(r['error'] == False for r in chicago_records)
    
    def test_single_location_object_response(self):
        """Test that fetch_batch handles single-location object response."""
        
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'latitude': 32.8,
            'longitude': -96.8,
            'hourly': {
                'time': ['2026-12-10T00:00', '2026-12-10T01:00'],
                'wind_speed_10m': [10.5, 12.3],
                'rain': [0.0, 0.1],
                'snowfall': [0.0, 0.0],
                'temperature_2m': [45.2, 44.8]
            }
        }
        
        with patch('routing.services.requests.get', return_value=mock_response):
            corridor_points = [(32.8, -96.8)]
            hours_ahead = [0, 1]
            base_time = datetime(2026, 12, 10, 0, 0)
            
            result = WeatherService.get_weather_corridor(corridor_points, hours_ahead, base_time)
            
            assert len(result) == 2
            assert result[0]['wind_speed'] == 10.5
            assert result[1]['rain'] == 0.1
            assert all(r['error'] == False for r in result)
