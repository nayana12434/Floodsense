
import csv
import json
from pathlib import Path

from app.database.connection import connection, close_pool


# Export files
EXPORT_DIR = Path("data/exports")
GEOJSON_FILE = EXPORT_DIR / "roads.geojson"
CSV_FILE = EXPORT_DIR / "road_segments.csv"


def import_segments():
    # Check that both files exist
    if not GEOJSON_FILE.is_file():
        raise FileNotFoundError(f"GeoJSON file not found: {GEOJSON_FILE}")

    if not CSV_FILE.is_file():
        raise FileNotFoundError(f"CSV file not found: {CSV_FILE}")

    # Load GeoJSON
    with open(GEOJSON_FILE, "r", encoding="utf-8") as file:
        geojson = json.load(file)

    # Load CSV and index records by segment ID
    with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:
        csv_rows = {
            row["segment_id"]: row
            for row in csv.DictReader(file)
        }

    features = geojson.get("features", [])

    if not features:
        raise ValueError("GeoJSON contains no road features.")

    if len(features) != len(csv_rows):
        raise ValueError(
            f"Record count mismatch: "
            f"{len(features)} GeoJSON features and "
            f"{len(csv_rows)} CSV records."
        )

    records = []
    seen_ids = set()

    # Validate and prepare records
    for feature in features:
        properties = feature.get("properties", {})
        segment_id = properties.get("segment_id")

        if not segment_id:
            raise ValueError("A GeoJSON feature has no segment_id.")

        if segment_id in seen_ids:
            raise ValueError(f"Duplicate segment ID: {segment_id}")

        seen_ids.add(segment_id)

        row = csv_rows.get(segment_id)

        if row is None:
            raise ValueError(f"Missing CSV record: {segment_id}")

        geometry = feature.get("geometry")

        if (
            not geometry
            or geometry.get("type") != "LineString"
            or len(geometry.get("coordinates", [])) < 2
        ):
            raise ValueError(f"Invalid road geometry: {segment_id}")

        records.append((
            segment_id,
            int(row["osm_way_id"]),
            row["name"] or None,
            json.dumps(geometry)
        ))

    # Insert or update road segments
    sql = """
        INSERT INTO road_segments
            (segment_key, osm_way_id, name, geometry)
        VALUES (
            %s, %s, %s,
            ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)
        )
        ON CONFLICT (segment_key)
        DO UPDATE SET
            osm_way_id = EXCLUDED.osm_way_id,
            name = EXCLUDED.name,
            geometry = EXCLUDED.geometry
    """

    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(sql, records)

    finally:
        close_pool()

    print("\nROAD SEGMENT IMPORT COMPLETED")
    print("--------------------------------")
    print("GeoJSON features:", len(features))
    print("CSV records:", len(csv_rows))
    print("Records imported/updated:", len(records))
    print("Unique segment IDs:", len(seen_ids))
    print("--------------------------------")


if __name__ == "__main__":
    import_segments()
