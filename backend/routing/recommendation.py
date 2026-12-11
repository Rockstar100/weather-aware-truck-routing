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
        3. Fewest moderate miles
        4. Lowest average risk (differences under 0.05 count as a tie)
        5. Shortest travel time
        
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
        
        Returns: (no_travel_miles, severe_miles, high_miles, moderate_miles, avg_risk_bin, duration_seconds)
        avg_risk_bin rounds to 0.05 precision so small differences are treated as ties
        """
        risk_summary = route.get('risk_summary', {})
        
        no_travel_miles = risk_summary.get('no_travel_miles', 0)
        severe_miles = risk_summary.get('severe_miles', 0)
        high_miles = risk_summary.get('high_miles', 0)
        moderate_miles = risk_summary.get('moderate_miles', 0)
        avg_risk = risk_summary.get('average_risk', 0)
        duration = route.get('duration_seconds', route.get('duration', 0))
        
        # Round avg_risk to nearest 0.05 to treat small differences as ties
        avg_risk_bin = round(avg_risk / 0.05) * 0.05
        
        return (no_travel_miles, severe_miles, high_miles, moderate_miles, avg_risk_bin, duration)
    
    @staticmethod
    def _duration_hours(route: Dict) -> float:
        return route.get('duration_seconds', route.get('duration', 0)) / 3600

    @staticmethod
    def _miles(route: Dict, key: str) -> float:
        return route.get('risk_summary', {}).get(key, 0) or 0

    @staticmethod
    def _generate_reason(best_route: Dict, all_routes: List[Dict]) -> str:
        """Explain why this route beat the fastest alternative."""
        best_hours = RouteRecommender._duration_hours(best_route)
        others = [route for route in all_routes if route is not best_route]
        if not others:
            return f"Only available route ({best_hours:.1f}h)"

        fastest = min(all_routes, key=RouteRecommender._duration_hours)
        is_fastest = fastest is best_route
        # Compare with the fastest route. When this route is the fastest,
        # compare with the next-fastest so the time gap is still real.
        alternative = min(others, key=RouteRecommender._duration_hours) if is_fastest else fastest
        alternative_hours = RouteRecommender._duration_hours(alternative)

        if is_fastest:
            pace = f"; fastest ({best_hours:.1f}h vs {alternative_hours:.1f}h)"
        else:
            pace = f"; {best_hours - alternative_hours:.1f}h slower than fastest"

        comparisons = (
            ('no_travel_miles', 'Fewest No Travel miles'),
            ('severe_miles', 'Fewest severe miles'),
            ('high_miles', 'Fewest high-risk miles'),
            ('moderate_miles', 'Fewer moderate-risk miles'),
        )
        for key, label in comparisons:
            best_miles = RouteRecommender._miles(best_route, key)
            alternative_miles = RouteRecommender._miles(alternative, key)
            if best_miles + 0.5 < alternative_miles:
                return f"{label} ({best_miles:.0f} vs {alternative_miles:.0f} mi){pace}"

        best_avg = best_route.get('risk_summary', {}).get('average_risk', 0) or 0
        alternative_avg = alternative.get('risk_summary', {}).get('average_risk', 0) or 0
        if best_avg + 0.05 < alternative_avg:
            return f"Lowest average risk ({best_avg:.2f} vs {alternative_avg:.2f}){pace}"

        if is_fastest:
            severe_values = [RouteRecommender._miles(route, 'severe_miles') for route in all_routes]
            high_values = [RouteRecommender._miles(route, 'high_miles') for route in all_routes]
            if max(severe_values) == 0 and max(high_values) == 0:
                return (
                    f"No severe or high-risk miles on any route; "
                    f"fastest ({best_hours:.1f}h vs {alternative_hours:.1f}h)"
                )
            return f"Similar risk; fastest ({best_hours:.1f}h vs {alternative_hours:.1f}h)"

        best_moderate = RouteRecommender._miles(best_route, 'moderate_miles')
        alternative_moderate = RouteRecommender._miles(alternative, 'moderate_miles')
        return (
            f"{RouteRecommender._miles(best_route, 'severe_miles'):.0f} mi severe, "
            f"{RouteRecommender._miles(best_route, 'high_miles'):.0f} mi high, "
            f"{best_moderate:.0f} mi moderate "
            f"vs {alternative_moderate:.0f} moderate mi on the fastest route"
            f"{pace}"
        )
