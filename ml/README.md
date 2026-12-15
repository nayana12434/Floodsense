# ML (Person 2)
1. Collect past waterlogging locations and times; join with rainfall and elevation.
2. Train LightGBM and keep the signature `point_risk(lat, lon, rain_mm) -> 0..1`.
3. Replace the rule in `backend/app/risk.py`.

`backend/data/hotspots.json` is made-up sample data. Replace it before any real use.
