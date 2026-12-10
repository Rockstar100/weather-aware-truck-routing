from typing import List, Dict
from .risk import RiskLevel


class RouteRecommender:
    """Recommend the best route based on weather risk and travel time."""
    
    @staticmethod
    def recommend_route(routes: List[Dict]) -> Dict:
        """
        Recommend the best route.
        
        Preference order:
        1. Fewest Severe miles (includes No Travel as worse than Severe)
        2. Fewest High miles
        3. Lowest average risk
        4. Shortest travel time
        
        Returns dict with:
        - recommended_index: index of recommended route
        - reason: explanation of recommendation
        """
        if not routes:
            return {'recommended_index': None, 'reason': 'No routes available'}
        
        scored_routes = []
        for i, route in enumerate(routes):
            score = RouteRecommender._score_route(route)
            scored_routes.append((i, score))
        
        scored_routes.sort(key=lambda x: x[1])
        
        best_index = scored_routes[0][0]
        best_route = routes[best_index]
        
        reason = RouteRecommender._generate_reason(best_route, routes)
        
        return {
            'recommended_index': best_index,
            'reason': reason
        }
    
    @staticmethod
    def _score_route(route: Dict) -> tuple:
        """
        Generate a comparison tuple for route ranking.
        Lower is better.
        
        Returns: (no_travel_miles, severe_miles, high_miles, avg_risk, duration_seconds)
        """
        risk_summary = route.get('risk_summary', {})
        
        no_travel_miles = risk_summary.get('no_travel_miles', 0)
        severe_miles = risk_summary.get('severe_miles', 0)
        high_miles = risk_summary.get('high_miles', 0)
        avg_risk = risk_summary.get('average_risk', 0)
        duration = route.get('duration', 0)
        
        return (no_travel_miles, severe_miles, high_miles, avg_risk, duration)
    
    @staticmethod
    def _generate_reason(best_route: Dict, all_routes: List[Dict]) -> str:
        """Generate a human-readable explanation for the recommendation."""
        risk_summary = best_route.get('risk_summary', {})
        
        no_travel_miles = risk_summary.get('no_travel_miles', 0)
        severe_miles = risk_summary.get('severe_miles', 0)
        high_miles = risk_summary.get('high_miles', 0)
        avg_risk = risk_summary.get('average_risk', 0)
        
        if no_travel_miles > 0:
            return f"Recommended despite {no_travel_miles:.1f} No Travel miles (best available)"
        
        if severe_miles == 0:
            has_severe = any(r.get('risk_summary', {}).get('severe_miles', 0) > 0 for r in all_routes)
            if has_severe:
                return "Recommended: No severe weather conditions"
        
        if severe_miles < 10:
            return f"Recommended: Only {severe_miles:.1f} miles of severe conditions"
        
        if high_miles < 20:
            return f"Recommended: Minimal high-risk miles ({high_miles:.1f}mi)"
        
        if avg_risk < 2.0:
            return "Recommended: Lowest overall weather risk"
        
        duration_hours = best_route.get('duration', 0) / 3600
        return f"Recommended: Best balance of safety and time ({duration_hours:.1f}h)"
