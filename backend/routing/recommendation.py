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
        
        Returns: (no_travel_miles, severe_miles, high_miles, avg_risk_bin, duration_seconds)
        avg_risk_bin rounds to 0.05 precision so small differences are treated as ties
        """
        risk_summary = route.get('risk_summary', {})
        
        no_travel_miles = risk_summary.get('no_travel_miles', 0)
        severe_miles = risk_summary.get('severe_miles', 0)
        high_miles = risk_summary.get('high_miles', 0)
        avg_risk = risk_summary.get('average_risk', 0)
        duration = route.get('duration_seconds', route.get('duration', 0))
        
        # Round avg_risk to nearest 0.05 to treat small differences as ties
        avg_risk_bin = round(avg_risk / 0.05) * 0.05
        
        return (no_travel_miles, severe_miles, high_miles, avg_risk_bin, duration)
    
    @staticmethod
    def _generate_reason(best_route: Dict, all_routes: List[Dict]) -> str:
        """Generate a human-readable explanation for the recommendation."""
        best_risk = best_route.get('risk_summary', {})
        best_duration = best_route.get('duration_seconds', best_route.get('duration', 0)) / 3600
        
        no_travel = best_risk.get('no_travel_miles', 0)
        severe = best_risk.get('severe_miles', 0)
        high = best_risk.get('high_miles', 0)
        avg_risk = best_risk.get('average_risk', 0)
        
        other_routes = [r for r in all_routes if r != best_route]
        if not other_routes:
            return f"Only available route ({best_duration:.1f}h)"
        
        if no_travel > 0:
            min_no_travel = min(r.get('risk_summary', {}).get('no_travel_miles', 999) for r in other_routes)
            return f"Fewest No Travel miles ({no_travel:.0f} mi vs {min_no_travel:.0f} mi)"
        
        other_severe = [r.get('risk_summary', {}).get('severe_miles', 0) for r in other_routes]
        if severe < min(other_severe):
            return f"Fewest severe miles ({severe:.0f} mi vs {min(other_severe):.0f} mi)"
        elif severe == min(other_severe) and severe > 0:
            other_high = [r.get('risk_summary', {}).get('high_miles', 0) for r in other_routes]
            if high < min(other_high):
                return f"Equal severe ({severe:.0f} mi) but fewer high-risk miles ({high:.0f} vs {min(other_high):.0f} mi)"
        
        if severe == 0:
            other_high = [r.get('risk_summary', {}).get('high_miles', 0) for r in other_routes]
            if high < min(other_high):
                return f"No severe weather; fewest high-risk miles ({high:.0f} vs {min(other_high):.0f} mi)"
            elif high == min(other_high):
                # No severe or high miles differ, check avg risk
                other_avg = [r.get('risk_summary', {}).get('average_risk', 0) for r in other_routes]
                min_other_avg = min(other_avg)
                
                # Treat differences < 0.05 as a tie
                if abs(avg_risk - min_other_avg) >= 0.05 and avg_risk < min_other_avg:
                    return f"Equal high-risk miles; lowest average risk ({avg_risk:.2f} vs {min_other_avg:.2f})"
                else:
                    # Avg risk is essentially tied, use duration
                    other_durations = [r.get('duration_seconds', r.get('duration', 0)) / 3600 for r in other_routes]
                    min_other_duration = min(other_durations)
                    if best_duration < min_other_duration:
                        if high == 0:
                            return f"No severe or high-risk miles on any route; fastest ({best_duration:.1f}h vs {min_other_duration:.1f}h)"
                        else:
                            return f"Equal high-risk miles and similar avg risk; fastest ({best_duration:.1f}h vs {min_other_duration:.1f}h)"
        
        # Fallback: check moderate/low miles and duration
        other_routes_data = [(r.get('risk_summary', {}), r.get('duration_seconds', r.get('duration', 0)) / 3600) for r in other_routes]
        other_durations = [d for _, d in other_routes_data]
        
        # Compare moderate miles if no high/severe
        if severe == 0 and high == 0:
            moderate = best_risk.get('moderate_miles', 0)
            other_moderate = [r.get('moderate_miles', 0) for r, _ in other_routes_data]
            
            if moderate < min(other_moderate):
                duration_note = f"; {abs(best_duration - min(other_durations)):.1f}h slower than fastest" if best_duration > min(other_durations) else f"; {abs(best_duration - min(other_durations)):.1f}h faster"
                return f"Fewer moderate-risk miles ({moderate:.0f} vs {min(other_moderate):.0f} mi){duration_note}"
            elif best_duration < min(other_durations):
                return f"Equal moderate-risk miles but fastest ({best_duration:.1f}h vs {min(other_durations):.1f}h)"
        
        # Last resort
        if best_duration < min(other_durations):
            return f"Similar overall risk but fastest ({best_duration:.1f}h vs {min(other_durations):.1f}h)"
        
        # Should not normally reach here
        return f"Recommended route: {severe:.0f} mi severe, {high:.0f} mi high, {best_duration:.1f}h"
