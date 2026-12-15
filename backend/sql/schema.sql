CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions;

CREATE TABLE IF NOT EXISTS flood_reports (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    location extensions.geography(Point, 4326) NOT NULL,
    description TEXT CHECK (char_length(description) <= 500),
    confirmations INTEGER NOT NULL DEFAULT 1 CHECK (confirmations >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS flood_reports_location_gix ON flood_reports USING GIST (location);
CREATE INDEX IF NOT EXISTS flood_reports_expiry_idx ON flood_reports (expires_at);

CREATE TABLE IF NOT EXISTS road_segments (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    osm_way_id BIGINT NOT NULL,
    name TEXT,
    geometry extensions.geometry(LineString, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (osm_way_id, id)
);
CREATE INDEX IF NOT EXISTS road_segments_geometry_gix ON road_segments USING GIST (geometry);

CREATE TABLE IF NOT EXISTS road_risk_observations (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    road_segment_id BIGINT REFERENCES road_segments(id) ON DELETE CASCADE,
    risk_score REAL NOT NULL CHECK (risk_score BETWEEN 0 AND 1),
    forecast_at TIMESTAMPTZ NOT NULL,
    source TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS road_risk_segment_time_idx
    ON road_risk_observations (road_segment_id, forecast_at DESC);
