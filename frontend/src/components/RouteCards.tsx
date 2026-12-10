import type { Route } from '../types';
import { RISK_COLORS, ROUTE_COLORS } from '../types';

interface RouteCardsProps {
  routes: Route[];
  recommendedIndex: number;
  recommendationReason: string;
  selectedIndex: number | null;
  onSelectRoute: (index: number) => void;
}

export default function RouteCards({
  routes,
  recommendedIndex,
  recommendationReason,
  selectedIndex,
  onSelectRoute,
}: RouteCardsProps) {
  return (
    <div className="route-cards">
      <div className="recommendation-banner">
        <strong>Recommendation:</strong> {recommendationReason}
      </div>

      {routes.map((route, index) => (
        <div
          key={index}
          className={`route-card ${
            selectedIndex === index ? 'selected' : ''
          } ${recommendedIndex === index ? 'recommended' : ''}`}
          onClick={() => onSelectRoute(index)}
        >
          <div className="route-card-header">
            <h3>
              <span
                className="route-swatch"
                style={{ backgroundColor: ROUTE_COLORS[index % ROUTE_COLORS.length] }}
              />
              Route {index + 1}
            </h3>
            {recommendedIndex === index && (
              <span className="recommended-badge">Recommended</span>
            )}
          </div>

          <div className="route-stats">
            <div className="stat">
              <span className="stat-label">Distance</span>
              <span className="stat-value">
                {route.distance_miles.toFixed(1)} mi
              </span>
            </div>
            <div className="stat">
              <span className="stat-label">Duration</span>
              <span className="stat-value">
                {route.duration_hours.toFixed(1)} hrs
              </span>
            </div>
          </div>

          <div className="risk-breakdown">
            <h4>Weather Risk</h4>
            {(route.risk_summary.no_travel_miles > 0 || 
              route.risk_summary.severe_miles > 0 || 
              route.risk_summary.high_miles > 0 ||
              route.risk_summary.moderate_miles > 0) ? (
            <div className="risk-bars">
              {route.risk_summary.no_travel_miles > 0 && (
                <div className="risk-bar-row">
                  <span className="risk-label">No Travel</span>
                  <div className="risk-bar">
                    <div
                      className="risk-bar-fill"
                      style={{
                        width: `${
                          (route.risk_summary.no_travel_miles /
                            route.distance_miles) *
                          100
                        }%`,
                        backgroundColor: RISK_COLORS[5],
                      }}
                    />
                  </div>
                  <span className="risk-miles">
                    {route.risk_summary.no_travel_miles.toFixed(1)} mi
                  </span>
                </div>
              )}
              {route.risk_summary.severe_miles > 0 && (
                <div className="risk-bar-row">
                  <span className="risk-label">Severe</span>
                  <div className="risk-bar">
                    <div
                      className="risk-bar-fill"
                      style={{
                        width: `${
                          (route.risk_summary.severe_miles /
                            route.distance_miles) *
                          100
                        }%`,
                        backgroundColor: RISK_COLORS[4],
                      }}
                    />
                  </div>
                  <span className="risk-miles">
                    {route.risk_summary.severe_miles.toFixed(1)} mi
                  </span>
                </div>
              )}
              {route.risk_summary.high_miles > 0 && (
                <div className="risk-bar-row">
                  <span className="risk-label">High</span>
                  <div className="risk-bar">
                    <div
                      className="risk-bar-fill"
                      style={{
                        width: `${
                          (route.risk_summary.high_miles / route.distance_miles) *
                          100
                        }%`,
                        backgroundColor: RISK_COLORS[3],
                      }}
                    />
                  </div>
                  <span className="risk-miles">
                    {route.risk_summary.high_miles.toFixed(1)} mi
                  </span>
                </div>
              )}
              {route.risk_summary.moderate_miles > 0 && (
                <div className="risk-bar-row">
                  <span className="risk-label">Moderate</span>
                  <div className="risk-bar">
                    <div
                      className="risk-bar-fill"
                      style={{
                        width: `${
                          (route.risk_summary.moderate_miles /
                            route.distance_miles) *
                          100
                        }%`,
                        backgroundColor: RISK_COLORS[2],
                      }}
                    />
                  </div>
                  <span className="risk-miles">
                    {route.risk_summary.moderate_miles.toFixed(1)} mi
                  </span>
                </div>
              )}
            </div>
            ) : (
              <div className="risk-all-low">All conditions: Low risk</div>
            )}
            <div className="max-risk">
              Max Risk: <strong>{route.risk_summary.max_risk_name}</strong>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
