
import csv
from pathlib import Path

from app.database.connection import connection, close_pool

OUTPUT_FILE = Path("data/exports/road_id_mapping.csv")


def export_mapping():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    sql = """
        SELECT
            id AS road_id,
            segment_key AS segment_id,
            osm_way_id,
            name
        FROM road_segments
        ORDER BY id
    """

    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                rows = cur.fetchall()

        if not rows:
            raise RuntimeError("No road segments found in Supabase.")

        with open(
            OUTPUT_FILE, "w", newline="", encoding="utf-8-sig"
        ) as file:
            writer = csv.writer(file)

            writer.writerow([
                "road_id",
                "segment_id",
                "osm_way_id",
                "name"
            ])

            for row in rows:
                writer.writerow([
                    row["road_id"],
                    row["segment_id"],
                    row["osm_way_id"],
                    row["name"] or ""
                ])

        print("ROAD ID MAPPING EXPORT COMPLETED")
        print("--------------------------------")
        print("Records exported:", len(rows))
        print("Unique road IDs:", len({
            row["road_id"] for row in rows
        }))
        print("Output:", OUTPUT_FILE.resolve())
        print("--------------------------------")

    finally:
        close_pool()


if __name__ == "__main__":
    export_mapping()
