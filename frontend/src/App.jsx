// Person 3 owns the frontend.
import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { api } from "./api.js";

export default function App() {
  const el = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);
  const [mode, setMode] = useState("route");
  const [points, setPoints] = useState([]);
  const [rain, setRain] = useState(20);
  const [result, setResult] = useState(null);
  const [reports, setReports] = useState([]);
  const [message, setMessage] = useState("Tap the map to set a start point.");
  const modeRef = useRef(mode);
  modeRef.current = mode;

  const fail = (e) => setMessage(e.message);
  const loadReports = () => api("/reports").then(setReports).catch(fail);

  useEffect(() => {
    let alive = true;
    api("/config").then(({ center, hotspots }) => {
      if (!alive) return;
      map.current = L.map(el.current).setView(center, 15);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "© OpenStreetMap contributors",
      }).addTo(map.current);
      hotspots.forEach((h) =>
        L.circle([h.lat, h.lon], { radius: h.radius_m, color: "#1769aa" })
          .bindTooltip(h.name).addTo(map.current));
      layer.current = L.layerGroup().addTo(map.current);
      map.current.on("click", ({ latlng }) => {
        if (modeRef.current === "report") {
          api("/reports", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ lat: latlng.lat, lon: latlng.lng }),
          }).then(() => { setMessage("Flood reported."); loadReports(); }).catch(fail);
        } else {
          setPoints((p) => (p.length === 1 ? [p[0], latlng] : [latlng]));
          setResult(null);
        }
      });
      loadReports();
    }).catch(fail);
    return () => { alive = false; map.current?.remove(); };
  }, []);

  useEffect(() => {
    if (points.length === 1) setMessage("Now tap your destination.");
    if (points.length !== 2) return;
    let stale = false;
    const [a, b] = points;
    setMessage("Finding routes. The first run downloads roads and can take a minute.");
    api(`/route?start_lat=${a.lat}&start_lon=${a.lng}&end_lat=${b.lat}&end_lon=${b.lng}&rain_mm=${rain}`)
      .then((r) => {
        if (stale) return;
        setResult(r);
        setMessage(r.safer
          ? `Shortest: ${r.normal.length_m} m. Lower risk: ${r.safer.length_m} m.`
          : "No open route avoids the confirmed floods.");
      })
      .catch((e) => { if (!stale) { setResult(null); fail(e); } });
    return () => { stale = true; };
  }, [points, rain, reports]);

  useEffect(() => {
    const g = layer.current;
    if (!g) return;
    g.clearLayers();
    points.forEach((p) => L.circleMarker(p, { radius: 7, color: "#111" }).addTo(g));
    if (result) {
      L.polyline(result.normal.coords, { color: "#d9480f", weight: 8, opacity: 0.6 }).addTo(g);
      if (result.safer) L.polyline(result.safer.coords, { color: "#087f5b", weight: 4 }).addTo(g);
    }
    reports.forEach((r) => {
      const button = L.DomUtil.create("button");
      button.textContent = `Confirm flood (${r.confirmations})`;
      button.onclick = () =>
        api(`/reports/${r.id}/confirm`, { method: "POST" }).then(loadReports).catch(fail);
      L.circleMarker([r.lat, r.lon], { radius: 9, color: "#c92a2a", bubblingMouseEvents: false })
        .bindPopup(button).addTo(g);
    });
  }, [points, result, reports]);

  return (
    <main>
      <header>
        <h1>FloodSense</h1>
        <label>Rain {Math.round(rain)} mm/h
          <input type="range" min="0" max="60" value={rain} onChange={(e) => setRain(+e.target.value)} />
        </label>
        <button onClick={() => api("/rain").then((d) => setRain(d.rain_mm)).catch(fail)}>Use live rain</button>
        <button onClick={() => setMode(mode === "route" ? "report" : "route")}>
          {mode === "route" ? "Report a flood" : "Back to routing"}
        </button>
        <p role="status">{mode === "report" ? "Tap the flooded spot." : message}</p>
      </header>
      <div id="map" ref={el} />
    </main>
  );
}
