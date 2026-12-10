from django.urls import path
from .views import RouteAnalysisView, HealthCheckView

urlpatterns = [
    path('analyze/', RouteAnalysisView.as_view(), name='analyze-routes'),
    path('health/', HealthCheckView.as_view(), name='health-check'),
]
