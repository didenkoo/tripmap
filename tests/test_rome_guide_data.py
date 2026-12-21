import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "rome-guide"
VIDEO_IDS = {"v1": "YqxAx3g7dR0", "v2": "gb-1wHhh5Zs"}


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
        cls.routes = cls.routes_fc["features"]

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 81)
        self.assertEqual(len(self.routes), 7)
        ids = [feature["properties"]["id"] for feature in self.places]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(p["properties"].get("video") == "v1" for p in self.places), 42)
        self.assertEqual(sum(p["properties"].get("video") == "v2" for p in self.places), 39)
        self.assertEqual(sum(r["properties"].get("video") == "v1" for r in self.routes), 1)
        self.assertEqual(sum(r["properties"].get("video") == "v2" for r in self.routes), 6)

    def test_each_place_has_geo_video_and_description(self):
        for feature in self.places:
            props = feature["properties"]
            lon, lat = feature["geometry"]["coordinates"]
            video = props["video"]
            self.assertIn(video, VIDEO_IDS, props["id"])
            self.assertEqual(feature["geometry"]["type"], "Point")
            self.assertTrue(12 < lon < 13 and 41 < lat < 42, props["id"])
            self.assertTrue(props["description"].strip(), props["id"])
            self.assertTrue(props["quote"].strip(), props["id"])
            pattern = rf"^https://www\.youtube\.com/watch\?v={VIDEO_IDS[video]}&t=(\d+)s$"
            match = re.match(pattern, props["video_url"])
            self.assertIsNotNone(match, props["id"])
            self.assertEqual(int(match.group(1)), props["time"])
            self.assertEqual(props["timecode"], timecode(props["time"]))
            self.assertEqual(props["links"][0]["time"], props["time"])
            self.assertEqual(props["links"][0]["url"], props["video_url"])

    def test_route_order_is_contiguous_per_video(self):
        expected = {"v1": list(range(1, 34)), "v2": list(range(1, 37))}
        for video, values in expected.items():
            route_features = sorted(
                (p for p in self.places
                 if p["properties"].get("video") == video and p["properties"]["order"] is not None),
                key=lambda p: p["properties"]["order"],
            )
            self.assertEqual([p["properties"]["order"] for p in route_features], values)
        main_walk = next(r for r in self.routes if r["properties"]["id"] == "main-walk")
        expected_stops = [
            p["properties"]["id"] for p in sorted(
                (p for p in self.places
                 if p["properties"].get("video") == "v1" and p["properties"]["order"] is not None),
                key=lambda p: p["properties"]["order"],
            )
        ]
        self.assertEqual(main_walk["properties"]["stops"], expected_stops)

    def test_route_geometry_and_metadata(self):
        self.assertEqual(len(self.routes), 7)
        total_points = 0
        totals = {"v1": 0.0, "v2": 0.0}
        for feature in self.routes:
            props = feature["properties"]
            geometry = feature["geometry"]
            self.assertEqual(geometry["type"], "LineString")
            self.assertIn(props["video"], VIDEO_IDS)
            self.assertTrue(props["quotes"])
            self.assertTrue(props["waypoints"])
            total_points += len(geometry["coordinates"])
            totals[props["video"]] += props["length_m"]
            for lon, lat in geometry["coordinates"]:
                self.assertTrue(12 < lon < 13 and 41 < lat < 42)
        self.assertEqual(total_points, 808)
        self.assertAlmostEqual(totals["v1"], 5431.2, places=0)
        self.assertAlmostEqual(totals["v2"], 4410.1, places=0)

        main_walk = next(r for r in self.routes if r["properties"]["id"] == "main-walk")
        self.assertEqual(len(main_walk["geometry"]["coordinates"]), 390)
        self.assertEqual(main_walk["properties"]["video"], "v1")
        self.assertEqual(main_walk["properties"]["video_start"], 76)
        self.assertEqual(main_walk["properties"]["video_end"], 4230)

        v2_ids = {r["properties"]["id"] for r in self.routes if r["properties"]["video"] == "v2"}
        self.assertEqual(
            v2_ids,
            {"v2-venezia-insula", "v2-coppede-loop", "v2-trastevere-walk",
             "v2-conciliazione", "v2-trevi-spagna", "v2-gianicolo"},
        )

    def test_data_js_matches_geojson(self):
        raw = (ROOT / "data.js").read_text(encoding="utf-8")
        start = raw.index("{")
        end = raw.rindex(";")
        payload = json.loads(raw[start:end])
        self.assertEqual(len(payload["places"]), len(self.places))
        self.assertEqual(len(payload["routes"]), len(self.routes))
        self.assertEqual(len(payload["meta"]["videos"]), 2)
        self.assertEqual({v["id"] for v in payload["meta"]["videos"]}, {"v1", "v2"})
        self.assertEqual(payload["places"][0]["video"], "v1")

    def test_docs_cover_new_video(self):
        places_v2 = (ROOT / "places-v2.md").read_text(encoding="utf-8")
        routes_v2 = (ROOT / "routes-v2.md").read_text(encoding="utf-8")
        v2 = [p["properties"] for p in self.places if p["properties"]["video"] == "v2"]
        self.assertEqual(places_v2.count("### "), len(v2))
        for props in v2:
            prefix = f"{props['order']:02d}" if props["order"] is not None else "—"
            self.assertIn(f"### {prefix}. {props['name']}", places_v2)
        for route in self.routes:
            if route["properties"]["video"] == "v2":
                self.assertIn(route["properties"]["id"], routes_v2)


if __name__ == "__main__":
    unittest.main()
