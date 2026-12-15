import os
import xml.etree.ElementTree as ET

FOLDER = "ml/data/raw/flood_locations"

FILES = [
    "flood_prone_locations.kml.kml",
    "low_lying_areas.kml.kml",
    "vulnerable_locations.kml.kml"
]

NS = {"kml": "http://www.opengis.net/kml/2.2"}


def inspect_kml(filename):

    path = os.path.join(FOLDER, filename)

    print("\n" + "=" * 60)
    print("FILE:", filename)
    print("=" * 60)

    tree = ET.parse(path)
    root = tree.getroot()

    placemarks = root.findall(".//kml:Placemark", NS)

    print("Total placemarks:", len(placemarks))

    geometry_counts = {
        "Point": 0,
        "LineString": 0,
        "Polygon": 0
    }

    all_coordinates = []

    for placemark in placemarks:

        name = placemark.find("kml:name", NS)

        if name is not None and name.text:
            location_name = name.text.strip()
        else:
            location_name = "Unnamed"

        for geometry in geometry_counts:

            elements = placemark.findall(
                f".//kml:{geometry}", NS
            )

            geometry_counts[geometry] += len(elements)

        coordinate_elements = placemark.findall(
            ".//kml:coordinates", NS
        )

        for element in coordinate_elements:

            if not element.text:
                continue

            for item in element.text.strip().split():

                values = item.split(",")

                if len(values) >= 2:

                    lon = float(values[0])
                    lat = float(values[1])

                    all_coordinates.append((lon, lat))

        if placemarks.index(placemark) < 5:
            print("Location:", location_name)

    print("\nGeometry types:", geometry_counts)
    print("Total coordinate points:", len(all_coordinates))

    if all_coordinates:

        longitudes = [point[0] for point in all_coordinates]
        latitudes = [point[1] for point in all_coordinates]

        print("\nGeographic coverage:")
        print("Minimum latitude:", min(latitudes))
        print("Maximum latitude:", max(latitudes))
        print("Minimum longitude:", min(longitudes))
        print("Maximum longitude:", max(longitudes))

        print("\nSample coordinates:")
        print(all_coordinates[:5])

    else:
        print("No coordinates found.")


if __name__ == "__main__":

    for filename in FILES:
        inspect_kml(filename)