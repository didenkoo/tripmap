import unittest

import youtube_transcript as yt


def json3_entry(name: str, url: str) -> dict:
    return {"ext": "json3", "name": name, "url": url}


class CaptionSelectionTests(unittest.TestCase):
    def setUp(self):
        self.info = {
            "language": "ru",
            "subtitles": {},
            "automatic_captions": {
                "ru": [json3_entry("Russian", "ru-url")],
                "ru-orig": [json3_entry("Russian (Original)", "ru-orig-url")],
                "en": [json3_entry("English", "en-url")],
                "en-US-orig": [json3_entry("English (United States) (Original)", "en-orig-url")],
            },
        }

    def test_original_prefers_original_asr_track(self):
        track = yt.choose_caption(self.info, ["original"])
        self.assertIsNotNone(track)
        self.assertEqual(track.language_code, "ru-orig")
        self.assertEqual(track.kind, "automatic")

    def test_translation_does_not_prefer_another_original(self):
        track = yt.choose_caption(self.info, ["en"])
        self.assertIsNotNone(track)
        self.assertEqual(track.language_code, "en")

    def test_manual_subtitles_win_within_language(self):
        self.info["subtitles"] = {"en": [json3_entry("English", "manual-url")]}
        track = yt.choose_caption(self.info, ["en", "ru"])
        self.assertIsNotNone(track)
        self.assertEqual(track.kind, "manual")
        self.assertEqual(track.url, "manual-url")

    def test_language_priority_is_respected(self):
        track = yt.choose_caption(self.info, ["fr", "ru"])
        self.assertIsNotNone(track)
        self.assertEqual(track.language_code, "ru-orig")

    def test_missing_language_returns_none(self):
        self.assertIsNone(yt.choose_caption(self.info, ["de"]))


class Json3Tests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "events": [
                {"tStartMs": 0, "dDurationMs": 10000},
                {
                    "tStartMs": 1000,
                    "dDurationMs": 1500,
                    "segs": [{"utf8": "Привет,"}, {"utf8": " мир."}],
                },
                {"tStartMs": 2000, "aAppend": 1, "segs": [{"utf8": "\n"}]},
                {
                    "tStartMs": 2500,
                    "dDurationMs": 4000,
                    "segs": [{"utf8": "[музыка]"}],
                },
                {
                    "tStartMs": 3000,
                    "dDurationMs": 2000,
                    "segs": [{"utf8": "Как"}, {"utf8": " дела?"}],
                },
                {
                    "tStartMs": 5000,
                    "dDurationMs": 2000,
                    "segs": [{"utf8": "За пределами видео"}],
                },
            ]
        }

    def test_parse_ignores_empty_music_and_newline_events(self):
        cues = yt.parse_json3(self.payload)
        self.assertEqual([cue.text for cue in cues], ["Привет, мир.", "Как дела?", "За пределами видео"])

    def test_finalize_trims_overlaps_and_video_tail(self):
        cues = yt.finalize_cues(yt.parse_json3(self.payload), duration_ms=4300)
        self.assertEqual(len(cues), 2)
        self.assertEqual((cues[0].start_ms, cues[0].end_ms), (1000, 2500))
        self.assertEqual((cues[1].start_ms, cues[1].end_ms), (3000, 4300))
        self.assertTrue(all(cue.end_ms > cue.start_ms for cue in cues))

    def test_srt_timestamps_and_numbering(self):
        cues = yt.finalize_cues(yt.parse_json3(self.payload), duration_ms=4300)
        srt = yt.cues_to_srt(cues)
        self.assertIn("1\n00:00:01,000 --> 00:00:02,500\nПривет, мир.", srt)
        self.assertIn("2\n00:00:03,000 --> 00:00:04,300\nКак дела?", srt)
        self.assertTrue(srt.endswith("\n"))

    def test_paragraphs_keep_all_words(self):
        cues = [
            yt.Cue(index * 3000, index * 3000 + 2500, f"Это предложение номер {index}.")
            for index in range(20)
        ]
        paragraphs = yt.build_paragraphs(cues, target_chars=250)
        self.assertGreater(len(paragraphs), 1)
        self.assertEqual(" ".join(paragraphs).split(), " ".join(cue.text for cue in cues).split())


class InputTests(unittest.TestCase):
    def test_video_id_becomes_url(self):
        self.assertEqual(
            yt.normalize_video_input("YqxAx3g7dR0"),
            "https://www.youtube.com/watch?v=YqxAx3g7dR0",
        )

    def test_url_is_unchanged(self):
        url = "https://youtu.be/YqxAx3g7dR0?t=1"
        self.assertEqual(yt.normalize_video_input(url), url)

    def test_language_list_expansion(self):
        self.assertEqual(yt.parse_requested_languages(["ru,en", "ru"]), ["ru", "en"])
        self.assertEqual(yt.parse_requested_languages(None), ["original"])


if __name__ == "__main__":
    unittest.main()
