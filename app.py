from __future__ import annotations

import csv
import io
import json
import mimetypes
import sqlite3
import sys
import traceback
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = BASE_DIR / "data" / "weather_app.sqlite3"
USER_AGENT = "SuryaWeatherAssessment/1.0 (technical-assessment)"
MAX_RANGE_DAYS = 31

WEATHER_CODES = {
    0: ("Clear sky", "sun"),
    1: ("Mainly clear", "sun"),
    2: ("Partly cloudy", "part-cloud"),
    3: ("Overcast", "cloud"),
    45: ("Fog", "fog"),
    48: ("Rime fog", "fog"),
    51: ("Light drizzle", "drizzle"),
    53: ("Moderate drizzle", "drizzle"),
    55: ("Dense drizzle", "drizzle"),
    61: ("Slight rain", "rain"),
    63: ("Moderate rain", "rain"),
    65: ("Heavy rain", "rain"),
    71: ("Slight snow", "snow"),
    73: ("Moderate snow", "snow"),
    75: ("Heavy snow", "snow"),
    80: ("Rain showers", "rain"),
    81: ("Heavy showers", "rain"),
    82: ("Violent showers", "storm"),
    95: ("Thunderstorm", "storm"),
    96: ("Thunderstorm with hail", "storm"),
    99: ("Severe thunderstorm", "storm"),
}


class AppError(Exception):
    def __init__(self, status: int, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.details = details or {}


@dataclass
class Location:
    name: str
    country: str
    latitude: float
    longitude: float
    timezone: str
    admin1: str = ""

    @property
    def display_name(self) -> str:
        bits = [self.name, self.admin1, self.country]
        return ", ".join(bit for bit in bits if bit)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_date(value: str, field_name: str) -> date:
    if not value:
        raise AppError(400, f"{field_name} is required.")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise AppError(400, f"{field_name} must use YYYY-MM-DD format.") from exc


def validate_date_range(start: str, end: str) -> tuple[date, date]:
    start_date = parse_date(start, "start_date")
    end_date = parse_date(end, "end_date")
    if start_date > end_date:
        raise AppError(400, "start_date cannot be after end_date.")
    if (end_date - start_date).days + 1 > MAX_RANGE_DAYS:
        raise AppError(400, f"Please keep date ranges to {MAX_RANGE_DAYS} days or less.")
    if start_date < date(1940, 1, 1):
        raise AppError(400, "Open-Meteo historical data starts at 1940-01-01.")
    if end_date > date.today() + timedelta(days=16):
        raise AppError(400, "Forecast requests can go up to 16 days from today.")
    return start_date, end_date


def request_json(url: str, params: dict[str, Any], timeout: int = 15) -> dict[str, Any]:
    query = urllib.parse.urlencode(params, doseq=True)
    request = urllib.request.Request(
        f"{url}?{query}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise AppError(exc.code, "External weather service returned an error.", {"body": body[:500]}) from exc
    except urllib.error.URLError as exc:
        raise AppError(502, "Could not reach the external weather service.") from exc
    except json.JSONDecodeError as exc:
        raise AppError(502, "External service returned invalid JSON.") from exc


def resolve_location(payload: dict[str, Any]) -> Location:
    lat = payload.get("latitude")
    lon = payload.get("longitude")
    if lat not in (None, "") and lon not in (None, ""):
        try:
            latitude = float(lat)
            longitude = float(lon)
        except (TypeError, ValueError) as exc:
            raise AppError(400, "Latitude and longitude must be numbers.") from exc
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise AppError(400, "Latitude or longitude is outside the valid range.")
        data = request_json(
            "https://api.open-meteo.com/v1/forecast",
            {"latitude": latitude, "longitude": longitude, "timezone": "auto", "current": "temperature_2m"},
        )
        timezone_name = data.get("timezone") or "UTC"
        return Location("Current GPS location", "", latitude, longitude, timezone_name)

    query = str(payload.get("location") or "").strip()
    if not query:
        raise AppError(400, "Enter a city, postal code, landmark, or GPS coordinates.")

    if "," in query:
        first, second = [part.strip() for part in query.split(",", 1)]
        try:
            return resolve_location({"latitude": float(first), "longitude": float(second)})
        except ValueError:
            pass

    data = request_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": query, "count": 5, "language": "en", "format": "json"},
    )
    results = data.get("results") or []
    if not results:
        return resolve_with_nominatim(query)
    best = results[0]
    return Location(
        name=best.get("name") or query,
        country=best.get("country") or "",
        admin1=best.get("admin1") or "",
        latitude=float(best["latitude"]),
        longitude=float(best["longitude"]),
        timezone=best.get("timezone") or "UTC",
    )


def resolve_with_nominatim(query: str) -> Location:
    data = request_json(
        "https://nominatim.openstreetmap.org/search",
        {"q": query, "format": "json", "limit": 1, "addressdetails": 1},
    )
    if not isinstance(data, list) or not data:
        raise AppError(404, "Location not found. Try a more specific city, postal code, landmark, or coordinates.")
    best = data[0]
    address = best.get("address") or {}
    name = (
        address.get("city")
        or address.get("town")
        or address.get("village")
        or address.get("suburb")
        or address.get("county")
        or query
    )
    location = Location(
        name=name,
        country=address.get("country") or "",
        admin1=address.get("state") or "",
        latitude=float(best["lat"]),
        longitude=float(best["lon"]),
        timezone="auto",
    )
    timezone_data = request_json(
        "https://api.open-meteo.com/v1/forecast",
        {"latitude": location.latitude, "longitude": location.longitude, "timezone": "auto", "current": "temperature_2m"},
    )
    location.timezone = timezone_data.get("timezone") or "UTC"
    return location


def condition_for(code: int | None) -> dict[str, str]:
    label, icon = WEATHER_CODES.get(int(code or 0), ("Unknown", "cloud"))
    return {"label": label, "icon": icon}


def enrich_current_weather(current: dict[str, Any], current_units: dict[str, Any]) -> dict[str, Any]:
    code = current.get("weather_code")
    condition = condition_for(code)
    return {
        "time": current.get("time"),
        "temperature": current.get("temperature_2m"),
        "temperature_unit": current_units.get("temperature_2m", "degC"),
        "feels_like": current.get("apparent_temperature"),
        "relative_humidity": current.get("relative_humidity_2m"),
        "precipitation": current.get("precipitation"),
        "wind_speed": current.get("wind_speed_10m"),
        "wind_direction": current.get("wind_direction_10m"),
        "weather_code": code,
        "condition": condition["label"],
        "icon": condition["icon"],
    }


def summarize_daily(daily: dict[str, list[Any]]) -> list[dict[str, Any]]:
    rows = []
    times = daily.get("time") or []
    for index, day in enumerate(times):
        code = get_index(daily, "weather_code", index)
        condition = condition_for(code)
        rows.append(
            {
                "date": day,
                "temperature_max": get_index(daily, "temperature_2m_max", index),
                "temperature_min": get_index(daily, "temperature_2m_min", index),
                "precipitation_probability": get_index(daily, "precipitation_probability_max", index),
                "precipitation_sum": get_index(daily, "precipitation_sum", index),
                "uv_index": get_index(daily, "uv_index_max", index),
                "weather_code": code,
                "condition": condition["label"],
                "icon": condition["icon"],
            }
        )
    return rows


def get_index(data: dict[str, list[Any]], key: str, index: int) -> Any:
    values = data.get(key) or []
    return values[index] if index < len(values) else None


def fetch_forecast(location: Location, days: int = 5) -> dict[str, Any]:
    data = request_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "timezone": location.timezone,
            "forecast_days": days,
            "current": [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
                "wind_direction_10m",
            ],
            "daily": [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_probability_max",
                "precipitation_sum",
                "uv_index_max",
            ],
        },
    )
    air_quality = fetch_air_quality(location)
    wiki = fetch_wikipedia_summary(location)
    return {
        "location": location.__dict__ | {"display_name": location.display_name},
        "current": enrich_current_weather(data.get("current") or {}, data.get("current_units") or {}),
        "daily": summarize_daily(data.get("daily") or {}),
        "air_quality": air_quality,
        "wikipedia": wiki,
        "map": {
            "openstreetmap_url": f"https://www.openstreetmap.org/?mlat={location.latitude}&mlon={location.longitude}#map=11/{location.latitude}/{location.longitude}",
            "coordinates": f"{location.latitude:.4f}, {location.longitude:.4f}",
        },
        "insights": build_insights(data.get("current") or {}, data.get("daily") or {}, air_quality),
    }


def fetch_air_quality(location: Location) -> dict[str, Any] | None:
    try:
        data = request_json(
            "https://air-quality-api.open-meteo.com/v1/air-quality",
            {
                "latitude": location.latitude,
                "longitude": location.longitude,
                "timezone": location.timezone,
                "current": ["us_aqi", "pm2_5", "ozone"],
            },
        )
        current = data.get("current") or {}
        return {
            "time": current.get("time"),
            "us_aqi": current.get("us_aqi"),
            "pm2_5": current.get("pm2_5"),
            "ozone": current.get("ozone"),
            "category": aqi_category(current.get("us_aqi")),
        }
    except AppError:
        return None


def fetch_wikipedia_summary(location: Location) -> dict[str, str] | None:
    title = location.name.replace(" ", "_")
    request = urllib.request.Request(
        f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    extract = data.get("extract")
    if not extract:
        return None
    return {
        "title": data.get("title") or location.name,
        "summary": extract,
        "url": (data.get("content_urls") or {}).get("desktop", {}).get("page", ""),
    }


def aqi_category(value: Any) -> str:
    if value is None:
        return "Unavailable"
    try:
        aqi = float(value)
    except (TypeError, ValueError):
        return "Unavailable"
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "Unhealthy for sensitive groups"
    if aqi <= 200:
        return "Unhealthy"
    if aqi <= 300:
        return "Very unhealthy"
    return "Hazardous"


def build_insights(current: dict[str, Any], daily: dict[str, list[Any]], air_quality: dict[str, Any] | None) -> list[str]:
    insights = []
    temp = current.get("temperature_2m")
    feels = current.get("apparent_temperature")
    wind = current.get("wind_speed_10m")
    rain_probability = get_index(daily, "precipitation_probability_max", 0)
    uv = get_index(daily, "uv_index_max", 0)

    if temp is not None and feels is not None and abs(float(temp) - float(feels)) >= 3:
        insights.append(f"It may feel noticeably different from the actual temperature ({feels} degC feels-like).")
    if rain_probability is not None and float(rain_probability) >= 50:
        insights.append(f"Rain risk is meaningful today ({rain_probability}%); plan footwear and commute time accordingly.")
    if uv is not None and float(uv) >= 6:
        insights.append(f"UV index reaches {uv}; sunscreen and shade matter even if the air feels mild.")
    if wind is not None and float(wind) >= 30:
        insights.append(f"Winds are elevated at {wind} km/h; check outdoor plans and two-wheeler travel comfort.")
    if air_quality and air_quality.get("us_aqi") is not None and float(air_quality["us_aqi"]) > 100:
        insights.append(f"Air quality is {air_quality['category']}; sensitive users may want a mask or indoor alternative.")
    if not insights:
        insights.append("No severe comfort warnings found, but check the forecast before long outdoor plans.")
    return insights


def fetch_daily_range(location: Location, start_date: date, end_date: date) -> dict[str, Any]:
    today = date.today()
    rows: list[dict[str, Any]] = []

    if start_date <= today - timedelta(days=1):
        historical_end = min(end_date, today - timedelta(days=1))
        rows.extend(fetch_daily_segment("archive", location, start_date, historical_end))

    if end_date >= today:
        forecast_start = max(start_date, today)
        rows.extend(fetch_daily_segment("forecast", location, forecast_start, end_date))

    rows = sorted(rows, key=lambda item: item["date"])
    temps = [item["temperature_mean"] for item in rows if item.get("temperature_mean") is not None]
    return {
        "location": location.__dict__ | {"display_name": location.display_name},
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": rows,
        "summary": {
            "days": len(rows),
            "average_temperature": round(sum(temps) / len(temps), 2) if temps else None,
            "minimum_temperature": min((item["temperature_min"] for item in rows if item.get("temperature_min") is not None), default=None),
            "maximum_temperature": max((item["temperature_max"] for item in rows if item.get("temperature_max") is not None), default=None),
            "total_precipitation": round(sum(float(item.get("precipitation_sum") or 0) for item in rows), 2),
        },
    }


def fetch_daily_segment(kind: str, location: Location, start_date: date, end_date: date) -> list[dict[str, Any]]:
    if start_date > end_date:
        return []
    base = "https://archive-api.open-meteo.com/v1/archive" if kind == "archive" else "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": location.latitude,
        "longitude": location.longitude,
        "timezone": location.timezone,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": ["temperature_2m_max", "temperature_2m_min", "temperature_2m_mean", "precipitation_sum", "weather_code"],
    }
    data = request_json(base, params)
    daily = data.get("daily") or {}
    rows = []
    for index, day in enumerate(daily.get("time") or []):
        code = get_index(daily, "weather_code", index)
        rows.append(
            {
                "date": day,
                "source": kind,
                "temperature_max": get_index(daily, "temperature_2m_max", index),
                "temperature_min": get_index(daily, "temperature_2m_min", index),
                "temperature_mean": get_index(daily, "temperature_2m_mean", index),
                "precipitation_sum": get_index(daily, "precipitation_sum", index),
                "weather_code": code,
                "condition": condition_for(code)["label"],
            }
        )
    return rows


def db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS weather_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_input TEXT NOT NULL,
                resolved_name TEXT NOT NULL,
                country TEXT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                timezone TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                weather_json TEXT NOT NULL,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def row_to_record(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "location_input": row["location_input"],
        "resolved_name": row["resolved_name"],
        "country": row["country"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "timezone": row["timezone"],
        "start_date": row["start_date"],
        "end_date": row["end_date"],
        "weather": json.loads(row["weather_json"]),
        "notes": row["notes"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_record(payload: dict[str, Any]) -> dict[str, Any]:
    start_date, end_date = validate_date_range(str(payload.get("start_date") or ""), str(payload.get("end_date") or ""))
    location = resolve_location(payload)
    weather = fetch_daily_range(location, start_date, end_date)
    now = utc_now()
    with db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO weather_requests
            (location_input, resolved_name, country, latitude, longitude, timezone, start_date, end_date, weather_json, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(payload.get("location") or location.display_name),
                location.display_name,
                location.country,
                location.latitude,
                location.longitude,
                location.timezone,
                start_date.isoformat(),
                end_date.isoformat(),
                json.dumps(weather),
                str(payload.get("notes") or ""),
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM weather_requests WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return row_to_record(row)


def list_records() -> list[dict[str, Any]]:
    with db() as conn:
        rows = conn.execute("SELECT * FROM weather_requests ORDER BY updated_at DESC, id DESC").fetchall()
    return [row_to_record(row) for row in rows]


def get_record(record_id: int) -> dict[str, Any]:
    with db() as conn:
        row = conn.execute("SELECT * FROM weather_requests WHERE id = ?", (record_id,)).fetchone()
    if not row:
        raise AppError(404, "Record not found.")
    return row_to_record(row)


def update_record(record_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    existing = get_record(record_id)
    location_input = str(payload.get("location") or existing["location_input"])
    start = str(payload.get("start_date") or existing["start_date"])
    end = str(payload.get("end_date") or existing["end_date"])
    start_date, end_date = validate_date_range(start, end)
    location = resolve_location({"location": location_input})
    weather = fetch_daily_range(location, start_date, end_date)
    now = utc_now()
    notes = str(payload.get("notes") if "notes" in payload else existing["notes"])
    with db() as conn:
        conn.execute(
            """
            UPDATE weather_requests
            SET location_input = ?, resolved_name = ?, country = ?, latitude = ?, longitude = ?,
                timezone = ?, start_date = ?, end_date = ?, weather_json = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                location_input,
                location.display_name,
                location.country,
                location.latitude,
                location.longitude,
                location.timezone,
                start_date.isoformat(),
                end_date.isoformat(),
                json.dumps(weather),
                notes,
                now,
                record_id,
            ),
        )
    return get_record(record_id)


def delete_record(record_id: int) -> dict[str, Any]:
    get_record(record_id)
    with db() as conn:
        conn.execute("DELETE FROM weather_requests WHERE id = ?", (record_id,))
    return {"deleted": True, "id": record_id}


def export_records(fmt: str) -> tuple[str, str, bytes]:
    records = list_records()
    fmt = (fmt or "json").lower()
    if fmt == "json":
        return "application/json", "weather-records.json", json.dumps(records, indent=2).encode("utf-8")
    if fmt == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["id", "resolved_name", "country", "latitude", "longitude", "start_date", "end_date", "avg_temp", "total_precipitation", "notes"],
        )
        writer.writeheader()
        for record in records:
            summary = record["weather"].get("summary") or {}
            writer.writerow(
                {
                    "id": record["id"],
                    "resolved_name": record["resolved_name"],
                    "country": record["country"],
                    "latitude": record["latitude"],
                    "longitude": record["longitude"],
                    "start_date": record["start_date"],
                    "end_date": record["end_date"],
                    "avg_temp": summary.get("average_temperature"),
                    "total_precipitation": summary.get("total_precipitation"),
                    "notes": record["notes"],
                }
            )
        return "text/csv", "weather-records.csv", output.getvalue().encode("utf-8")
    if fmt == "md":
        lines = ["# Weather Request Export", ""]
        for record in records:
            summary = record["weather"].get("summary") or {}
            lines.extend(
                [
                    f"## Record {record['id']}: {record['resolved_name']}",
                    f"- Date range: {record['start_date']} to {record['end_date']}",
                    f"- Average temperature: {summary.get('average_temperature')} degC",
                    f"- Total precipitation: {summary.get('total_precipitation')} mm",
                    f"- Notes: {record['notes'] or 'None'}",
                    "",
                ]
            )
        return "text/markdown", "weather-records.md", "\n".join(lines).encode("utf-8")
    if fmt == "xml":
        parts = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>", "<weatherRecords>"]
        for record in records:
            summary = record["weather"].get("summary") or {}
            parts.extend(
                [
                    f"  <record id=\"{record['id']}\">",
                    f"    <location>{escape(record['resolved_name'])}</location>",
                    f"    <country>{escape(record['country'] or '')}</country>",
                    f"    <startDate>{record['start_date']}</startDate>",
                    f"    <endDate>{record['end_date']}</endDate>",
                    f"    <averageTemperature>{summary.get('average_temperature')}</averageTemperature>",
                    f"    <totalPrecipitation>{summary.get('total_precipitation')}</totalPrecipitation>",
                    f"    <notes>{escape(record['notes'] or '')}</notes>",
                    "  </record>",
                ]
            )
        parts.append("</weatherRecords>")
        return "application/xml", "weather-records.xml", "\n".join(parts).encode("utf-8")
    raise AppError(400, "Unsupported export format. Choose json, csv, md, or xml.")


class WeatherHandler(SimpleHTTPRequestHandler):
    server_version = "WeatherAssessment/1.0"

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def do_GET(self) -> None:
        try:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/api/health":
                self.send_json({"ok": True, "database": str(DB_PATH)})
            elif parsed.path == "/api/weather":
                params = urllib.parse.parse_qs(parsed.query)
                payload = {key: values[-1] for key, values in params.items()}
                location = resolve_location(payload)
                self.send_json(fetch_forecast(location))
            elif parsed.path == "/api/records":
                self.send_json({"records": list_records()})
            elif parsed.path.startswith("/api/records/"):
                self.send_json(get_record(int(parsed.path.rsplit("/", 1)[-1])))
            elif parsed.path == "/api/export":
                params = urllib.parse.parse_qs(parsed.query)
                content_type, filename, content = export_records((params.get("format") or ["json"])[0])
                self.send_bytes(content, content_type, filename)
            else:
                if parsed.path == "/":
                    self.path = "/index.html"
                return super().do_GET()
        except Exception as exc:
            self.handle_error(exc)

    def do_POST(self) -> None:
        try:
            if self.path == "/api/records":
                self.send_json(create_record(self.read_json()), 201)
            else:
                raise AppError(404, "Endpoint not found.")
        except Exception as exc:
            self.handle_error(exc)

    def do_PUT(self) -> None:
        try:
            if self.path.startswith("/api/records/"):
                record_id = int(self.path.rsplit("/", 1)[-1])
                self.send_json(update_record(record_id, self.read_json()))
            else:
                raise AppError(404, "Endpoint not found.")
        except Exception as exc:
            self.handle_error(exc)

    def do_DELETE(self) -> None:
        try:
            if self.path.startswith("/api/records/"):
                record_id = int(self.path.rsplit("/", 1)[-1])
                self.send_json(delete_record(record_id))
            else:
                raise AppError(404, "Endpoint not found.")
        except Exception as exc:
            self.handle_error(exc)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise AppError(400, "Request body must be valid JSON.") from exc

    def send_json(self, payload: Any, status: int = 200) -> None:
        content = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_bytes(self, content: bytes, content_type: str, filename: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def handle_error(self, exc: Exception) -> None:
        if isinstance(exc, AppError):
            self.send_json({"error": exc.message, "details": exc.details}, exc.status)
            return
        traceback.print_exc()
        self.send_json({"error": "Unexpected server error."}, 500)

    def guess_type(self, path: str) -> str:
        guess, _ = mimetypes.guess_type(path)
        if path.endswith(".js"):
            return "application/javascript"
        return guess or "application/octet-stream"

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        super().end_headers()


def main() -> None:
    init_db()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), WeatherHandler)
    print(f"Weather app running at http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")


if __name__ == "__main__":
    main()
