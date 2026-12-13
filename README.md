# Weather-Aware Truck Routing

Plan a truck trip around the weather you will actually drive into. The app compares up to three truck routes using the forecast for the time you are expected to reach each point, takes the load weight into account, and recommends the safest one.

- **Live demo:** https://weather-truck-routing-frontend.vercel.app
- **API documentation (Swagger):** https://weather-truck-routing-eight.vercel.app/api/docs

## Features

- Truck routing with up to three alternative routes
- Weather checkpoints every 10, 25 or 50 miles, each with its estimated arrival time
- Risk levels for wind, rain and snow, adjusted for the weight of the load
- A recommended route, with the reasons for the choice
- A map with colour-coded checkpoints, plus a checkpoint table
- A heatmap of the route corridor (risk, wind, rain or snow) with a forecast slider covering the 48 hours after departure

## Using the app

1. Enter the origin, destination, departure time and cargo weight in pounds.
2. Choose how far apart the checkpoints should be, then plan the trip.
3. Compare the routes. Click a route to select it, or a checkpoint to see its arrival time and weather.
4. Move the slider, or press play, to watch conditions change along the corridor.

## Risk levels

Each checkpoint takes the worst of its wind, rain and snow levels.

| | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | below 25 | 25 to below 35 | 35 to below 45 | 45 to below 55 | 55 and above |
| Rain (in/hr) | below 0.10 | 0.10 to below 0.25 | 0.25 to below 0.50 | 0.50 to 1.00 | above 1.00 |
| Snow (in/hr) | below 0.5 | 0.5 to below 1.0 | 1.0 to below 2.0 | 2.0 to 3.0 | above 3.0 |

Heavy loads raise the wind level:

| Wind (mph) | Cargo weight | Level |
|---|---|---|
| 55 and above | any | No Travel |
| 45 to below 55 | over 30,000 lb | No Travel |
| 35 to below 45 | over 40,000 lb | Severe |

## Route recommendation

Routes are compared in this order, and the first difference decides:

1. Fewest No Travel miles
2. Fewest miles without a forecast, so a route cannot look safe only because its weather is unknown
3. Fewest Severe miles
4. Fewest High miles
5. Lowest average risk, weighted by distance
6. Shortest travel time

A route with No Travel miles is marked "Not recommended". If every route has some, the best one is labelled "Least exposed" and the app advises against travelling.

## How it works

```
React (Vite + TypeScript) -- POST /api/plan ------> Django REST Framework
                          -- POST /api/heatmap --->   |- TomTom Search   (place search)
                          -- GET  /api/geocode --->   |- TomTom Routing  (truck mode)
                                                      |- Open-Meteo      (hourly forecast)
                                                      '- risk, sampling, ranking, corridor
```

The backend has no database. Forecasts are cached in memory for 30 minutes.

| Folder | Contents |
|---|---|
| `backend/trips/domain/` | Risk rules, sampling, ranking and geometry, with no network or framework code |
| `backend/trips/providers/` | Clients for the routing, search and weather services |
| `backend/trips/services/` | Trip planning, route options and heatmap data |
| `backend/trips/api/` | Request validation and endpoints |
| `frontend/src/` | React app: form, route list, checkpoint table and MapLibre map |

### Forecasts and arrival times

- Arrival times come from the routing service's distance and time progress. If that is unavailable, the total duration is spread in proportion to distance.
- Wind is the sustained speed at 10 m for the hour nearest the arrival time. Gusts are shown in the checkpoint details but do not affect the risk level.
- Rain and snow are hourly totals, so an arrival at 14:20 uses the value for the hour ending at 15:00. Snow is measured as depth per hour.
- Each checkpoint represents the road halfway to its neighbours, so every mile of a route is counted once.
- Points beyond the available forecast are shown in grey and reported as unavailable, never as Low.

### Routes

- Alternatives that share more than 90% of their road count as one route. Additional routes are then built through a point near the middle of the trip and labelled "Constructed". If three distinct routes still cannot be found, the app says so.
- Routing uses the cargo weight plus an empty tractor and trailer (35,000 lb). The risk rules use the cargo weight alone, up to 80,000 lb.

### Heatmap

The heatmap is loaded once per trip and drawn as a smooth image in the browser, so moving the slider sends no requests. It shows the forecast across the whole corridor at the chosen time, not the weather at the truck's position. Exact values are in the checkpoint details and table.

## Running locally

Requires Python 3.12 or later and Node 20 or later.

### Keys

The backend needs two values in `backend/.env`. Both stay on the server; never commit them.

**`TOMTOM_API_KEY`** (routing and place search, free tier)

1. Create an account at https://developer.tomtom.com.
2. Open the API keys page in your dashboard and copy your key, or create a new one.
3. Make sure the key has access to the Routing API and the Search API.

**`DJANGO_SECRET_KEY`** (any long random string that you generate yourself)

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Weather (Open-Meteo) and the basemap (OpenFreeMap) need no key. Set `VITE_MAP_STYLE` to use a different map style.

### Start the app

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                    # set TOMTOM_API_KEY and DJANGO_SECRET_KEY
python manage.py runserver                              # http://127.0.0.1:8000

# frontend (second terminal)
cd frontend
npm install
npm run dev                                             # http://localhost:5173
```

The development server forwards `/api` to Django.

## Testing

```bash
# backend
ruff check . && ruff format --check . && pytest

# frontend
npm run lint && npm test && npm run build
```

Backend tests cover the risk thresholds, load rules, ranking, geometry and the API, with external services mocked. Frontend tests cover formatting, heatmap colouring, map data and API error messages. GitHub Actions runs all checks on every push.

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/plan` | Routes, checkpoints, risk levels and recommendation |
| `POST /api/heatmap` | Corridor forecast for the slider |
| `GET /api/geocode` | Place suggestions |

Full request and response details are in Swagger UI at `/api/docs`; the OpenAPI schema is at `/api/schema`.

## Deployment

The live app is two Vercel projects built from this repository:

| Project | Root directory | Environment variables |
|---|---|---|
| Backend | `backend` | `DJANGO_SECRET_KEY`, `TOMTOM_API_KEY`, `DJANGO_ALLOWED_HOSTS` (its own hostname), `DJANGO_DEBUG=0` |
| Frontend | `frontend` | none |

`frontend/vercel.json` forwards `/api` to the backend; update the address there if the backend moves. The included `Dockerfile` and `render.yaml` can instead serve both from a single Django app.

## Limitations

- Truck height, length and hazardous-material restrictions are not taken into account.
- Arrival times do not include rest breaks or live traffic.
- Forecasts are model estimates. Open-Meteo's free tier is for non-commercial use.
- Open-Meteo limits requests per IP address (600 locations a minute, 5,000 an hour, 10,000 a day). One plan uses at most 450, so very long trips need a wider checkpoint spacing, and a shared hosting address can exhaust the allowance.
- The weather cache and request limits are held in memory, so on serverless hosting each instance keeps its own.
