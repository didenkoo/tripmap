import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDES = {
    "bali-guide": "BaliGuideApp",
    "rome-guide": "RomeGuideApp",
    "novgorod-guide": "NovgorodGuideApp",
    "vitebsk-guide": "VitebskGuideApp",
    "pskov-guide": "PskovGuideApp",
    "moscow-guide": "MoscowGuideApp",
}


class MapGeolocationTests(unittest.TestCase):
    def test_every_guide_wires_up_location_controls(self):
        for guide, app_global in GUIDES.items():
            with self.subTest(guide=guide):
                html = (ROOT / guide / "index.html").read_text(encoding="utf-8")
                app = (ROOT / guide / "app.js").read_text(encoding="utf-8")

                self.assertEqual(html.count('id="locate-button"'), 1)
                self.assertRegex(
                    html,
                    r'<button id="locate-button" class="map-tool map-tool--locate" '
                    r'type="button" title="Показать моё местоположение">',
                )
                self.assertIn('<span class="map-tool__label">Я здесь</span>', html)
                self.assertEqual(html.count('id="location-status"'), 1)
                self.assertRegex(
                    html,
                    r'<p class="location-status" id="location-status" role="status" '
                    r'aria-live="polite" aria-atomic="true" hidden></p>',
                )

                self.assertIn('<link rel="stylesheet" href="styles.css">', html)
                self.assertIn('<link rel="stylesheet" href="location.css">', html)
                self.assertIn('<script src="locate.js"></script>', html)
                self.assertLess(html.index('href="location.css"'), html.index('src="locate.js"'))
                self.assertLess(html.index('src="locate.js"'), html.index('src="app.js"'))

                self.assertRegex(
                    app,
                    r"const mapLocation = window\.TripmapLocate\s*\n\s*\?"
                    r"\s*window\.TripmapLocate\.setup\(map, \{ reduceMotion \}\)"
                    r"\s*\n\s*: null;",
                )
                self.assertIn(f"window.{app_global} = {{", app)
                self.assertIn("locate: mapLocation", app)

    def test_location_module_is_client_side_only(self):
        sources = {
            guide: (ROOT / guide / "locate.js").read_text(encoding="utf-8")
            for guide in GUIDES
        }
        self.assertEqual(len(set(sources.values())), 1, "копии locate.js разошлись")
        source = next(iter(sources.values()))

        self.assertIn("window.TripmapLocate = { setup };", source)
        self.assertIn("navigator.geolocation.getCurrentPosition", source)
        self.assertIn("enableHighAccuracy: true", source)
        self.assertIn("timeout: 15000", source)
        self.assertIn("maximumAge: 0", source)
        self.assertIn("window.isSecureContext === false", source)
        self.assertIn("error.code === 1", source)
        self.assertIn("error.code === 2", source)
        self.assertIn("error.code === 3", source)
        self.assertIn("L.marker(", source)
        self.assertIn("L.circle(", source)
        self.assertIn('className: "user-location-icon"', source)
        self.assertIn("accuracyLabel(accuracy)", source)
        self.assertNotRegex(source, r"\bfetch\s*\(|\bXMLHttpRequest\b|sendBeacon")

        for guide in GUIDES:
            with self.subTest(guide=guide):
                css = (ROOT / guide / "location.css").read_text(encoding="utf-8")
                for token in (
                    ".map-tool--locate",
                    ".location-status.is-error",
                    ".user-location-marker__dot",
                    "@media (max-width: 420px)",
                    "@media (max-width: 350px)",
                ):
                    self.assertIn(token, css)


if __name__ == "__main__":
    unittest.main()
