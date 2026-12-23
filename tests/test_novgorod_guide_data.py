import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "novgorod-guide"
VIDEO_ID = "ThBx4319Ems"
DURATION = 2638


def timecode(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def parse_srt(text: str) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        match = re.match(
            r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)",
            lines[1],
        )
        assert match, lines[:2]
        h1, m1, s1, _ = map(int, match.groups()[:4])
        h2, m2, s2, _ = map(int, match.groups()[4:])
        cues.append({
            "start": h1 * 3600 + m1 * 60 + s1,
            "end": h2 * 3600 + m2 * 60 + s2,
            "text": " ".join(lines[2:]),
        })
    return cues


class NovgorodGuideDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.places_fc = json.loads((GUIDE / "places.geojson").read_text(encoding="utf-8"))
        cls.routes_fc = json.loads((GUIDE / "routes.geojson").read_text(encoding="utf-8"))
        cls.places = cls.places_fc["features"]
        cls.routes = cls.routes_fc["features"]
        cls.walk = next(f for f in cls.routes if f["properties"]["kind"] == "walking")
        cls.boat = next(f for f in cls.routes if f["properties"]["kind"] == "boat")
        raw = (GUIDE / "data.js").read_text(encoding="utf-8")
        cls.payload = json.loads(raw[raw.index("{"):raw.rindex(";")])
        source_srt = GUIDE / cls.payload["meta"]["videos"][0]["sourceSrt"]
        cls.cues = parse_srt(source_srt.read_text(encoding="utf-8"))

    def all_sources(self):
        for feature in self.places:
            yield feature, feature["properties"]["sources"][0]

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 27)
        self.assertEqual(len(self.routes), 2)
        ids = [feature["properties"]["id"] for feature in self.places]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            sum(f["properties"]["sources"][0]["scope"] == "route" for f in self.places), 23
        )
        self.assertEqual(
            sum(f["properties"]["sources"][0]["scope"] == "context" for f in self.places), 4
        )
        self.assertEqual(len(self.cues), 883)

    def test_places_have_geo_source_and_valid_video_fields(self):
        url_re = re.compile(rf"^https://www\.youtube\.com/watch\?v={VIDEO_ID}&t=(\d+)s$")
        for feature, source in self.all_sources():
            props = feature["properties"]
            lon, lat = feature["geometry"]["coordinates"]
            self.assertEqual(feature["geometry"]["type"], "Point")
            self.assertTrue(31.20 < lon < 31.35 and 58.28 < lat < 58.54, props["id"])
            self.assertTrue(props["name"].strip())
            self.assertTrue(props["name_local"].strip())
            self.assertTrue(source["description"].strip())
            self.assertTrue(source["quote"].strip())
            self.assertIn(props["theme"], {
                "history", "temple", "architecture", "urban", "nature",
                "food", "stay", "context",
            })
            self.assertTrue(props["geo_precision"].strip())
            self.assertTrue(props["geo_source"].strip())
            self.assertEqual(len(props["sources"]), 1)
            self.assertTrue(source["primary"])
            self.assertEqual(source["video"], "v1")
            self.assertEqual(source["links"][0]["time"], source["time"])
            self.assertEqual(source["links"][0]["url"], source["url"])
            self.assertEqual(source["timecode"], timecode(source["time"]))
            self.assertLessEqual(source["time"], DURATION)
            match = url_re.match(source["url"])
            self.assertIsNotNone(match, props["id"])
            self.assertEqual(int(match.group(1)), source["time"])
            for link in source["links"]:
                link_match = url_re.match(link["url"])
                self.assertIsNotNone(link_match, props["id"])
                self.assertEqual(int(link_match.group(1)), link["time"])
                self.assertEqual(link["timecode"], timecode(link["time"]))
                self.assertTrue(any(c["start"] == link["time"] for c in self.cues))

    def test_quotes_are_verbatim_and_cues_match(self):
        for feature, source in self.all_sources():
            cues = [self.cues[n - 1] for n in source["quote_cues"]]
            self.assertEqual(source["quote"], " ".join(cue["text"] for cue in cues))
            self.assertEqual(list(range(source["quote_cues"][0], source["quote_cues"][-1] + 1)),
                             source["quote_cues"])
            self.assertIn(source["primary_cue"], source["quote_cues"])
            self.assertEqual(self.cues[source["primary_cue"] - 1]["start"], source["time"])

    def test_route_order_is_contiguous(self):
        route_places = sorted(
            (f for f in self.places if f["properties"]["sources"][0]["order"] is not None),
            key=lambda f: f["properties"]["sources"][0]["order"],
        )
        self.assertEqual([f["properties"]["sources"][0]["order"] for f in route_places],
                         list(range(1, 24)))
        walk_ids = [f["properties"]["id"] for f in route_places
                    if f["properties"]["sources"][0]["order"] <= 20]
        boat_ids = [f["properties"]["id"] for f in route_places
                    if f["properties"]["sources"][0]["order"] > 20]
        self.assertEqual(self.walk["properties"]["stops"], walk_ids)
        self.assertEqual(self.boat["properties"]["stops"], boat_ids)
        self.assertEqual(self.walk["properties"]["waypoints"], walk_ids)
        self.assertEqual(self.boat["properties"]["waypoints"], boat_ids)

    def test_walking_geometry_and_metadata(self):
        props = self.walk["properties"]
        geometry = self.walk["geometry"]
        self.assertEqual(props["id"], "novgorod-weekend-walk")
        self.assertEqual(geometry["type"], "LineString")
        self.assertEqual(len(geometry["coordinates"]), 385)
        self.assertEqual(len(props["stops"]), 20)
        self.assertEqual(len(props["stages"]), 4)
        self.assertGreater(props["length_m"], 7900)
        self.assertLess(props["length_m"], 8100)
        self.assertGreater(props["walking_min"], 100)
        self.assertLess(props["walking_min"], 115)
        self.assertEqual(props["video_start"], 147)
        self.assertEqual(props["video_end"], 2313)
        self.assertTrue(props["quotes"])
        self.assertAlmostEqual(sum(s["distance_m"] for s in props["stages"]),
                               props["length_m"], delta=0.2)
        for lon, lat in geometry["coordinates"]:
            self.assertTrue(31.23 < lon < 31.31 and 58.50 < lat < 58.54)

    def test_boat_geometry_and_metadata(self):
        props = self.boat["properties"]
        geometry = self.boat["geometry"]
        self.assertEqual(props["id"], "volkhov-boat-ride")
        self.assertEqual(geometry["type"], "LineString")
        self.assertEqual(len(geometry["coordinates"]), 13)
        self.assertEqual(len(props["stops"]), 3)
        self.assertGreater(props["length_m"], 4000)
        self.assertLess(props["length_m"], 4150)
        self.assertEqual(props["video_start"], 2313)
        self.assertEqual(props["video_end"], 2562)
        for lon, lat in geometry["coordinates"]:
            self.assertTrue(31.27 < lon < 31.31 and 58.48 < lat < 58.53)

    def test_data_js_matches_geojson(self):
        payload = self.payload
        self.assertEqual(payload["meta"]["title"], "Великий Новгород по расшифровке")
        self.assertEqual(len(payload["meta"]["videos"]), 1)
        self.assertEqual(payload["meta"]["videos"][0]["videoId"], VIDEO_ID)
        source_srt = GUIDE / payload["meta"]["videos"][0]["sourceSrt"]
        self.assertTrue(source_srt.is_file())
        self.assertEqual(len(payload["places"]), len(self.places))
        self.assertEqual(len(payload["routes"]), len(self.routes))
        self.assertEqual(payload["places"][0]["id"], self.places[0]["properties"]["id"])
        self.assertEqual(payload["places"][0]["nameLocal"], self.places[0]["properties"]["name_local"])
        self.assertEqual(payload["routes"][0]["coordinates"],
                         [[lat, lon] for lon, lat in self.walk["geometry"]["coordinates"]])
        self.assertEqual(len(payload["routes"][0]["coordinates"]), 385)
        by_id = {p["properties"]["id"]: p for p in self.places}
        for item in payload["places"]:
            props = by_id[item["id"]]["properties"]
            source = props["sources"][0]
            self.assertEqual(item["name"], props["name"])
            self.assertEqual(item["description"], source["description"])
            self.assertEqual(item["quote"], source["quote"])
            self.assertEqual(item["quoteCues"], source["quote_cues"])

    def test_markdown_docs_cover_all_places_and_stops(self):
        places_md = (GUIDE / "places.md").read_text(encoding="utf-8")
        routes_md = (GUIDE / "routes.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^### ", places_md, flags=re.M)), 27)
        for feature in self.places:
            self.assertIn(feature["properties"]["name"], places_md)
        self.assertEqual(len(re.findall(r"^\| \d+ \|", routes_md, flags=re.M)), 23)
        for feature in self.places:
            if feature["properties"]["sources"][0]["scope"] == "route":
                self.assertIn(feature["properties"]["name"], routes_md)


if __name__ == "__main__":
    unittest.main()
