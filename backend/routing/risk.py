from enum import IntEnum
from typing import Dict


class RiskLevel(IntEnum):
    """Risk levels ordered by severity."""
    LOW = 1
    MODERATE = 2
    HIGH = 3
    SEVERE = 4
    NO_TRAVEL = 5
    
    def __str__(self):
        return self.name.replace('_', ' ').title()


class RiskClassifier:
    """Classify weather conditions into risk levels."""
    
    @staticmethod
    def classify_wind(wind_speed: float) -> RiskLevel:
        """
        Classify wind risk.
        Wind thresholds (mph):
        - <25: Low
        - 25-34: Moderate (25 <= wind < 35)
        - 35-44: High (35 <= wind < 45)
        - 45-54: Severe (45 <= wind < 55)
        - ≥55: No Travel
        """
        if wind_speed < 25:
            return RiskLevel.LOW
        elif wind_speed < 35:
            return RiskLevel.MODERATE
        elif wind_speed < 45:
            return RiskLevel.HIGH
        elif wind_speed < 55:
            return RiskLevel.SEVERE
        else:
            return RiskLevel.NO_TRAVEL
    
    @staticmethod
    def classify_rain(rain_rate: float) -> RiskLevel:
        """
        Classify rain risk.
        Rain thresholds (in/hr):
        - <0.10: Low
        - 0.10-0.25: Moderate (0.10 <= rain < 0.25)
        - 0.25-0.50: High (0.25 <= rain < 0.50)
        - 0.50-1.00: Severe (0.50 <= rain <= 1.00)
        - >1.00: No Travel
        """
        if rain_rate < 0.10:
            return RiskLevel.LOW
        elif rain_rate < 0.25:
            return RiskLevel.MODERATE
        elif rain_rate < 0.50:
            return RiskLevel.HIGH
        elif rain_rate <= 1.00:
            return RiskLevel.SEVERE
        else:
            return RiskLevel.NO_TRAVEL
    
    @staticmethod
    def classify_snow(snow_rate: float) -> RiskLevel:
        """
        Classify snow risk.
        Snow thresholds (in/hr):
        - <0.5: Low
        - 0.5-1.0: Moderate (0.5 <= snow < 1.0)
        - 1.0-2.0: High (1.0 <= snow < 2.0)
        - 2.0-3.0: Severe (2.0 <= snow <= 3.0)
        - >3.0: No Travel
        """
        if snow_rate < 0.5:
            return RiskLevel.LOW
        elif snow_rate < 1.0:
            return RiskLevel.MODERATE
        elif snow_rate < 2.0:
            return RiskLevel.HIGH
        elif snow_rate <= 3.0:
            return RiskLevel.SEVERE
        else:
            return RiskLevel.NO_TRAVEL
    
    @staticmethod
    def classify_checkpoint(weather: Dict, load_weight: float) -> Dict:
        """
        Classify overall risk at a checkpoint considering all weather factors and load.
        
        Returns dict with:
        - risk_level: overall risk level
        - wind_risk: wind risk level
        - rain_risk: rain risk level
        - snow_risk: snow risk level
        - reason: explanation of the risk classification
        """
        wind_speed = weather.get('wind_speed', 0)
        rain_rate = weather.get('rain', 0)
        snow_rate = weather.get('snow', 0)
        
        wind_risk = RiskClassifier.classify_wind(wind_speed)
        rain_risk = RiskClassifier.classify_rain(rain_rate)
        snow_risk = RiskClassifier.classify_snow(snow_rate)
        
        overall_risk = max(wind_risk, rain_risk, snow_risk)
        reason = f"Wind: {wind_speed:.1f}mph, Rain: {rain_rate:.2f}in/hr, Snow: {snow_rate:.2f}in/hr"
        
        overall_risk = RiskClassifier.apply_load_rules(
            overall_risk, wind_speed, load_weight
        )
        
        if overall_risk == RiskLevel.NO_TRAVEL:
            if wind_speed >= 55:
                reason = f"No Travel: Wind {wind_speed:.1f}mph (≥55mph)"
            elif wind_speed >= 45 and load_weight > 30000:
                reason = f"No Travel: Wind {wind_speed:.1f}mph + Load {load_weight:.0f}lb (>30k)"
            elif rain_rate > 1.00:
                reason = f"No Travel: Rain {rain_rate:.2f}in/hr (>1.00)"
            elif snow_rate > 3.0:
                reason = f"No Travel: Snow {snow_rate:.2f}in/hr (>3.0)"
        elif overall_risk == RiskLevel.SEVERE:
            if wind_speed >= 45:
                reason = f"Severe: Wind {wind_speed:.1f}mph"
            elif wind_speed >= 35 and load_weight > 40000:
                reason = f"Severe: Wind {wind_speed:.1f}mph + Load {load_weight:.0f}lb (>40k)"
            elif rain_rate >= 0.50:
                reason = f"Severe: Rain {rain_rate:.2f}in/hr"
            elif snow_rate >= 2.0:
                reason = f"Severe: Snow {snow_rate:.2f}in/hr"
        
        return {
            'risk_level': overall_risk,
            'risk_level_name': str(overall_risk),
            'wind_risk': wind_risk,
            'rain_risk': rain_risk,
            'snow_risk': snow_risk,
            'reason': reason
        }
    
    @staticmethod
    def apply_load_rules(base_risk: RiskLevel, wind_speed: float, load_weight: float) -> RiskLevel:
        """
        Apply load-specific rules:
        - ≥55 mph → No Travel (any load)
        - 45-54 mph + >30,000 lb → No Travel
        - 35-44 mph + >40,000 lb → Severe
        """
        if wind_speed >= 55:
            return RiskLevel.NO_TRAVEL
        
        if wind_speed >= 45 and wind_speed < 55 and load_weight > 30000:
            return RiskLevel.NO_TRAVEL
        
        if wind_speed >= 35 and wind_speed < 45 and load_weight > 40000:
            return max(base_risk, RiskLevel.SEVERE)
        
        return base_risk
