import { useState } from 'react';
import type { RouteAnalysisResponse, RouteRequest } from './types';
import { analyzeRoutes } from './services/api';
import RouteForm from './components/RouteForm';
import RouteMap from './components/RouteMap';
import RouteCards from './components/RouteCards';
import './App.css';

function App() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<RouteAnalysisResponse | null>(null);
  const [selectedRouteIndex, setSelectedRouteIndex] = useState<number | null>(null);
  const [loadWeight, setLoadWeight] = useState<number>(35000);

  const handleSubmit = async (request: RouteRequest) => {
    setLoading(true);
    setError(null);
    setAnalysis(null);
    setSelectedRouteIndex(null);
    setLoadWeight(request.load_weight);

    try {
      const result = await analyzeRoutes(request);
      setAnalysis(result);
      setSelectedRouteIndex(result.recommended_index);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Weather-Aware Truck Routing</h1>
        <p>Find the safest route based on weather conditions and load weight</p>
      </header>

      <div className="app-container">
        <div className="sidebar">
          <RouteForm onSubmit={handleSubmit} loading={loading} />
          
          {error && (
            <div className="error-message">
              <strong>Error:</strong> {error}
            </div>
          )}

          {analysis && (
            <RouteCards
              routes={analysis.routes}
              recommendedIndex={analysis.recommended_index}
              recommendationReason={analysis.recommendation_reason}
              selectedIndex={selectedRouteIndex}
              onSelectRoute={setSelectedRouteIndex}
            />
          )}
        </div>

        <div className="map-container">
          {analysis ? (
            <RouteMap
              analysis={analysis}
              selectedRouteIndex={selectedRouteIndex}
              loadWeight={loadWeight}
            />
          ) : (
            <div className="map-placeholder">
              <div className="placeholder-content">
                <h2>Welcome</h2>
                <p>Enter your route details to see weather-aware recommendations</p>
                <div className="placeholder-features">
                  <div className="feature">
                    <span className="feature-icon">🗺️</span>
                    <span>3 Route Options</span>
                  </div>
                  <div className="feature">
                    <span className="feature-icon">🌦️</span>
                    <span>Weather Analysis</span>
                  </div>
                  <div className="feature">
                    <span className="feature-icon">⚠️</span>
                    <span>Risk Assessment</span>
                  </div>
                  <div className="feature">
                    <span className="feature-icon">✅</span>
                    <span>Smart Recommendations</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
