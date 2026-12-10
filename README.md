# Weather-Aware Truck Routing

A full-stack web application that helps truck drivers choose the safest route based on real-time weather conditions, load weight, and travel time.

## Live Demo

[Deployment link placeholder]

## Features

- **Smart Route Generation**: Get 3 alternative routes between any origin and destination
- **Weather Analysis**: Sample weather conditions at configurable intervals (10, 25, or 50 miles)
- **Risk Assessment**: Classify weather risk using industry-standard thresholds for wind, rain, and snow
- **Load-Specific Rules**: Apply specialized risk calculations based on truck load weight
- **Intelligent Recommendations**: Automatically recommend the safest route prioritizing:
  1. Fewest Severe weather miles
  2. Fewest High-risk miles
  3. Lowest average risk
  4. Shortest travel time
- **Interactive Map**: Visualize all routes with color-coded risk markers and detailed checkpoint information
- **Real-time ETAs**: Calculate estimated arrival times for each checkpoint along the route

## Tech Stack

**Frontend:**
- React 18 with TypeScript
- Vite for build tooling
- Leaflet for interactive maps
- Modern CSS with responsive design

**Backend:**
- Django 6.1 with Django REST Framework
- Python 3.12
- Comprehensive pytest test suite

**APIs:**
- OSRM for routing
- Nominatim for geocoding
- Open-Meteo for weather forecasts

## Risk Logic

The application uses the following weather risk thresholds:

| Condition | Low | Moderate | High | Severe | No Travel |
|-----------|-----|----------|------|--------|-----------|
| Wind (mph) | <25 | 25-34 | 35-44 | 45-54 | ≥55 |
| Rain (in/hr) | <0.10 | 0.10-0.25 | 0.25-0.50 | 0.50-1.00 | >1.00 |
| Snow (in/hr) | <0.5 | 0.5-1.0 | 1.0-2.0 | 2.0-3.0 | >3.0 |

**Load-specific rules:**
- Wind ≥55 mph → No Travel (any load)
- Wind 45-54 mph + load >30,000 lbs → No Travel
- Wind 35-44 mph + load >40,000 lbs → Severe risk

## Project Structure

```
truck-routing/
├── backend/              # Django REST API
│   ├── config/          # Django settings
│   ├── routing/         # Main application
│   │   ├── services.py  # External API integrations
│   │   ├── risk.py      # Risk classification logic
│   │   ├── recommendation.py  # Route recommendation
│   │   ├── analyzer.py  # Route analysis orchestration
│   │   ├── views.py     # API endpoints
│   │   └── tests.py     # Comprehensive test suite
│   └── requirements.txt
│
└── frontend/            # React application
    ├── src/
    │   ├── components/  # UI components
    │   ├── services/    # API client
    │   ├── types/       # TypeScript definitions
    │   └── App.tsx      # Main application
    └── package.json
```

## Author

Parveen Jaiswal
