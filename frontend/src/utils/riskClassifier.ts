export class RiskClassifier {
  static classifyWind(windSpeed: number): number {
    if (windSpeed < 25) return 1;
    if (windSpeed < 35) return 2;
    if (windSpeed < 45) return 3;
    if (windSpeed < 55) return 4;
    return 5;
  }

  static classifyRain(rainRate: number): number {
    if (rainRate < 0.1) return 1;
    if (rainRate < 0.25) return 2;
    if (rainRate < 0.5) return 3;
    if (rainRate <= 1.0) return 4;
    return 5;
  }

  static classifySnow(snowRate: number): number {
    if (snowRate < 0.5) return 1;
    if (snowRate < 1.0) return 2;
    if (snowRate < 2.0) return 3;
    if (snowRate <= 3.0) return 4;
    return 5;
  }

  static classifyOverall(
    windSpeed: number,
    rain: number,
    snow: number,
    loadWeight: number
  ): number {
    const windRisk = this.classifyWind(windSpeed);
    const rainRisk = this.classifyRain(rain);
    const snowRisk = this.classifySnow(snow);

    let overallRisk = Math.max(windRisk, rainRisk, snowRisk);

    if (windSpeed >= 55) {
      return 5;
    }

    if (windSpeed >= 45 && windSpeed < 55 && loadWeight > 30000) {
      return 5;
    }

    if (windSpeed >= 35 && windSpeed < 45 && loadWeight > 40000) {
      overallRisk = Math.max(overallRisk, 4);
    }

    return overallRisk;
  }
}
