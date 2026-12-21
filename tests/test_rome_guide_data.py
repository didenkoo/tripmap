import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "rome-guide"
VIDEO_ID = "YqxAx3g7dR0"


def timecode(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


class RomeGuideDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.places_fc = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
        cls.routes_fc = json.loads((ROOT / "routes.geojson").read_text(encoding="utf-8"))
        cls.places = cls.places_fc["features"]
        cls.route = cls.routes_fc["features"][0]

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 42)
        self.assertEqual(len(self.routes_fc["features"]), 1)
        ids = [feature["properties"]["id"] for feature in self.places]
        self.assertEqual(len(ids), len(set(ids)))
        route_ids = [p["properties"]["id"] for p in self.places if p["properties"]["scope"] == "route"]
        context_ids = [p["properties"]["id"] for p in self.places if p["properties"]["scope"] == "context"]
        self.assertEqual(len(route_ids), 33)
        self.assertEqual(len(context_ids), 9)

    def test_each_place_has_geo_video_and_description(self):
        url_re = re.compile(rf"^https://www\.youtube\.com/watch\?v={VIDEO_ID}&t=(\d+)s$")
        for feature in self.places:
            props = feature["properties"]
            lon, lat = feature["geometry"]["coordinates"]
            self.assertEqual(feature["geometry"]["type"], "Point")
            self.assertTrue(12 < lon < 13 and 41 < lat < 42, props["id"])
            self.assertTrue(props["description"].strip(), props["id"])
            self.assertTrue(props["quote"].strip(), props["id"])
            match = url_re.match(props["video_url"])
            self.assertIsNotNone(match, props["id"])
            self.assertEqual(int(match.group(1)), props["time"])
            self.assertEqual(props["timecode"], timecode(props["time"]))
            self.assertGreaterEqual(props["links"][0]["time"], 0)
            self.assertEqual(props["links"][0]["time"], props["time"])

    def test_route_order_is_contiguous(self):
        route_features = sorted(
            (p for p in self.places if p["properties"]["order"] is not None),
            key=lambda p: p["properties"]["order"],
        )
        self.assertEqual([p["properties"]["order"] for p in route_features], list(range(1, 34)))
        self.assertEqual(self.route["properties"]["stops"], [p["properties"]["id"] for p in route_features])

    def test_route_geometry_and_metadata(self):
        props = self.route["properties"]
        geometry = self.route["geometry"]
        self.assertEqual(geometry["type"], "LineString")
        self.assertEqual(len(geometry["coordinates"]), 390)
        self.assertEqual(props["id"], "main-walk")
        self.assertGreater(props["length_m"], 5000)
        self.assertLess(props["length_m"], 6000)
        self.assertEqual(len(props["stages"]), 3)
        self.assertTrue(props["quotes"])
        self.assertEqual(props["video_start"], 76)
        self.assertEqual(props["video_end"], 4230)
        self.assertEqual(len(props["stages"]), 3)
        for lon, lat in geometry["coordinates"]:
            self.assertTrue(12 < lon < 13 and 41 < lat < 42)

    def test_data_js_matches_geojson(self):
        raw = (ROOT / "data.js").read_text(encoding="utf-8")
        start = raw.index("{")
        end = raw.rindex(";")
        payload = json.loads(raw[start:end])
        self.assertEqual(len(payload["places"]), len(self.places))
        self.assertEqual(len(payload["routes"]), 1)
        self.assertEqual(payload["places"][0]["id"], self.places[0]["properties"]["id"])
        self.assertEqual(len(payload["routes"][0]["coordinates"]), 390)


if __name__ == "__main__":
    unittest.main()
