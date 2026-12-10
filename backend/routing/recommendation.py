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
        """Explain the actual metric that made this route win."""
        best_risk = best_route.get('risk_summary', {})
        best_duration = best_route.get('duration_seconds', best_route.get('duration', 0)) / 3600

        others = [r for r in all_routes if r is not best_route]
        if not others:
            return f"Only available route ({best_duration:.1f}h)"

        def miles(route: Dict, key: str) -> float:
            return route.get('risk_summary', {}).get(key, 0) or 0

        no_travel = miles(best_route, 'no_travel_miles')
        severe = miles(best_route, 'severe_miles')
        high = miles(best_route, 'high_miles')
        moderate = miles(best_route, 'moderate_miles')
        avg_risk = best_risk.get('average_risk', 0) or 0

        other_no = [miles(r, 'no_travel_miles') for r in others]
        other_severe = [miles(r, 'severe_miles') for r in others]
        other_high = [miles(r, 'high_miles') for r in others]
        other_moderate = [miles(r, 'moderate_miles') for r in others]
        other_avg = [r.get('risk_summary', {}).get('average_risk', 0) or 0 for r in others]
        other_durations = [
            r.get('duration_seconds', r.get('duration', 0)) / 3600 for r in others
        ]
        fastest_other = min(other_durations)

        if best_duration + 0.05 < fastest_other:
            pace = f"; fastest ({best_duration:.1f}h vs {fastest_other:.1f}h)"
        elif best_duration > fastest_other + 0.05:
            pace = f"; {best_duration - fastest_other:.1f}h slower than fastest"
        else:
            pace = f"; {best_duration:.1f}h"

        if no_travel < min(other_no):
            return f"Fewest No Travel miles ({no_travel:.0f} vs {min(other_no):.0f} mi){pace}"
        if severe < min(other_severe):
            return f"Fewest severe miles ({severe:.0f} vs {min(other_severe):.0f} mi){pace}"
        if high < min(other_high):
            return f"Fewest high-risk miles ({high:.0f} vs {min(other_high):.0f} mi){pace}"
        if moderate + 0.5 < min(other_moderate):
            return f"Fewer moderate-risk miles ({moderate:.0f} vs {min(other_moderate):.0f} mi){pace}"
        if avg_risk + 0.05 < min(other_avg):
            return f"Lowest average risk ({avg_risk:.2f} vs {min(other_avg):.2f}){pace}"
        if severe == 0 and high == 0 and max(other_severe) == 0 and max(other_high) == 0:
            return f"No severe or high-risk miles on any route; fastest ({best_duration:.1f}h vs {fastest_other:.1f}h)"
        if best_duration + 0.05 < fastest_other:
            return f"Similar risk; fastest ({best_duration:.1f}h vs {fastest_other:.1f}h)"
        return (
            f"{severe:.0f} mi severe, {high:.0f} mi high, {moderate:.0f} mi moderate, "
            f"avg risk {avg_risk:.2f}, {best_duration:.1f}h"
        )
