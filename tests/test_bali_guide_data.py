import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "bali-guide"
VIDEO_ID = "rYwbqscWr_I"


def timecode(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


class BaliGuideDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.places_fc = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
        cls.routes_fc = json.loads((ROOT / "routes.geojson").read_text(encoding="utf-8"))
        cls.places = cls.places_fc["features"]
        cls.route = cls.routes_fc["features"][0]

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 26)
        self.assertEqual(len(self.routes_fc["features"]), 1)
        ids = [feature["properties"]["id"] for feature in self.places]
        self.assertEqual(len(ids), len(set(ids)))
        route_ids = [p["properties"]["id"] for p in self.places if p["properties"]["scope"] == "route"]
        context_ids = [p["properties"]["id"] for p in self.places if p["properties"]["scope"] == "context"]
        self.assertEqual(len(route_ids), 14)
        self.assertEqual(len(context_ids), 12)

    def test_each_place_has_geo_video_and_description(self):
        url_re = re.compile(rf"^https://www\.youtube\.com/watch\?v={VIDEO_ID}&t=(\d+)s$")
        for feature in self.places:
            props = feature["properties"]
            lon, lat = feature["geometry"]["coordinates"]
            self.assertEqual(feature["geometry"]["type"], "Point")
            self.assertTrue(114.4 < lon < 115.8 and -8.95 < lat < -8.0, props["id"])
            self.assertTrue(props["description"].strip(), props["id"])
            self.assertTrue(props["quote"].strip(), props["id"])
            self.assertTrue(props["name_local"].strip(), props["id"])
            self.assertIn(props["theme"], {"nature", "culture", "coast", "stay", "experience", "context"})
            match = url_re.match(props["video_url"])
            self.assertIsNotNone(match, props["id"])
            self.assertEqual(int(match.group(1)), props["time"])
            self.assertEqual(props["timecode"], timecode(props["time"]))
            self.assertLessEqual(props["time"], 3465)
            self.assertEqual(props["links"][0]["time"], props["time"])
            self.assertEqual(props["links"][0]["url"], props["video_url"])
            for link in props["links"]:
                link_match = url_re.match(link["url"])
                self.assertIsNotNone(link_match, props["id"])
                self.assertEqual(int(link_match.group(1)), link["time"])
                self.assertEqual(link["timecode"], timecode(link["time"]))

    def test_route_order_is_contiguous(self):
        route_features = sorted(
            (p for p in self.places if p["properties"]["order"] is not None),
            key=lambda p: p["properties"]["order"],
        )
        self.assertEqual([p["properties"]["order"] for p in route_features], list(range(1, 15)))
        self.assertEqual(self.route["properties"]["stops"], [p["properties"]["id"] for p in route_features])

    def test_route_geometry_and_metadata(self):
        props = self.route["properties"]
        geometry = self.route["geometry"]
        self.assertEqual(geometry["type"], "LineString")
        self.assertEqual(len(geometry["coordinates"]), 8111)
        self.assertEqual(props["id"], "ubud-lovina-roadtrip")
        self.assertEqual(props["kind"], "driving")
        self.assertGreater(props["length_m"], 165000)
        self.assertLess(props["length_m"], 175000)
        self.assertGreater(props["driving_min"], 250)
        self.assertLess(props["driving_min"], 275)
        self.assertEqual(len(props["stages"]), 5)
        self.assertEqual(len(props["waypoints"]), 12)
        self.assertEqual(len(props["stops"]), 14)
        self.assertTrue(props["quotes"])
        self.assertEqual(props["video_start"], 1231)
        self.assertEqual(props["video_end"], 3372)
        self.assertAlmostEqual(sum(stage["distance_m"] for stage in props["stages"]), props["length_m"], delta=0.2)
        for lon, lat in geometry["coordinates"]:
            self.assertTrue(114.4 < lon < 115.8 and -8.95 < lat < -8.0)

    def test_data_js_matches_geojson(self):
        raw = (ROOT / "data.js").read_text(encoding="utf-8")
        start = raw.index("{")
        end = raw.rindex(";")
        payload = json.loads(raw[start:end])
        # data.js merges the five additional Part 2 places, while places.geojson
        # is the 26-place Part 1 source collection.
        self.assertEqual(len(payload["places"]), len(self.places) + 5)
        self.assertTrue({p["properties"]["id"] for p in self.places} <= {p["id"] for p in payload["places"]})
        self.assertEqual(len(payload["routes"]), 1)
        self.assertEqual(payload["places"][0]["id"], self.places[0]["properties"]["id"])
        self.assertEqual(payload["places"][0]["nameLocal"], self.places[0]["properties"]["name_local"])
        self.assertEqual(len(payload["routes"][0]["coordinates"]), 8111)

    def test_markdown_docs_cover_all_places_and_stops(self):
        places_md = (ROOT / "places.md").read_text(encoding="utf-8")
        routes_md = (ROOT / "routes.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^### ", places_md, flags=re.M)), 26)
        for feature in self.places:
            self.assertIn(feature["properties"]["name"], places_md)
        for feature in self.places:
            if feature["properties"]["scope"] == "route":
                self.assertIn(feature["properties"]["name"], routes_md)
        self.assertEqual(len(re.findall(r"^\| \d+ \|", routes_md, flags=re.M)), 14)


if __name__ == "__main__":
    unittest.main()
