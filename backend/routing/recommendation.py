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
        
        other_routes = [r for r in all_routes if r != best_route]
        
        if no_travel_miles > 0:
            return f"Best available: {no_travel_miles:.0f} mi No Travel conditions (all routes unsafe)"
        
        if severe_miles == 0 and high_miles == 0:
            any_other_severe = any(r.get('risk_summary', {}).get('severe_miles', 0) > 0 for r in other_routes)
            any_other_high = any(r.get('risk_summary', {}).get('high_miles', 0) > 0 for r in other_routes)
            
            if any_other_severe or any_other_high:
                duration_hours = best_route.get('duration', 0) / 3600
                return f"No severe or high-risk miles; fastest safe route ({duration_hours:.1f}h)"
            else:
                return "All routes equally safe; shortest travel time"
        
        if severe_miles == 0:
            other_severe = sum(r.get('risk_summary', {}).get('severe_miles', 0) for r in other_routes)
            if other_severe > 0:
                return f"Avoids severe weather; {high_miles:.0f} mi high-risk (others have severe)"
        
        if severe_miles < 10:
            return f"Fewest severe miles ({severe_miles:.0f} mi); safest option"
        
        return f"Best balance of risk and time ({severe_miles:.0f} mi severe, {high_miles:.0f} mi high)"
