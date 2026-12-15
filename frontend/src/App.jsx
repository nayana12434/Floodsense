
import { useState, useEffect } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polyline,
  Popup,
  useMapEvents,
} from "react-leaflet";

import "leaflet/dist/leaflet.css";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

function MapClickHandler({ selectionMode, onMapClick }) {
  useMapEvents({
    click(e) {
      if (selectionMode) {
        onMapClick(e.latlng.lat, e.latlng.lng);
      }
    },
  });

  return null;
}

function App() {
  const [reports, setReports] = useState([]);
  const [rainfall, setRainfall] = useState(null);
  const [weatherLoading, setWeatherLoading] = useState(true);
  const [reportLoading, setReportLoading] = useState(true);

  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");
  const [reportLat, setReportLat] = useState("12.9352");
  const [reportLon, setReportLon] = useState("77.6245");

  const [start, setStart] = useState("Starting point");
  const [destination, setDestination] = useState("Destination");
  const [startLat, setStartLat] = useState("12.9352");
  const [startLon, setStartLon] = useState("77.6245");
  const [endLat, setEndLat] = useState("12.9270");
  const [endLon, setEndLon] = useState("77.6200");

  const [selectionMode, setSelectionMode] = useState(null);
  const [routeData, setRouteData] = useState(null);
  const [routeLoading, setRouteLoading] = useState(false);

  const [reportMessage, setReportMessage] = useState("");
  const [routeMessage, setRouteMessage] = useState("");
  const [apiError, setApiError] = useState("");
  const [activeSection, setActiveSection] = useState("Overview");

  useEffect(() => {
    async function loadDashboard() {
      try {
        const response = await fetch(`${API_BASE}/api/rain`);

        if (!response.ok) {
          throw new Error("Weather service unavailable");
        }

        setRainfall(await response.json());
      } catch {
        setApiError("Weather service unavailable. Check the backend.");
      } finally {
        setWeatherLoading(false);
      }

      await loadReports();
    }

    loadDashboard();
  }, []);

  async function loadReports() {
    setReportLoading(true);

    try {
      const response = await fetch(`${API_BASE}/api/reports`);

      if (!response.ok) {
        throw new Error("Unable to load reports");
      }

      const data = await response.json();

      setReports(
        data.map((report) => ({
          id: report.id,
          location: "Reported location",
          description: report.description || "Waterlogging reported",
          lat: Number(report.lat),
          lng: Number(report.lon),
          status: `${report.confirmations} confirmation(s)`,
        }))
      );
    } catch {
      setReportMessage(
        "Could not load saved reports. Check your database connection."
      );
    } finally {
      setReportLoading(false);
    }
  }

  function getRainfallStatus() {
    if (!rainfall) return "Unavailable";

    const value = Number(rainfall.rain_mm);

    if (value === 0) return "No rainfall";
    if (value <= 2) return "Light";
    if (value <= 7) return "Moderate";

    return "Heavy";
  }

  function handleMapClick(lat, lon) {
    if (selectionMode === "route") {
      if (selectionStep.current === "start") {
        setStartLat(lat.toFixed(6));
        setStartLon(lon.toFixed(6));
        setStart("Selected map location");

        selectionStep.current = "destination";
        setRouteMessage("Starting point selected. Now click the destination.");
      } else {
        setEndLat(lat.toFixed(6));
        setEndLon(lon.toFixed(6));
        setDestination("Selected map location");

        selectionStep.current = "start";
        setSelectionMode(null);
        setRouteMessage("Both route locations selected. Click Compare Routes.");
      }
    }

    if (selectionMode === "report") {
      setReportLat(lat.toFixed(6));
      setReportLon(lon.toFixed(6));
      setSelectionMode(null);
      setReportMessage("Report location selected from the map.");
    }
  }

  const selectionStep = { current: "start" };

  async function submitReport(e) {
    e.preventDefault();
    setReportMessage("");

    const lat = Number(reportLat);
    const lon = Number(reportLon);

    if (!location.trim() || !description.trim()) {
      setReportMessage("Please enter a location and description.");
      return;
    }

    if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
      setReportMessage("Please select valid coordinates.");
      return;
    }

    try {
      const response = await fetch(`${API_BASE}/api/reports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lat,
          lon,
          description: `${location.trim()}: ${description.trim()}`,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Report submission failed");
      }

      setReportMessage("Your report was submitted successfully!");
      setLocation("");
      setDescription("");

      await loadReports();
    } catch (error) {
      setReportMessage(`Report could not be submitted: ${error.message}`);
    }
  }

  async function findRoute(e) {
    e.preventDefault();

    setRouteLoading(true);
    setRouteMessage("");
    setRouteData(null);

    try {
      const params = new URLSearchParams({
        start_lat: startLat,
        start_lon: startLon,
        end_lat: endLat,
        end_lon: endLon,
        rain_mm: String(rainfall?.rain_mm ?? 0),
      });

      const response = await fetch(
        `${API_BASE}/api/route?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Route calculation failed");
      }

      setRouteData(data);
      setRouteMessage("Route comparison completed successfully.");
    } catch (error) {
      setRouteMessage(`Unable to calculate route: ${error.message}`);
    } finally {
      setRouteLoading(false);
    }
  }

  function goToSection(section) {
    setActiveSection(section);

    document.getElementById(section)?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  }

  function beginRouteSelection() {
    selectionStep.current = "start";
    setSelectionMode("route");
    setRouteMessage("Click the map to select your starting point.");
    setRouteData(null);
  }

  function beginReportSelection() {
    setSelectionMode("report");
    setReportMessage("Click the map to choose the report location.");
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🌧️</div>
          <div>
            <h2>FloodSense</h2>
            <span>Smart Mobility</span>
          </div>
        </div>

        <p className="nav-heading">MENU</p>

        {[
          "Overview",
          "Waterlogging Map",
          "Safe Routes",
          "Citizen Reports",
        ].map((section) => (
          <button
            key={section}
            className={`nav-link ${
              activeSection === section ? "active" : ""
            }`}
            onClick={() => goToSection(section)}
          >
            <span>
              {{
                Overview: "☰",
                "Waterlogging Map": "📍",
                "Safe Routes": "🛣️",
                "Citizen Reports": "📨",
              }[section]}
            </span>
            {section}
          </button>
        ))}

        <div className="sidebar-note">
          <span>🌧️</span>
          <strong>Stay informed.</strong>
          <span>Travel safer during heavy rainfall.</span>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">SMART WATERLOGGING MONITORING</p>
            <h1>FloodSense Dashboard</h1>
            <p className="subtitle">
              Monitor waterlogging and explore safer mobility in Bengaluru.
            </p>
          </div>
          <div className="location-tag">📍 Bengaluru</div>
        </header>

        <section id="Overview" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Overview</h2>
              <p>Live monitoring summary</p>
            </div>
            <span className="demo-label">LIVE API DATA</span>
          </div>

          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-icon blue">🌧️</div>
              <div>
                <p>Rainfall Status</p>
                <h3>
                  {weatherLoading ? "Loading..." : getRainfallStatus()}
                </h3>
                <span>
                  {rainfall
                    ? `${rainfall.rain_mm} mm · ${rainfall.source}`
                    : "Weather data unavailable"}
                </span>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon orange">⚠️</div>
              <div>
                <p>Flood Reports</p>
                <h3>{reports.length}</h3>
                <span>Active reports</span>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon purple">📍</div>
              <div>
                <p>Citizen Reports</p>
                <h3>{reports.length}</h3>
                <span>Retrieved from backend</span>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon green">🛣️</div>
              <div>
                <p>Route Options</p>
                <h3>{routeData ? (routeData.safer ? 2 : 1) : 0}</h3>
                <span>Calculated routes</span>
              </div>
            </div>
          </div>

          {rainfall && (
            <p className="api-info">
              Forecast: {rainfall.forecast_time || "Latest available"} ·
              Source: {rainfall.source}
            </p>
          )}

          {apiError && <p className="error-message">{apiError}</p>}
        </section>

        <section id="Waterlogging Map" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Bengaluru Waterlogging Map</h2>
              <p>Click the map to select locations.</p>
            </div>
          </div>

          {selectionMode && (
            <p className="api-info">
              {selectionMode === "route"
                ? selectionStep.current === "start"
                  ? "📍 Click the map to select your starting point."
                  : "📍 Click the map to select your destination."
                : "💧 Click the map to select your report location."}
            </p>
          )}

          <div className="map-card">
            <div className="map-legend">
              <span><i className="dot red-dot" /> Waterlogging</span>
              <span><i className="dot green-dot" /> Risk-weighted route</span>
              <span><i className="dot blue-dot" /> Normal route</span>
            </div>

            <MapContainer
              center={[12.927, 77.62]}
              zoom={14}
              scrollWheelZoom={true}
              className="dashboard-map"
            >
              <MapClickHandler
                selectionMode={selectionMode}
                onMapClick={handleMapClick}
              />

              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              {reports.map((report) => (
                <CircleMarker
                  key={report.id}
                  center={[report.lat, report.lng]}
                  radius={9}
                  pathOptions={{
                    color: "#dc2626",
                    fillColor: "#ef4444",
                    fillOpacity: 0.85,
                  }}
                >
                  <Popup>
                    <strong>{report.location}</strong>
                    <br />
                    {report.description}
                    <br />
                    {report.status}
                  </Popup>
                </CircleMarker>
              ))}

              <CircleMarker
                center={[Number(startLat), Number(startLon)]}
                radius={7}
                pathOptions={{ color: "#2563eb", fillColor: "#3b82f6", fillOpacity: 1 }}
              >
                <Popup>Starting point</Popup>
              </CircleMarker>

              <CircleMarker
                center={[Number(endLat), Number(endLon)]}
                radius={7}
                pathOptions={{ color: "#16a34a", fillColor: "#22c55e", fillOpacity: 1 }}
              >
                <Popup>Destination</Popup>
              </CircleMarker>

              {routeData?.normal?.coords && (
                <Polyline
                  positions={routeData.normal.coords}
                  pathOptions={{ color: "#2563eb", weight: 5 }}
                >
                  <Popup>Normal route</Popup>
                </Polyline>
              )}

              {routeData?.safer?.coords && (
                <Polyline
                  positions={routeData.safer.coords}
                  pathOptions={{ color: "#16a34a", weight: 5 }}
                >
                  <Popup>Risk-weighted route</Popup>
                </Polyline>
              )}
            </MapContainer>
          </div>

          <button
            className="primary-button"
            type="button"
            onClick={loadReports}
          >
            🔄 Refresh Reports
          </button>

          {reportLoading && <p>Loading reports...</p>}
        </section>

        <section id="Safe Routes" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Safe Route Finder</h2>
              <p>Select your journey locations on the map.</p>
            </div>
          </div>

          <div className="content-card">
            <button
              className="primary-button"
              type="button"
              onClick={beginRouteSelection}
            >
              📍 Select Start and Destination on Map
            </button>

            <form onSubmit={findRoute} className="route-form">
              <label>
                Starting point
                <input value={start} onChange={(e) => setStart(e.target.value)} />
              </label>

              <label>
                Destination
                <input
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                />
              </label>

              <div className="route-coordinate-grid">
                <label>
                  Start latitude
                  <input value={startLat} onChange={(e) => setStartLat(e.target.value)} />
                </label>
                <label>
                  Start longitude
                  <input value={startLon} onChange={(e) => setStartLon(e.target.value)} />
                </label>
                <label>
                  Destination latitude
                  <input value={endLat} onChange={(e) => setEndLat(e.target.value)} />
                </label>
                <label>
                  Destination longitude
                  <input value={endLon} onChange={(e) => setEndLon(e.target.value)} />
                </label>
              </div>

              <button
                className="primary-button"
                type="submit"
                disabled={routeLoading}
              >
                {routeLoading ? "Calculating..." : "🧭 Compare Routes"}
              </button>
            </form>

            {routeMessage && <p className="api-info">{routeMessage}</p>}

            {routeData && (
              <div className="route-results">
                <h3>Route comparison</h3>

                <div className="route-option">
                  <div>
                    <strong>Normal route</strong>
                    <p>Distance: {(routeData.normal.length_m / 1000).toFixed(2)} km</p>
                    <p>Maximum risk: {routeData.normal.max_risk}</p>
                    <p>{routeData.normal.risk_label}</p>
                  </div>
                  <span className="risk-tag">Normal</span>
                </div>

                {routeData.safer && (
                  <div className="route-option">
                    <div>
                      <strong>Risk-weighted route</strong>
                      <p>Distance: {(routeData.safer.length_m / 1000).toFixed(2)} km</p>
                      <p>Maximum risk: {routeData.safer.max_risk}</p>
                      <p>{routeData.safer.risk_label}</p>
                    </div>
                    <span className="safe-tag">Alternative</span>
                  </div>
                )}

                <p className="demo-disclaimer">
                  These are backend-calculated route suggestions, not
                  guaranteed flood-safe navigation.
                </p>
              </div>
            )}
          </div>
        </section>

        <section id="Citizen Reports" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Report Waterlogging</h2>
              <p>Help others by sharing local waterlogging information.</p>
            </div>
          </div>

          <div className="reports-grid">
            <div className="content-card">
              <form onSubmit={submitReport} className="report-form">
                <label>
                  Location name
                  <input
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    placeholder="Example: Koramangala"
                    required
                  />
                </label>

                <label>
                  Description
                  <textarea
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Describe the waterlogging..."
                    rows={4}
                    maxLength={500}
                    required
                  />
                </label>

                <button
                  type="button"
                  className="primary-button"
                  onClick={beginReportSelection}
                >
                  📍 Choose Report Location on Map
                </button>

                <label>
                  Selected latitude
                  <input
                    value={reportLat}
                    onChange={(e) => setReportLat(e.target.value)}
                    required
                  />
                </label>

                <label>
                  Selected longitude
                  <input
                    value={reportLon}
                    onChange={(e) => setReportLon(e.target.value)}
                    required
                  />
                </label>

                <button className="primary-button" type="submit">
                  📨 Submit Report
                </button>

                {reportMessage && <p className="api-info">{reportMessage}</p>}
              </form>
            </div>

            <div className="content-card recent-card">
              <h3>Recent Citizen Reports ({reports.length})</h3>

              {reportLoading && <p>Loading reports...</p>}

              {!reportLoading && reports.length === 0 && (
                <p>No active reports available yet.</p>
              )}

              {reports.map((report) => (
                <div className="report-item" key={report.id}>
                  <div className="report-pin">💧</div>
                  <div className="report-details">
                    <strong>{report.location}</strong>
                    <p>{report.description}</p>
                    <span>{report.status}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <footer className="footer">
          FloodSense • Smart Waterlogging Monitoring and Safe Mobility
        </footer>
      </main>
    </div>
  );
}

export default App;
