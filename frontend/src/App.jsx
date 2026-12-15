
import { useState } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polyline,
  Popup,
} from "react-leaflet";

import "leaflet/dist/leaflet.css";
import "./App.css";

const initialReports = [
  {
    id: 1,
    location: "Koramangala",
    description: "Waterlogging reported",
    lat: 12.9352,
    lng: 77.6245,
    status: "Reported",
  },
  {
    id: 2,
    location: "BTM Layout",
    description: "Heavy water accumulation",
    lat: 12.9166,
    lng: 77.6101,
    status: "Reported",
  },
];

const demoRoute = [
  [12.927, 77.62],
  [12.923, 77.615],
  [12.918, 77.612],
  [12.912, 77.606],
];

function App() {
  const [reports, setReports] = useState(initialReports);
  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");
  const [start, setStart] = useState("Koramangala");
  const [destination, setDestination] = useState("Indiranagar");
  const [showRoute, setShowRoute] = useState(false);
  const [activeSection, setActiveSection] = useState("Overview");

  function submitReport(e) {
    e.preventDefault();

    if (!location.trim() || !description.trim()) {
      alert("Please enter both location and description.");
      return;
    }

    const newReport = {
      id: Date.now(),
      location: location.trim(),
      description: description.trim(),
      lat: 12.927 + (Math.random() - 0.5) * 0.025,
      lng: 77.62 + (Math.random() - 0.5) * 0.025,
      status: "Reported",
    };

    setReports((previous) => [newReport, ...previous]);
    setLocation("");
    setDescription("");
    alert("Your waterlogging report has been added!");
  }

  function findRoute(e) {
    e.preventDefault();

    if (!start.trim() || !destination.trim()) {
      alert("Please enter both starting point and destination.");
      return;
    }

    setShowRoute(true);
  }

  function goToSection(section) {
    setActiveSection(section);
    document.getElementById(section)?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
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

        {["Overview", "Waterlogging Map", "Safe Routes", "Citizen Reports"].map(
          (section) => (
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
          )
        )}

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
          <div className="location-tag">
            📍 Bengaluru
          </div>
        </header>

        <section id="Overview" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Overview</h2>
              <p>Current monitoring summary</p>
            </div>
            <span className="demo-label">DEMO DATA</span>
          </div>

          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-icon blue">🌧️</div>
              <div>
                <p>Rainfall Status</p>
                <h3>Moderate</h3>
                <span>Sample status</span>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon orange">⚠️</div>
              <div>
                <p>Flood Alerts</p>
                <h3>3</h3>
                <span>Sample alerts</span>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon purple">📍</div>
              <div>
                <p>Citizen Reports</p>
                <h3>{reports.length}</h3>
                <span>Reports in this session</span>
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon green">🛣️</div>
              <div>
                <p>Route Options</p>
                <h3>2</h3>
                <span>Demo comparison</span>
              </div>
            </div>
          </div>
        </section>

        <section id="Waterlogging Map" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Bengaluru Waterlogging Map</h2>
              <p>Explore reported waterlogging locations.</p>
            </div>
          </div>

          <div className="map-card">
            <div className="map-legend">
              <span><i className="dot red-dot" /> Reported waterlogging</span>
              <span><i className="dot green-dot" /> Demo route</span>
            </div>

            <MapContainer
              center={[12.927, 77.62]}
              zoom={13}
              scrollWheelZoom={true}
              className="dashboard-map"
            >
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
                  </Popup>
                </CircleMarker>
              ))}

              {showRoute && (
                <Polyline
                  positions={demoRoute}
                  pathOptions={{
                    color: "#16a34a",
                    weight: 5,
                    opacity: 0.85,
                  }}
                />
              )}
            </MapContainer>
          </div>
        </section>

        <section id="Safe Routes" className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Safe Route Finder</h2>
              <p>Enter your journey details to view a demo comparison.</p>
            </div>
          </div>

          <div className="content-card">
            <form onSubmit={findRoute} className="route-form">
              <label>
                Starting point
                <input
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                  placeholder="Enter starting location"
                />
              </label>

              <label>
                Destination
                <input
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                  placeholder="Enter destination"
                />
              </label>

              <button className="primary-button" type="submit">
                🧭 Compare Routes
              </button>
            </form>

            {showRoute && (
              <div className="route-results">
                <h3>Demo route comparison</h3>
                <div className="route-option">
                  <div>
                    <strong>Suggested route</strong>
                    <p>{start} to {destination}</p>
                  </div>
                  <span className="safe-tag">Demo safer option</span>
                </div>
                <div className="route-option">
                  <div>
                    <strong>Alternative route</strong>
                    <p>Another possible road connection</p>
                  </div>
                  <span className="risk-tag">Risk needs checking</span>
                </div>
                <p className="demo-disclaimer">
                  These are demonstration options, not live navigation or
                  verified flood-safe routes. The map line is illustrative.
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
                  Location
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
                    required
                  />
                </label>

                <button className="primary-button" type="submit">
                  📨 Submit Report
                </button>
              </form>
            </div>

            <div className="content-card recent-card">
              <h3>Recent Citizen Reports ({reports.length})</h3>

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