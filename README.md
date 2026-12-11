# Weather-Aware Truck Routing

Choose a truck route from three alternatives using live weather, load weight, and travel time.

**Live:** https://weather-aware-truck-routing-peach.vercel.app

## Features

- Three distinct routes between an origin and a destination
- Weather sampled every 10, 25, or 50 miles, with a 0–48 hour forecast corridor on the map
- Risk from wind, rain, and snow, including load-weight rules
- Recommendation order:
  1. Fewest severe miles (no-travel counts as worse than severe)
  2. Fewest high-risk miles
  3. Fewest moderate-risk miles
  4. Lowest average risk
  5. Shortest travel time
- Map with colored routes, risk markers, and checkpoint details

## Tech stack

- React 18, TypeScript, Vite, Leaflet
- Django 6.1, Django REST Framework, Python 3.12
- OSRM, Nominatim, and Open-Meteo (no API keys)

## Structure

```
backend/          Django API (routing, risk, recommendation)
frontend/         React app
vercel.json       Single-project hosting
```

## Author

Parveen Jaiswal
