from rest_framework import serializers
from datetime import datetime


class RouteRequestSerializer(serializers.Serializer):
    """Serializer for route analysis request."""
    
    origin = serializers.CharField(max_length=500, required=True)
    destination = serializers.CharField(max_length=500, required=True)
    departure_time = serializers.DateTimeField(required=True)
    load_weight = serializers.FloatField(required=True, min_value=0)
    checkpoint_interval = serializers.FloatField(
        required=False,
        default=25,
        min_value=10,
        max_value=50
    )
    
    def validate_load_weight(self, value):
        """Validate load weight is reasonable."""
        if value > 80000:
            raise serializers.ValidationError("Load weight exceeds typical truck capacity")
        return value
    
    def validate_departure_time(self, value):
        """Validate departure time with 5-minute grace window."""
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        grace_window = timedelta(minutes=5)
        
        if value.tzinfo:
            now = now.replace(tzinfo=value.tzinfo)
        
        if value < now - grace_window:
            raise serializers.ValidationError("Departure time must be current or future")
        return value


class WeatherHeatmapRequestSerializer(serializers.Serializer):
    """Serializer for weather heatmap request."""
    
    min_lat = serializers.FloatField(required=True)
    max_lat = serializers.FloatField(required=True)
    min_lon = serializers.FloatField(required=True)
    max_lon = serializers.FloatField(required=True)
    
    def validate(self, data):
        """Validate bounds are reasonable."""
        if data['min_lat'] >= data['max_lat']:
            raise serializers.ValidationError("min_lat must be less than max_lat")
        if data['min_lon'] >= data['max_lon']:
            raise serializers.ValidationError("min_lon must be less than max_lon")
        
        lat_span = data['max_lat'] - data['min_lat']
        lon_span = data['max_lon'] - data['min_lon']
        
        if lat_span > 20 or lon_span > 20:
            raise serializers.ValidationError("Bounds span too large (max 20 degrees)")
        
        return data


from datetime import timedelta
