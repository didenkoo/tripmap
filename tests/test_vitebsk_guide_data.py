import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "vitebsk-guide"
VIDEO_IDS = {"v1": "oLMBjRft75Q", "v2": "ZQoWltQ-x3g", "v3": "J7pKuUiyNTk"}
EXPECTED_BY_VIDEO = {"v1": 40, "v2": 11, "v3": 17}
ROUTE_BY_VIDEO = {"v1": 40, "v2": 11, "v3": 16}
ROUTE_IDS = {
    "v1-heritage-walk",
    "v1-food-walk",
    "v1-zdravnevo-drive",
    "v2-vitebsk-region-drive",
    "v3-history-walk",
}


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


class VitebskGuideDataTests(unittest.TestCase):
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

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 60)
        self.assertEqual(len(self.routes), 5)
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
        shared = [f for f in self.places if len(f["properties"]["sources"]) > 1]
        self.assertEqual(len(shared), 8)
        self.assertEqual(
            {f["properties"]["id"]: len(f["properties"]["sources"]) for f in shared},
            {
                "uspensky-cathedral": 2,
                "voskresenskaya-church": 2,
                "town-hall": 2,
                "art-bench": 2,
                "makhnov-monument": 2,
                "marko-city": 2,
                "slavyansky-bazar-amphitheatre": 2,
                "three-bayonets": 2,
            },
        )
        for feature in shared:
            self.assertEqual(
                len({s["video"] for s in feature["properties"]["sources"]}),
                len(feature["properties"]["sources"]),
            )
        self.assertEqual(sum(
            source["scope"] == "context" for _, source in self.all_sources()
        ), 1)

    def test_places_have_geo_source_and_valid_video_fields(self):
        url_templates = {
            video_id: re.compile(
                rf"^https://www\.youtube\.com/watch\?v={video_id}&t=(\d+)s$"
            )
            for video_id in VIDEO_IDS.values()
        }
        themes = {"history", "temple", "architecture", "urban", "nature", "food", "stay", "context"}
        for feature, source in self.all_sources():
            props = feature["properties"]
            lon, lat = feature["geometry"]["coordinates"]
            self.assertEqual(feature["geometry"]["type"], "Point")
            self.assertTrue(29.25 < lon < 30.4 and 54.3 < lat < 55.35, props["id"])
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

    def test_route_order_is_contiguous_per_video(self):
        for video, expected_count in ROUTE_BY_VIDEO.items():
            ordered = sorted(
                source["order"]
                for _, source in self.all_sources()
                if source["video"] == video and source["scope"] == "route"
            )
            self.assertEqual(ordered, list(range(1, expected_count + 1)), video)

        for video in VIDEO_IDS:
            route_ids = [r["properties"]["id"] for r in self.routes
                         if r["properties"]["video"] == video]
            stop_ids = {stop for rid in route_ids for stop in self.routes_by_id[rid]["properties"]["stops"]}
            expected_ids = {
                feature["properties"]["id"]
                for feature, source in self.all_sources()
                if source["video"] == video and source["scope"] == "route"
            }
            self.assertEqual(stop_ids, expected_ids, video)
            for rid in route_ids:
                sequence = [
                    next(s["order"] for s in self.places_by_id(stop)["properties"]["sources"]
                         if s["video"] == video)
                    for stop in self.routes_by_id[rid]["properties"]["stops"]
                ]
                self.assertEqual(sequence, sorted(sequence), rid)

    def places_by_id(self, place_id):
        return next(feature for feature in self.places if feature["properties"]["id"] == place_id)

    def test_geometry_and_metadata(self):
        expected = {
            "v1-heritage-walk": ("walking", 730, 20, 4, 14286.1, 190.6, None),
            "v1-food-walk": ("walking", 285, 18, 3, 5134.1, 68.4, None),
            "v1-zdravnevo-drive": ("driving", 372, 2, 1, 20453.2, None, 24.4),
            "v2-vitebsk-region-drive": ("driving", 4017, 11, 4, 460330.0, None, 446.4),
            "v3-history-walk": ("walking", 281, 16, 3, 4521.8, 60.3, None),
        }
        for rid, (kind, points, stops, stages, length, walk, drive) in expected.items():
            route = self.routes_by_id[rid]
            props = route["properties"]
            geometry = route["geometry"]
            self.assertEqual(props["kind"], kind, rid)
            self.assertEqual(geometry["type"], "LineString")
            self.assertEqual(len(geometry["coordinates"]), points, rid)
            self.assertEqual(len(props["stops"]), stops, rid)
            self.assertEqual(len(props["stages"]), stages, rid)
            self.assertAlmostEqual(props["length_m"], length, delta=0.2, msg=rid)
            if walk is not None:
                self.assertAlmostEqual(props["walking_min"], walk, delta=0.2, msg=rid)
            if drive is not None:
                self.assertAlmostEqual(props["driving_min"], drive, delta=0.2, msg=rid)
            self.assertTrue(props["quotes"], rid)
            self.assertAlmostEqual(
                sum(stage["distance_m"] for stage in props["stages"]),
                props["length_m"], delta=0.2, msg=rid,
            )
            for lon, lat in geometry["coordinates"]:
                self.assertTrue(29.25 < lon < 30.5 and 54.3 < lat < 55.35, rid)

    def test_data_js_matches_geojson(self):
        self.assertEqual(self.payload["meta"]["title"], "Витебск по расшифровке")
        self.assertEqual(
            [v["videoId"] for v in self.videos],
            ["oLMBjRft75Q", "ZQoWltQ-x3g", "J7pKuUiyNTk"],
        )
        self.assertEqual([v["durationSeconds"] for v in self.videos], [2131, 2058, 2762])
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

    def test_markdown_docs_cover_all_places_and_routes(self):
        places_md = (GUIDE / "places.md").read_text(encoding="utf-8")
        routes_md = (GUIDE / "routes.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^### ", places_md, flags=re.M)), 60)
        for feature in self.places:
            self.assertIn(feature["properties"]["name"], places_md)
        for route in self.routes:
            self.assertIn(route["properties"]["name"], routes_md)
        for feature, source in self.all_sources():
            if source["scope"] == "route":
                self.assertIn(feature["properties"]["name"], routes_md)


if __name__ == "__main__":
    unittest.main()
