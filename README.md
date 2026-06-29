# Weather App

Full-stack weather application for the PM Accelerator AI Engineer Intern technical assessment.

Completed assessment: **Tech Assessment #1 and Tech Assessment #2**.

The app lets a user search for real weather by city, town, landmark, postal code, or GPS coordinates, view current conditions and a 5-day forecast, save date-range location plans to SQLite, update or delete saved records, and export stored data as JSON, CSV, Markdown, or XML.

## Why This Matches the Brief

### Frontend requirements

- Location search supports city/town/landmark/postal-code style text and raw GPS coordinates.
- Browser geolocation lets users view weather for their current location.
- Current weather is shown with temperature, feels-like temperature, humidity, wind, rain, and the plain current condition.
- 5-day forecast is displayed as a clean temperature trend.
- Error states are handled for missing locations, invalid input, geolocation denial, external API failures, and invalid date ranges.
- UI is responsive across desktop, tablet, and phone breakpoints.
- Frontend is written in HTML, CSS, and JavaScript only. No Python or Java frontend framework is used.

### Backend requirements

- REST-style API endpoints are implemented with Python standard-library HTTP handling.
- SQLite is used for persistence.
- CREATE stores a location, validated date range, notes, resolved coordinates, and retrieved weather data.
- READ lists all saved requests and reads individual request records.
- UPDATE refreshes a saved request after validating the new location/date range.
- DELETE removes saved records.
- Data export is available in JSON, CSV, Markdown, and XML.
- Extra API integrations include Open-Meteo Air Quality, OpenStreetMap/Nominatim location fallback and map links, and Wikipedia location context.

## Tech Stack

- Frontend: HTML, CSS, vanilla JavaScript, Three.js, anime.js
- Backend: Python 3 standard library
- Database: SQLite
- Weather APIs: Open-Meteo Forecast, Archive, Geocoding, and Air Quality APIs
- Extra context APIs: OpenStreetMap/Nominatim, Wikipedia summary API, and OpenStreetMap map links

No paid API key is required. Open-Meteo, OpenStreetMap/Nominatim, Wikimedia, and Unsplash-hosted visual assets are used without hardcoded secrets.

## Project Structure

```text
.
|-- app.py
|-- static/
|   |-- index.html
|   |-- styles.css
|   `-- app.js
|-- data/
|   `-- weather_app.sqlite3        # created automatically at runtime
|-- requirements.txt
|-- DEMO_VIDEO_SCRIPT.md
|-- src/                           # optional previous analysis notebook
|-- reports/                       # optional previous analysis report
`-- outputs/                       # optional previous analysis outputs
```

## How to Run

1. Use Python 3.10 or newer.

2. Install requirements. The app uses the Python standard library only, so this command is intentionally lightweight:

```bash
pip install -r requirements.txt
```

3. Start the server:

```bash
python app.py
```

4. Open the app:

```text
http://127.0.0.1:8000
```

To use another port:

```bash
python app.py 8080
```

## API Endpoints

```text
GET    /api/health
GET    /api/weather?location=Mumbai
GET    /api/weather?latitude=19.076&longitude=72.8777
GET    /api/records
GET    /api/records/{id}
POST   /api/records
PUT    /api/records/{id}
DELETE /api/records/{id}
GET    /api/export?format=json
GET    /api/export?format=csv
GET    /api/export?format=md
GET    /api/export?format=xml
```

Example create request:

```json
{
  "location": "Mumbai",
  "start_date": "2026-06-29",
  "end_date": "2026-07-03",
  "notes": "Monsoon travel planning"
}
```

## Validation Rules

- Location is required unless latitude and longitude are provided.
- Latitude must be between -90 and 90.
- Longitude must be between -180 and 180.
- Date format must be `YYYY-MM-DD`.
- Start date cannot be after end date.
- Date range is limited to 31 days to keep requests focused and responsive.
- Historical requests cannot start before 1940-01-01.
- Forecast requests cannot extend more than 16 days into the future.

## PM Accelerator Requirement

The app includes a PM Accelerator note in the footer. The PM Accelerator description is intentionally short and professional so it fits naturally in the product instead of appearing as a pasted block of text.

## Demo Video

Use `DEMO_VIDEO_SCRIPT.md` for a 1-2 minute walkthrough covering:

- the app UI,
- real-time weather lookup,
- current-location lookup,
- 5-day forecast,
- CRUD persistence,
- export formats,
- error handling,
- and the code structure.

## Notes for Evaluators

The repository also contains an earlier weather trend analysis notebook and report. The main technical-assessment deliverable is the full-stack app in `app.py` and `static/`.
