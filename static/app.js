const weatherForm = document.querySelector("#weather-form");
const locationInput = document.querySelector("#location-input");
const weatherResult = document.querySelector("#weather-result");
const weatherError = document.querySelector("#weather-error");
const weatherLoading = document.querySelector("#weather-loading");
const currentLocationButton = document.querySelector("#current-location-button");
const weatherTemplate = document.querySelector("#weather-template");
const weatherEmpty = document.querySelector("#weather-empty");
const currentPlace = document.querySelector(".js-current-place");
const currentDate = document.querySelector(".js-current-date");
const sideLocation = document.querySelector(".js-side-location");
const miniMap = document.querySelector(".js-mini-map");
const photoCurrent = document.querySelector(".photo-current");
const photoNext = document.querySelector(".photo-next");

const recordForm = document.querySelector("#record-form");
const recordId = document.querySelector("#record-id");
const recordLocation = document.querySelector("#record-location");
const startDate = document.querySelector("#start-date");
const endDate = document.querySelector("#end-date");
const recordNotes = document.querySelector("#record-notes");
const saveRecordButton = document.querySelector("#save-record-button");
const resetRecordButton = document.querySelector("#reset-record-button");
const recordsList = document.querySelector("#records-list");
const recordError = document.querySelector("#record-error");
const refreshRecordsButton = document.querySelector("#refresh-records-button");
const exportFormat = document.querySelector("#export-format");
const exportButton = document.querySelector("#export-button");

const WMO = {
  0: "Sunny",
  1: "Mainly clear",
  2: "Partly cloudy",
  3: "Cloudy",
  45: "Fog",
  48: "Fog",
  51: "Drizzle",
  53: "Drizzle",
  55: "Drizzle",
  61: "Rainy",
  63: "Rainy",
  65: "Heavy rain",
  71: "Snow",
  73: "Snow",
  75: "Heavy snow",
  80: "Rain showers",
  81: "Rain showers",
  82: "Violent showers",
  95: "Thunderstorm",
  96: "Thunderstorm",
  99: "Severe storm",
};

const API_IS_LOCAL = location.protocol !== "file:";
const LOCAL_RECORDS_KEY = "weather-app-records";
const BACKGROUNDS = {
  calm: "url('https://images.unsplash.com/photo-1500534623283-312aade485b7?auto=format&fit=crop&w=1800&q=82')",
  rain: "url('https://images.unsplash.com/photo-1515694346937-94d85e41e6f0?auto=format&fit=crop&w=1800&q=82')",
  snow: "url('https://images.unsplash.com/photo-1483664852095-d6cc6870702d?auto=format&fit=crop&w=1800&q=82')",
  wind: "url('https://images.unsplash.com/photo-1505672678657-cc7037095e60?auto=format&fit=crop&w=1800&q=82')",
  storm: "url('https://images.unsplash.com/photo-1500674425229-f692875b0ab7?auto=format&fit=crop&w=1800&q=82')",
};

function todayIso(offsetDays = 0) {
  const value = new Date();
  value.setDate(value.getDate() + offsetDays);
  return value.toISOString().slice(0, 10);
}

function setDefaultDates() {
  startDate.value = todayIso(0);
  endDate.value = todayIso(4);
  currentDate.textContent = `(${new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })})`;
}

function setBanner(element, message) {
  element.textContent = message || "";
  element.hidden = !message;
}

async function requestJson(url) {
  const response = await fetch(url);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error || data?.reason || "Request failed.");
  }
  return data;
}

function formatNumber(value, suffix = "", digits = 0) {
  if (value === null || value === undefined || value === "") return "N/A";
  return `${Number(value).toFixed(digits)}${suffix}`;
}

function conditionLabel(code) {
  return WMO[Number(code)] || "Weather";
}

async function resolveDirectLocation(payload) {
  if (payload.latitude && payload.longitude) {
    return {
      name: "Current location",
      display_name: "Current location",
      latitude: Number(payload.latitude),
      longitude: Number(payload.longitude),
      timezone: "auto",
      country: "",
      admin1: "",
    };
  }

  const query = (payload.location || "").trim();
  if (!query) throw new Error("Enter a city, landmark, postal code, or coordinates.");

  if (query.includes(",")) {
    const [lat, lon] = query.split(",").map((part) => Number(part.trim()));
    if (Number.isFinite(lat) && Number.isFinite(lon)) {
      return {
        name: "GPS coordinates",
        display_name: `${lat.toFixed(4)}, ${lon.toFixed(4)}`,
        latitude: lat,
        longitude: lon,
        timezone: "auto",
        country: "",
        admin1: "",
      };
    }
  }

  const geo = await requestJson(
    `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(query)}&count=1&language=en&format=json`,
  );
  if (!geo.results?.length) {
    const osm = await requestJson(
      `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(query)}&format=json&limit=1&addressdetails=1`,
    );
    if (!osm.length) throw new Error("Location not found. Try a more specific place.");
    const first = osm[0];
    const address = first.address || {};
    const name = address.city || address.town || address.village || address.suburb || query;
    return {
      name,
      display_name: [name, address.state, address.country].filter(Boolean).join(", "),
      latitude: Number(first.lat),
      longitude: Number(first.lon),
      timezone: "auto",
      country: address.country || "",
      admin1: address.state || "",
    };
  }
  const first = geo.results[0];
  return {
    name: first.name,
    display_name: [first.name, first.admin1, first.country].filter(Boolean).join(", "),
    latitude: first.latitude,
    longitude: first.longitude,
    timezone: first.timezone || "auto",
    country: first.country || "",
    admin1: first.admin1 || "",
  };
}

async function fetchDirectWeather(payload) {
  const loc = await resolveDirectLocation(payload);
  const params = new URLSearchParams({
    latitude: loc.latitude,
    longitude: loc.longitude,
    timezone: loc.timezone,
    forecast_days: "5",
    current: [
      "temperature_2m",
      "relative_humidity_2m",
      "apparent_temperature",
      "precipitation",
      "weather_code",
      "wind_speed_10m",
      "wind_direction_10m",
    ].join(","),
    daily: [
      "weather_code",
      "temperature_2m_max",
      "temperature_2m_min",
      "precipitation_probability_max",
      "precipitation_sum",
      "uv_index_max",
    ].join(","),
  });
  const forecast = await requestJson(`https://api.open-meteo.com/v1/forecast?${params.toString()}`);
  const current = forecast.current || {};
  const daily = forecast.daily || {};
  const days = (daily.time || []).map((day, index) => ({
    date: day,
    temperature_max: daily.temperature_2m_max?.[index],
    temperature_min: daily.temperature_2m_min?.[index],
    precipitation_probability: daily.precipitation_probability_max?.[index],
    precipitation_sum: daily.precipitation_sum?.[index],
    uv_index: daily.uv_index_max?.[index],
    weather_code: daily.weather_code?.[index],
    condition: conditionLabel(daily.weather_code?.[index]),
  }));
  return {
    location: { ...loc, display_name: loc.display_name || loc.name },
    current: {
      time: current.time,
      temperature: current.temperature_2m,
      feels_like: current.apparent_temperature,
      relative_humidity: current.relative_humidity_2m,
      precipitation: current.precipitation,
      wind_speed: current.wind_speed_10m,
      wind_direction: current.wind_direction_10m,
      weather_code: current.weather_code,
      condition: conditionLabel(current.weather_code),
    },
    daily: days,
    air_quality: null,
    map: {
      openstreetmap_url: `https://www.openstreetmap.org/?mlat=${loc.latitude}&mlon=${loc.longitude}#map=11/${loc.latitude}/${loc.longitude}`,
    },
  };
}

async function fetchWeather(payload) {
  if (!API_IS_LOCAL) return fetchDirectWeather(payload);
  try {
    const params = new URLSearchParams(payload);
    return await requestJson(`/api/weather?${params.toString()}`);
  } catch (error) {
    console.warn("Local weather endpoint failed; using direct Open-Meteo lookup.", error);
    return fetchDirectWeather(payload);
  }
}

function sceneForWeather(data) {
  const code = Number(data.current.weather_code || 0);
  const text = `${data.current.condition || ""}`.toLowerCase();
  const wind = Number(data.current.wind_speed || 0);
  if ([95, 96, 99].includes(code) || text.includes("storm") || text.includes("thunder")) return "storm";
  if (text.includes("snow")) return "snow";
  if (wind >= 32) return "wind";
  if (text.includes("rain") || text.includes("drizzle") || Number(data.daily[0]?.precipitation_probability || 0) >= 45) return "rain";
  return "calm";
}

function weatherSentence(data) {
  const condition = data.current.condition || "Weather";
  const rain = data.daily[0]?.precipitation_probability;
  const wind = data.current.wind_speed;
  if (condition.toLowerCase().includes("storm")) return "Unstable conditions. Keep travel flexible and check warnings before heading out.";
  if (condition.toLowerCase().includes("rain")) return `Rain risk is ${formatNumber(rain, "%")}. Carry protection and expect slower movement.`;
  if (Number(wind || 0) >= 32) return `Wind is moving at ${formatNumber(wind, " km/h")}. Outdoor plans may feel less comfortable.`;
  return "Live data is ready for the selected area, with the five-day temperature curve below.";
}

function setScene(data) {
  const scene = sceneForWeather(data);
  document.body.dataset.scene = scene;
  crossfadeBackground(BACKGROUNDS[scene] || BACKGROUNDS.calm);
  updateAtmosphere(scene);
}

function crossfadeBackground(backgroundImage) {
  if (!photoCurrent || !photoNext || photoCurrent.style.backgroundImage === backgroundImage) return;
  photoNext.style.backgroundImage = backgroundImage;
  photoNext.style.opacity = "1";
  window.setTimeout(() => {
    photoCurrent.style.backgroundImage = backgroundImage;
    photoNext.style.opacity = "0";
  }, 920);
}

function updateMiniMap(location) {
  const lat = Number(location.latitude);
  const lon = Number(location.longitude);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;
  const delta = 0.08;
  const bbox = [lon - delta, lat - delta, lon + delta, lat + delta].map((value) => value.toFixed(5)).join("%2C");
  miniMap.src = `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${lat.toFixed(5)}%2C${lon.toFixed(5)}`;
  sideLocation.href = `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=12/${lat}/${lon}`;
}

function renderForecastLine(svg, days) {
  const temps = days.map((day) => Number(day.temperature_max ?? day.temperature_min ?? 0));
  const min = Math.min(...temps);
  const max = Math.max(...temps);
  const spread = Math.max(1, max - min);
  const points = temps.map((temp, index) => {
    const x = 34 + (index * 692) / Math.max(1, temps.length - 1);
    const y = 130 - ((temp - min) / spread) * 82;
    return [x, y];
  });
  const d = points
    .map(([x, y], index) => {
      if (index === 0) return `M ${x} ${y}`;
      const [px, py] = points[index - 1];
      const cx = (px + x) / 2;
      return `C ${cx} ${py}, ${cx} ${y}, ${x} ${y}`;
    })
    .join(" ");
  const dots = points.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5.5" fill="#fff"/>`).join("");
  svg.innerHTML = `<path d="${d}" fill="none" stroke="rgba(255,255,255,.66)" stroke-width="2"/><path d="${d}" fill="none" stroke="rgba(127,228,255,.18)" stroke-width="9"/>${dots}`;
}

function renderWeather(data) {
  const fragment = weatherTemplate.content.cloneNode(true);
  const current = data.current || {};
  const today = data.daily?.[0] || {};
  currentPlace.textContent = data.location.display_name || data.location.name;
  sideLocation.textContent = data.location.display_name || data.location.name;
  updateMiniMap(data.location);
  recordLocation.value = data.location.display_name || data.location.name || recordLocation.value;
  setScene(data);

  fragment.querySelector(".js-temp").textContent = formatNumber(current.temperature, "\u00b0");
  fragment.querySelector(".js-high").textContent = formatNumber(today.temperature_max, "\u00b0");
  fragment.querySelector(".js-low").textContent = formatNumber(today.temperature_min, "\u00b0");
  fragment.querySelector(".js-condition").textContent = current.condition || "Weather";
  fragment.querySelector(".js-weather-copy").textContent = weatherSentence(data);
  fragment.querySelector(".js-feels").textContent = formatNumber(current.feels_like, "\u00b0C");
  fragment.querySelector(".js-humidity").textContent = formatNumber(current.relative_humidity, "%");
  fragment.querySelector(".js-wind").textContent = formatNumber(current.wind_speed, " km/h");
  fragment.querySelector(".js-rain").textContent = formatNumber(current.precipitation, " mm", 1);
  fragment.querySelector(".js-aqi").textContent = data.air_quality?.us_aqi ? `${data.air_quality.us_aqi}` : "Live";

  const forecast = fragment.querySelector(".js-forecast");
  forecast.innerHTML = "";
  data.daily.slice(0, 5).forEach((day) => {
    const item = document.createElement("article");
    item.className = "forecast-day";
    item.innerHTML = `
      <time datetime="${day.date}">${new Date(day.date).toLocaleDateString(undefined, { weekday: "long" })}</time>
      <strong>${formatNumber(day.temperature_max, "\u00b0")}</strong>
    `;
    forecast.append(item);
  });
  renderForecastLine(fragment.querySelector(".js-forecast-line"), data.daily.slice(0, 5));
  weatherResult.replaceChildren(fragment);
  weatherResult.hidden = false;
  weatherEmpty.hidden = true;
  if (window.anime) {
    anime({
      targets: [".hero-reading", ".metric-line div", ".forecast-day"],
      opacity: [0, 1],
      translateY: [14, 0],
      delay: anime.stagger(55),
      duration: 650,
      easing: "easeOutCubic",
    });
  }
}

async function lookupWeather(payload) {
  setBanner(weatherError, "");
  weatherResult.hidden = true;
  weatherLoading.hidden = false;
  try {
    const data = await fetchWeather(payload);
    renderWeather(data);
  } catch (error) {
    setBanner(weatherError, error.message || "Weather lookup failed.");
  } finally {
    weatherLoading.hidden = true;
  }
}

async function api(path, options = {}) {
  if (!API_IS_LOCAL) throw new Error("Run python app.py to use saved plans and downloads.");
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) throw new Error(typeof data === "object" && data.error ? data.error : "Request failed.");
  return data;
}

function readLocalRecords() {
  try {
    return JSON.parse(localStorage.getItem(LOCAL_RECORDS_KEY) || "[]");
  } catch {
    return [];
  }
}

function writeLocalRecords(records) {
  localStorage.setItem(LOCAL_RECORDS_KEY, JSON.stringify(records));
}

async function createLocalRecord(payload) {
  const weather = await fetchDirectWeather({ location: payload.location });
  const summary = {
    average_temperature: weather.current.temperature,
    total_precipitation: weather.daily.reduce((sum, day) => sum + Number(day.precipitation_sum || 0), 0),
  };
  const records = readLocalRecords();
  const record = {
    id: Date.now(),
    location_input: payload.location,
    resolved_name: weather.location.display_name || payload.location,
    start_date: payload.start_date,
    end_date: payload.end_date,
    notes: payload.notes || "",
    weather: { ...weather, summary },
  };
  records.unshift(record);
  writeLocalRecords(records.slice(0, 12));
  return record;
}

async function updateLocalRecord(id, payload) {
  const records = readLocalRecords();
  const index = records.findIndex((record) => Number(record.id) === Number(id));
  if (index === -1) return createLocalRecord(payload);
  const updated = await createLocalRecord(payload);
  updated.id = Number(id);
  records[index] = updated;
  writeLocalRecords(records);
  return updated;
}

function deleteLocalRecord(id) {
  writeLocalRecords(readLocalRecords().filter((record) => Number(record.id) !== Number(id)));
}

function resetRecordForm() {
  recordId.value = "";
  recordForm.reset();
  setDefaultDates();
  saveRecordButton.textContent = "Keep";
}

async function loadRecords() {
  setBanner(recordError, "");
  recordsList.innerHTML = '<p class="empty-state">Loading...</p>';
  try {
    const data = await api("/api/records");
    renderRecords(data.records);
  } catch (error) {
    renderRecords(readLocalRecords());
  }
}

function renderRecords(records) {
  recordsList.innerHTML = "";
  if (!records.length) {
    recordsList.innerHTML = '<p class="empty-state">No saved locations yet.</p>';
    return;
  }
  records.slice(0, 5).forEach((record) => {
    const summary = record.weather.summary || {};
    const card = document.createElement("article");
    card.className = "record-card";
    card.innerHTML = `
      <h3>${record.resolved_name}</h3>
      <p>${record.start_date} to ${record.end_date}${record.notes ? `, ${record.notes}` : ""}</p>
      <div class="record-meta">
        <span>${formatNumber(summary.average_temperature, "\u00b0C", 1)}</span>
        <span>${formatNumber(summary.total_precipitation, " mm", 1)}</span>
      </div>
      <div class="record-actions">
        <button type="button" data-action="edit">Edit</button>
        <button type="button" data-action="delete">Delete</button>
      </div>
    `;
    card.querySelector("[data-action='edit']").addEventListener("click", () => {
      recordId.value = record.id;
      recordLocation.value = record.location_input;
      startDate.value = record.start_date;
      endDate.value = record.end_date;
      recordNotes.value = record.notes || "";
      saveRecordButton.textContent = "Update";
    });
    card.querySelector("[data-action='delete']").addEventListener("click", async () => {
      if (!confirm(`Delete ${record.resolved_name}?`)) return;
      try {
        await api(`/api/records/${record.id}`, { method: "DELETE" });
      } catch {
        deleteLocalRecord(record.id);
      }
      await loadRecords();
    });
    recordsList.append(card);
  });
}

weatherForm.addEventListener("submit", (event) => {
  event.preventDefault();
  lookupWeather({ location: locationInput.value.trim() });
});

locationInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    lookupWeather({ location: locationInput.value.trim() });
  }
});

currentLocationButton.addEventListener("click", () => {
  if (!navigator.geolocation) {
    setBanner(weatherError, "Your browser does not support geolocation.");
    return;
  }
  weatherLoading.hidden = false;
  navigator.geolocation.getCurrentPosition(
    (position) => lookupWeather({ latitude: position.coords.latitude, longitude: position.coords.longitude }),
    () => {
      weatherLoading.hidden = true;
      setBanner(weatherError, "Location permission was denied.");
    },
    { enableHighAccuracy: true, timeout: 10000 },
  );
});

recordForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setBanner(recordError, "");
  const payload = {
    location: recordLocation.value.trim(),
    start_date: startDate.value,
    end_date: endDate.value,
    notes: recordNotes.value.trim(),
  };
  const editing = Boolean(recordId.value);
  saveRecordButton.disabled = true;
  try {
    try {
      await api(editing ? `/api/records/${recordId.value}` : "/api/records", {
        method: editing ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      if (editing) {
        await updateLocalRecord(recordId.value, payload);
      } else {
        await createLocalRecord(payload);
      }
    }
    resetRecordForm();
    await loadRecords();
  } catch (error) {
    setBanner(recordError, error.message);
  } finally {
    saveRecordButton.disabled = false;
    saveRecordButton.textContent = editing ? "Update" : "Keep";
  }
});

resetRecordButton.addEventListener("click", resetRecordForm);
refreshRecordsButton.addEventListener("click", loadRecords);
exportButton.addEventListener("click", async () => {
  if (API_IS_LOCAL) {
    try {
      await api("/api/health");
      window.location.href = `/api/export?format=${encodeURIComponent(exportFormat.value)}`;
      return;
    } catch {
      downloadLocalRecords(exportFormat.value);
      return;
    }
  }
  downloadLocalRecords(exportFormat.value);
});

function downloadLocalRecords(format) {
  const records = readLocalRecords();
  const data = format === "csv"
    ? ["id,location,start_date,end_date,notes", ...records.map((record) => `${record.id},"${record.resolved_name}",${record.start_date},${record.end_date},"${record.notes || ""}"`)].join("\n")
    : format === "md"
      ? records.map((record) => `## ${record.resolved_name}\n- ${record.start_date} to ${record.end_date}\n- ${record.notes || "No notes"}`).join("\n\n")
      : format === "xml"
        ? `<records>${records.map((record) => `<record id="${record.id}"><location>${record.resolved_name}</location></record>`).join("")}</records>`
        : JSON.stringify(records, null, 2);
  const type = format === "csv" ? "text/csv" : format === "md" ? "text/markdown" : format === "xml" ? "application/xml" : "application/json";
  const blob = new Blob([data], { type });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `weather-records.${format}`;
  link.click();
  URL.revokeObjectURL(link.href);
}

let atmosphere;

function initAtmosphere() {
  const canvas = document.querySelector("#weather-canvas");
  if (!canvas || !window.THREE) return;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
  camera.position.z = 8;

  const particles = [];
  const material = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.34 });
  const geometry = new THREE.SphereGeometry(0.018, 8, 8);
  for (let i = 0; i < 150; i += 1) {
    const particle = new THREE.Mesh(geometry, material);
    particle.position.set(-5 + Math.random() * 10, -3 + Math.random() * 6, -1 + Math.random() * 2);
    particle.userData.speed = 0.003 + Math.random() * 0.012;
    scene.add(particle);
    particles.push(particle);
  }

  const glow = new THREE.Mesh(
    new THREE.SphereGeometry(1.2, 40, 40),
    new THREE.MeshBasicMaterial({ color: 0xf4ad67, transparent: true, opacity: 0.3 }),
  );
  glow.position.set(3.2, -1.8, -1.2);
  scene.add(glow);

  function resize() {
    const rect = canvas.getBoundingClientRect();
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(rect.width, rect.height, false);
    camera.aspect = rect.width / Math.max(1, rect.height);
    camera.updateProjectionMatrix();
  }

  function tick() {
    const t = performance.now() * 0.001;
    particles.forEach((particle) => {
      particle.position.y -= particle.userData.speed;
      particle.position.x += atmosphere?.wind || 0.002;
      if (particle.position.y < -3.2) particle.position.y = 3.1;
      if (particle.position.x > 5.2) particle.position.x = -5.2;
    });
    glow.scale.setScalar(1 + Math.sin(t) * 0.04);
    renderer.render(scene, camera);
    requestAnimationFrame(tick);
  }

  window.addEventListener("resize", resize);
  atmosphere = { material, particles, glow, wind: 0.002 };
  resize();
  tick();
}

function updateAtmosphere(scene) {
  if (!atmosphere || !window.THREE) return;
  const config = {
    calm: { color: 0xffffff, opacity: 0.12, wind: 0.001 },
    rain: { color: 0x7fe4ff, opacity: 0.42, wind: 0.004 },
    snow: { color: 0xffffff, opacity: 0.46, wind: 0.001 },
    wind: { color: 0xc4fff1, opacity: 0.28, wind: 0.018 },
    storm: { color: 0xffd39a, opacity: 0.5, wind: 0.012 },
  }[scene] || { color: 0xffffff, opacity: 0.2, wind: 0.002 };
  atmosphere.material.color = new THREE.Color(config.color);
  atmosphere.material.opacity = config.opacity;
  atmosphere.wind = config.wind;
}

setDefaultDates();
initAtmosphere();
updateAtmosphere("calm");
loadRecords();
