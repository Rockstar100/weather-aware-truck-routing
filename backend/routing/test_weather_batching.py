import pytest
import requests
from unittest.mock import patch, Mock
from datetime import datetime
from django.core.cache import cache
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

    def test_cached_corridor_uses_the_new_departure_time(self):
        cache.clear()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'latitude': 39.7,
            'longitude': -104.9,
            'hourly': {
                'time': ['2026-12-11T10:00', '2026-12-11T11:00'],
                'wind_speed_10m': [12.0, 18.0],
                'rain': [0.0, 0.0],
                'snowfall': [0.0, 0.0],
                'temperature_2m': [30.0, 29.0],
            }
        }
        points = [(39.7, -104.9)]
        with patch('routing.services.requests.get', return_value=mock_response) as mocked:
            first = WeatherService.get_weather_corridor(
                points, [0, 1], datetime(2026, 12, 11, 10, 7)
            )
            assert first[0]['timestamp'] == '2026-12-11T10:07:00Z'
            mocked.side_effect = AssertionError('second request should be cached')
            second = WeatherService.get_weather_corridor(
                points, [0, 1], datetime(2026, 12, 11, 10, 40)
            )

        assert second[0]['timestamp'] == '2026-12-11T10:40:00Z'
        assert second[1]['timestamp'] == '2026-12-11T11:40:00Z'
        assert second[0]['wind_speed'] == 12.0
        assert second[1]['wind_speed'] == 18.0

    def test_failed_batch_retries_once_and_is_not_cached(self):
        cache.clear()
        good = Mock()
        good.status_code = 200
        good.json.return_value = {
            'latitude': 40.7,
            'longitude': -111.9,
            'hourly': {
                'time': ['2026-12-11T15:00'],
                'wind_speed_10m': [8.0],
                'rain': [0.0],
                'snowfall': [0.0],
                'temperature_2m': [28.0],
            }
        }
        points = [(40.7, -111.9)]
        departure = datetime(2026, 12, 11, 15, 5)

        with patch('routing.services.time.sleep'), patch(
            'routing.services.requests.get',
            side_effect=[requests.Timeout('down'), good],
        ) as mocked:
            result = WeatherService.get_weather_corridor(points, [0], departure)

        assert mocked.call_count == 2
        assert result[0]['error'] is False
        assert result[0]['wind_speed'] == 8.0

        cache.clear()
        with patch('routing.services.time.sleep'), patch(
            'routing.services.requests.get',
            side_effect=requests.Timeout('down'),
        ) as mocked:
            failed = WeatherService.get_weather_corridor(points, [0], departure)
            assert failed[0]['error'] is True
            failed_calls = mocked.call_count
            WeatherService.get_weather_corridor(points, [0], departure)
            assert mocked.call_count == failed_calls * 2
