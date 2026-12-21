import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "rome-guide"
VIDEO_IDS = {"v1": "YqxAx3g7dR0", "v2": "gb-1wHhh5Zs", "v3": "3RjMgHXK1FA"}
VIDEO_ORDER = {"v1": 1, "v2": 2, "v3": 3}
SOURCES_BY_VIDEO = {"v1": 42, "v2": 39, "v3": 11}
ROUTE_COUNTS = {"v1": 1, "v2": 6, "v3": 1}
VIDEO_DOCS = {"v1": "places.md", "v2": "places-v2.md", "v3": "places-v3.md"}
ROUTE_DOCS = {"v1": "routes.md", "v2": "routes-v2.md", "v3": "routes-v3.md"}


def timecode(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def doc_sections(text: str):
    """Yield (title, section text) for each ### place heading in a place doc."""
    matches = list(re.finditer(r"^### (?:—|\d+)\. (.+)$", text, re.M))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        yield match.group(1), text[match.end():end]


class RomeGuideDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.places_fc = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
        cls.routes_fc = json.loads((ROOT / "routes.geojson").read_text(encoding="utf-8"))
        cls.places = cls.places_fc["features"]
        cls.routes = cls.routes_fc["features"]

    def all_sources(self):
        for feature in self.places:
            for source in feature["properties"]["sources"]:
                yield feature, source

    def source_for(self, feature, video):
        return next((s for s in feature["properties"]["sources"] if s["video"] == video), None)

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 76)
        self.assertEqual(len(self.routes), 8)
        ids = [feature["properties"]["id"] for feature in self.places]
        names = [feature["properties"]["name"] for feature in self.places]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(names), len(set(names)), "one card per physical place")

        source_counts = Counter(s["video"] for _, s in self.all_sources())
        self.assertEqual(dict(source_counts), SOURCES_BY_VIDEO)
        self.assertEqual(sum(source_counts.values()), 92)
        self.assertEqual(
            Counter(r["properties"]["video"] for r in self.routes),
            Counter(ROUTE_COUNTS),
        )
        multi = [p for p in self.places if len(p["properties"]["sources"]) > 1]
        self.assertEqual(len(multi), 14)
        self.assertEqual(
            {p["id"] for p in multi},
            {
                "fontana-di-trevi", "trastevere", "campidoglio", "colosseo",
                "via-del-corso", "piazza-di-spagna", "scalinata-trinita-dei-monti",
                "fontana-della-barcaccia", "palazzo-propaganda-fide",
                "sant-andrea-delle-fratte", "palazzo-poli", "piazza-venezia",
                "palazzo-bonaparte", "altare-della-patria",
            },
        )
        for feature in self.places:
            for field in ("video", "time", "timecode", "video_url", "scope", "order", "description", "quote"):
                self.assertNotIn(field, feature["properties"], "source fields belong in sources[]")

    def test_each_place_has_geo_sources_and_separate_primary(self):
        themes = {"space", "architecture", "fountain", "history", "food", "context"}
        for feature in self.places:
            props = feature["properties"]
            self.assertEqual(feature["geometry"]["type"], "Point")
            lon, lat = feature["geometry"]["coordinates"]
            self.assertTrue(12 < lon < 13 and 41 < lat < 42, props["id"])
            self.assertIn(props["theme"], themes, props["id"])
            self.assertTrue(props["name"].strip())
            self.assertTrue(props["name_it"].strip())
            self.assertTrue(props["geo_precision"].strip())
            self.assertTrue(props["geo_source"].strip())
            sources = props["sources"]
            self.assertTrue(sources, props["id"])
            self.assertEqual(len({s["video"] for s in sources}), len(sources), props["id"])
            self.assertEqual(sum(s["primary"] for s in sources), 1, props["id"])

            for source in sources:
                video = source["video"]
                self.assertIn(video, VIDEO_IDS, props["id"])
                self.assertTrue(source["description"].strip(), props["id"])
                self.assertTrue(source["quote"].strip(), props["id"])
                self.assertTrue(source["links"], props["id"])
                self.assertIn(source["scope"], {"route", "context"})
                if source["scope"] == "context":
                    self.assertIsNone(source["order"], (props["id"], video))
                else:
                    self.assertIsInstance(source["order"], int, (props["id"], video))
                self.assertIsInstance(source["primary_cue"], int)
                self.assertTrue(source["quote_cues"])
                match = re.match(
                    rf"^https://www\.youtube\.com/watch\?v={VIDEO_IDS[video]}&t=(\d+)s$",
                    source["url"],
                )
                self.assertIsNotNone(match, (props["id"], video))
                self.assertEqual(int(match.group(1)), source["time"])
                self.assertEqual(source["timecode"], timecode(source["time"]))
                self.assertEqual(source["links"][0]["time"], source["time"])
                self.assertEqual(source["links"][0]["url"], source["url"])

    def test_shared_places_have_one_url_per_video_source(self):
        for feature in self.places:
            sources = feature["properties"]["sources"]
            if len(sources) == 1:
                continue
            self.assertEqual(len({s["video"] for s in sources}), len(sources), feature["id"])
            self.assertEqual(len({s["url"] for s in sources}), len(sources), feature["id"])
            self.assertEqual(len({VIDEO_IDS[s["video"]] for s in sources}), len(sources), feature["id"])
            for source in sources:
                for link in source["links"]:
                    self.assertIn(f"v={VIDEO_IDS[source['video']]}", link["url"])

    def test_route_order_is_contiguous_per_video(self):
        expected = {"v1": range(1, 34), "v2": range(1, 37), "v3": range(1, 10)}
        for video, values in expected.items():
            ordered = sorted(
                source["order"]
                for feature in self.places
                for source in feature["properties"]["sources"]
                if source["video"] == video and source["order"] is not None
            )
            self.assertEqual(ordered, list(values), video)

        main_walk = next(r for r in self.routes if r["properties"]["id"] == "main-walk")
        expected_stops = [
            feature["properties"]["id"]
            for feature in sorted(
                (
                    p for p in self.places
                    if self.source_for(p, "v1")
                    and self.source_for(p, "v1")["order"] is not None
                ),
                key=lambda p: self.source_for(p, "v1")["order"],
            )
        ]
        self.assertEqual(main_walk["properties"]["stops"], expected_stops)

    def test_route_geometry_and_metadata(self):
        total_points = 0
        totals = {"v1": 0.0, "v2": 0.0, "v3": 0.0}
        place_ids = {p["properties"]["id"] for p in self.places}
        for feature in self.routes:
            props = feature["properties"]
            geometry = feature["geometry"]
            self.assertEqual(geometry["type"], "LineString")
            self.assertIn(props["video"], VIDEO_IDS)
            self.assertTrue(props["quotes"])
            self.assertTrue(props["waypoints"])
            self.assertTrue(set(props["stops"]) <= place_ids, props["id"])
            total_points += len(geometry["coordinates"])
            totals[props["video"]] += props["length_m"]
            for lon, lat in geometry["coordinates"]:
                self.assertTrue(12 < lon < 13 and 41 < lat < 42)
        self.assertEqual(total_points, 1123)
        self.assertAlmostEqual(totals["v1"], 5431.2, places=0)
        self.assertAlmostEqual(totals["v2"], 4410.1, places=0)
        self.assertAlmostEqual(totals["v3"], 3517.2, places=0)
        self.assertAlmostEqual(sum(totals.values()), 13358.5, places=0)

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
        v3 = next(r for r in self.routes if r["properties"]["id"] == "v3-main-walk")
        self.assertEqual(v3["properties"]["video"], "v3")
        self.assertEqual(len(v3["geometry"]["coordinates"]), 315)
        self.assertEqual(v3["properties"]["video_start"], 247)
        self.assertEqual(v3["properties"]["video_end"], 2108)
        self.assertEqual(v3["properties"]["length_m"], 3517.2)

    def test_data_js_matches_geojson(self):
        raw = (ROOT / "data.js").read_text(encoding="utf-8")
        payload = json.loads(raw[raw.index("{"):raw.rindex(";")])
        self.assertEqual(len(payload["places"]), len(self.places))
        self.assertEqual(len(payload["routes"]), len(self.routes))
        self.assertEqual(len(payload["meta"]["videos"]), 3)
        self.assertEqual({v["id"] for v in payload["meta"]["videos"]}, {"v1", "v2", "v3"})
        for video in payload["meta"]["videos"]:
            self.assertEqual(video["videoUrl"], f"https://www.youtube.com/watch?v={VIDEO_IDS[video['id']]}")
            self.assertTrue((ROOT / video["sourceSrt"]).resolve().is_file(), video["id"])

        by_id = {p["properties"]["id"]: p for p in self.places}
        for item in payload["places"]:
            feature = by_id[item["id"]]
            props = feature["properties"]
            self.assertEqual(item["name"], props["name"])
            self.assertEqual(item["theme"], props["theme"])
            self.assertEqual(len(item["sources"]), len(props["sources"]))
            for web, geo in zip(item["sources"], props["sources"]):
                self.assertEqual(web["video"], geo["video"])
                self.assertEqual(web["time"], geo["time"])
                self.assertEqual(web["timecode"], geo["timecode"])
                self.assertEqual(web["url"], geo["url"])
                self.assertEqual(web["description"], geo["description"])
                self.assertEqual(web["quote"], geo["quote"])
                self.assertEqual(web["links"], geo["links"])
                self.assertEqual(web["scope"], geo["scope"])
                self.assertEqual(web["order"], geo["order"])
                self.assertEqual(web["primary"], geo["primary"])

    def test_docs_cover_all_videos_and_cross_link_sources(self):
        for video in ("v1", "v2", "v3"):
            doc = (ROOT / VIDEO_DOCS[video]).read_text(encoding="utf-8")
            route_doc = (ROOT / ROUTE_DOCS[video]).read_text(encoding="utf-8")
            expected = [
                p for p in self.places if self.source_for(p, video) is not None
            ]
            self.assertEqual(doc.count("### "), len(expected), video)
            for feature in expected:
                props = feature["properties"]
                source = self.source_for(feature, video)
                prefix = f"{source['order']:02d}" if source["order"] is not None else "—"
                self.assertIn(f"### {prefix}. {props['name']}", doc)
            for route in self.routes:
                if route["properties"]["video"] == video:
                    self.assertIn(route["properties"]["id"], route_doc)

        # Every shared place points separately to each other video source in
        # every place doc where it appears.
        for video in ("v1", "v2", "v3"):
            doc = (ROOT / VIDEO_DOCS[video]).read_text(encoding="utf-8")
            sections = dict(doc_sections(doc))
            for feature in self.places:
                sources = feature["properties"]["sources"]
                if len(sources) < 2 or self.source_for(feature, video) is None:
                    continue
                section = sections[feature["properties"]["name"]]
                self.assertIn("**Это же место в других выпусках:**", section, (video, feature["id"]))
                for other in sources:
                    if other["video"] == video:
                        continue
                    self.assertIn(other["url"], section, (video, feature["id"]))

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ("76 уникальных локаций", "92 видео-источника", "8 маршрутов", "отдельная ссылка"):
            self.assertIn(needle, readme)


if __name__ == "__main__":
    unittest.main()
