from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import RouteRequestSerializer, WeatherHeatmapRequestSerializer
from .analyzer import RouteAnalyzer


class RouteAnalysisView(APIView):
    """API endpoint for route analysis."""
    
    def post(self, request):
        """
        Analyze routes with weather risk.
        
        Request body:
        - origin: string (address or place name)
        - destination: string (address or place name)
        - departure_time: ISO datetime string
        - load_weight: float (pounds)
        - checkpoint_interval: float (miles, 10-50, default 25)
        
        Returns:
        - routes: list of routes with checkpoints and risk data
        - recommended_index: index of recommended route
        - recommendation_reason: explanation
        - origin/destination: geocoded coordinates
        """
        serializer = RouteRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid request', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        data = serializer.validated_data
        
        try:
            result = RouteAnalyzer.analyze_routes(
                origin=data['origin'],
                destination=data['destination'],
                departure_time=data['departure_time'],
                load_weight=data['load_weight'],
                checkpoint_interval_miles=data.get('checkpoint_interval', 25)
            )
            
            if 'error' in result:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            
            if 'routes' in result and result['routes']:
                bounds = RouteAnalyzer.get_route_corridor_bounds(result['routes'])
                heatmap_data = RouteAnalyzer.get_weather_heatmap(
                    bounds,
                    data['departure_time']
                )
                result['heatmap'] = heatmap_data
                result['heatmap_bounds'] = bounds
            
            return Response(result, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': 'Internal server error', 'message': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WeatherHeatmapView(APIView):
    """API endpoint for weather heatmap data."""
    
    def post(self, request):
        """
        Get weather grid for heatmap visualization.
        
        Request body:
        - min_lat, max_lat, min_lon, max_lon: bounds of area
        
        Returns:
        - List of grid points with weather data for 0-48 hours
        """
        serializer = WeatherHeatmapRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid request', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        bounds = serializer.validated_data
        
        try:
            grid_data = RouteAnalyzer.get_weather_heatmap(bounds)
            return Response({'grid': grid_data}, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': 'Internal server error', 'message': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class HealthCheckView(APIView):
    """Health check endpoint."""
    
    def get(self, request):
        """Return API health status."""
        return Response({'status': 'healthy'}, status=status.HTTP_200_OK)
