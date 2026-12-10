from django.urls import path
from .views import RouteAnalysisView, WeatherHeatmapView, HealthCheckView

urlpatterns = [
    path('analyze/', RouteAnalysisView.as_view(), name='analyze-routes'),
    path('heatmap/', WeatherHeatmapView.as_view(), name='weather-heatmap'),
    path('health/', HealthCheckView.as_view(), name='health-check'),
]
