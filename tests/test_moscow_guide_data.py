import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "moscow-guide"
VIDEO_IDS = {"v1": "pIVl6ufuAYo"}
EXPECTED_BY_VIDEO = {"v1": 15}
ROUTE_BY_VIDEO = {"v1": 12}
ROUTE_IDS = {"v1-day-route"}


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


class MoscowGuideDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.places_fc = json.loads((GUIDE / "places.geojson").read_text(encoding="utf-8"))
        cls.routes_fc = json.loads((GUIDE / "routes.geojson").read_text(encoding="utf-8"))
        cls.places = cls.places_fc["features"]
        cls.routes = cls.routes_fc["features"]
        cls.routes_by_id = {r["properties"]["id"]: r for r in cls.routes}
        raw = (GUIDE / "data.js").read_text(encoding="utf-8")
        cls.payload = json.loads(raw[raw.index("{"):raw.rindex(";")])
        cls.videos = cls.payload["meta"]["videos"]
        cls.cues_by_video = {}
        cls.durations = {}
        for video in cls.videos:
            source_srt = GUIDE / video["sourceSrt"]
            cls.cues_by_video[video["id"]] = parse_srt(source_srt.read_text(encoding="utf-8"))
            cls.durations[video["id"]] = video["durationSeconds"]

    def all_sources(self):
        for feature in self.places:
            for source in feature["properties"]["sources"]:
                yield feature, source

    def places_by_id(self, place_id):
        return next(feature for feature in self.places if feature["properties"]["id"] == place_id)

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 15)
        self.assertEqual(len(self.routes), 1)
        self.assertEqual({r["properties"]["id"] for r in self.routes}, ROUTE_IDS)
        ids = [feature["properties"]["id"] for feature in self.places]
        self.assertEqual(len(ids), len(set(ids)))
        source_counts = Counter(source["video"] for _, source in self.all_sources())
        self.assertEqual(dict(source_counts), EXPECTED_BY_VIDEO)
        for video, expected in EXPECTED_BY_VIDEO.items():
            self.assertEqual(sum(
                any(source["video"] == video for source in feature["properties"]["sources"])
                for feature in self.places
            ), expected)
        for video, expected in ROUTE_BY_VIDEO.items():
            self.assertEqual(sum(
                1 for _, source in self.all_sources()
                if source["video"] == video and source["scope"] == "route"
            ), expected)
        self.assertEqual(sum(
            source["scope"] == "context" for _, source in self.all_sources()
        ), 3)
        self.assertEqual(len(self.videos), 1)
        self.assertEqual(sum(
            len(feature["properties"]["sources"]) for feature in self.places
        ), 15)

    def test_places_have_geo_source_and_valid_video_fields(self):
        url_templates = {
            video_id: re.compile(
                rf"^https://www\.youtube\.com/watch\?v={video_id}&t=(\d+)s$"
            )
            for video_id in VIDEO_IDS.values()
        }
        themes = {"history", "temple", "architecture", "urban", "nature", "context"}
        for feature, source in self.all_sources():
            props = feature["properties"]
            lon, lat = feature["geometry"]["coordinates"]
            self.assertEqual(feature["geometry"]["type"], "Point")
            self.assertTrue(55.6 < lat < 55.8 and 37.4 < lon < 37.7, props["id"])
            self.assertTrue(props["name"].strip())
            self.assertTrue(props["name_local"].strip())
            self.assertTrue(source["description"].strip())
            self.assertTrue(source["quote"].strip())
            self.assertIn(props["theme"], themes)
            self.assertTrue(props["geo_precision"].strip())
            self.assertTrue(props["geo_source"].strip())
            self.assertIn(source["video"], VIDEO_IDS)
            self.assertEqual(sum(s["primary"] for s in props["sources"]), 1)
            self.assertIn(source["scope"], {"route", "context"})
            self.assertEqual(source["scope"] == "route", source["order"] is not None)
            self.assertEqual(source["links"][0]["time"], source["time"])
            self.assertEqual(source["links"][0]["url"], source["url"])
            self.assertEqual(source["timecode"], timecode(source["time"]))
            self.assertLessEqual(source["time"], self.durations[source["video"]])
            match = url_templates[VIDEO_IDS[source["video"]]].match(source["url"])
            self.assertIsNotNone(match, props["id"])
            self.assertEqual(int(match.group(1)), source["time"])
            for link in source["links"]:
                link_match = url_templates[VIDEO_IDS[source["video"]]].match(link["url"])
                self.assertIsNotNone(link_match, props["id"])
                self.assertEqual(int(link_match.group(1)), link["time"])
                self.assertEqual(link["timecode"], timecode(link["time"]))
                self.assertTrue(any(
                    cue["start"] == link["time"]
                    for cue in self.cues_by_video[source["video"]]
                ))

    def test_quotes_are_verbatim_and_cues_match(self):
        for feature, source in self.all_sources():
            cues = self.cues_by_video[source["video"]]
            quote_cues = [cues[n - 1] for n in source["quote_cues"]]
            self.assertEqual(source["quote"], " ".join(cue["text"] for cue in quote_cues))
            self.assertEqual(
                list(range(source["quote_cues"][0], source["quote_cues"][-1] + 1)),
                source["quote_cues"],
            )
            self.assertIn(source["primary_cue"], source["quote_cues"])
            self.assertEqual(cues[source["primary_cue"] - 1]["start"], source["time"])

    def test_route_order_and_stops(self):
        ordered = sorted(
            source["order"]
            for _, source in self.all_sources()
            if source["scope"] == "route"
        )
        self.assertEqual(ordered, list(range(1, 13)))
        route = self.routes_by_id["v1-day-route"]
        stop_ids = route["properties"]["stops"]
        expected_ids = {
            feature["properties"]["id"]
            for feature, source in self.all_sources()
            if source["scope"] == "route"
        }
        self.assertEqual(set(stop_ids), expected_ids)
        sequence = [
            next(s["order"] for s in self.places_by_id(stop)["properties"]["sources"])
            for stop in stop_ids
        ]
        self.assertEqual(sequence, list(range(1, 13)))
        self.assertEqual(route["properties"]["waypoints"], stop_ids)
        self.assertFalse(any(
            self.places_by_id(stop)["properties"]["theme"] == "context"
            for stop in stop_ids
        ))

    def test_geometry_and_metadata(self):
        route = self.routes_by_id["v1-day-route"]
        props = route["properties"]
        geometry = route["geometry"]
        self.assertEqual(props["kind"], "walking")
        self.assertEqual(props["video"], "v1")
        self.assertEqual(geometry["type"], "LineString")
        self.assertEqual(len(geometry["coordinates"]), 1000)
        self.assertEqual(len(props["stops"]), 12)
        self.assertEqual(len(props["stages"]), 4)
        self.assertAlmostEqual(props["length_m"], 18883.6, delta=0.2)
        self.assertAlmostEqual(props["walking_min"], 251.9, delta=0.2)
        self.assertIsNone(props.get("driving_min"))
        self.assertEqual(props["video_start"], 39)
        self.assertEqual(props["video_end"], 328)
        self.assertTrue(props["quotes"])
        self.assertAlmostEqual(
            sum(stage["distance_m"] for stage in props["stages"]),
            props["length_m"], delta=0.2,
        )
        for lon, lat in geometry["coordinates"]:
            self.assertTrue(55.6 < lat < 55.8 and 37.4 < lon < 37.7)

    def test_data_js_matches_geojson(self):
        self.assertEqual(self.payload["meta"]["title"], "Москва по расшифровке")
        self.assertEqual([v["videoId"] for v in self.videos], ["pIVl6ufuAYo"])
        self.assertEqual([v["durationSeconds"] for v in self.videos], [423])
        self.assertEqual(len(self.payload["places"]), len(self.places))
        self.assertEqual(len(self.payload["routes"]), len(self.routes))
        self.assertEqual(self.payload["places"][0]["id"], self.places[0]["properties"]["id"])
        self.assertEqual(
            self.payload["places"][0]["nameLocal"],
            self.places[0]["properties"]["name_local"],
        )
        by_id = {p["properties"]["id"]: p for p in self.places}
        for item in self.payload["places"]:
            geo = by_id[item["id"]]["properties"]
            self.assertEqual(len(item["sources"]), len(geo["sources"]))
            for web, source in zip(item["sources"], geo["sources"]):
                self.assertEqual(web["video"], source["video"])
                self.assertEqual(web["quote"], source["quote"])
                self.assertEqual(web["description"], source["description"])
                self.assertEqual(web["quoteCues"], source["quote_cues"])
                self.assertEqual(web["scope"], source["scope"])
                self.assertEqual(web["order"], source["order"])
        for route in self.payload["routes"]:
            geo = self.routes_by_id[route["id"]]
            self.assertEqual(len(route["coordinates"]), len(geo["geometry"]["coordinates"]))
            self.assertEqual(route["video"], geo["properties"]["video"])

    def test_markdown_docs_cover_all_places_and_route(self):
        places_md = (GUIDE / "places.md").read_text(encoding="utf-8")
        routes_md = (GUIDE / "routes.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^### ", places_md, flags=re.M)), 15)
        for feature in self.places:
            self.assertIn(feature["properties"]["name"], places_md)
        for route in self.routes:
            self.assertIn(route["properties"]["name"], routes_md)
        for feature, source in self.all_sources():
            if source["scope"] == "route":
                self.assertIn(feature["properties"]["name"], routes_md)

    def test_homepage_lists_moscow(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="moscow-guide/"', home)
        self.assertIn('src="moscow-guide/cover.jpg"', home)
        self.assertIn("6 направлений · 14 выпусков · 262 места", home)
        self.assertIn("Москва", home)


if __name__ == "__main__":
    unittest.main()
