#!/usr/bin/env python3
"""Собирает data.js для сайта из places.geojson и routes.geojson.

Запуск из каталога bali-guide:
    python3 build_site_data.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO_ID = "rYwbqscWr_I"
VIDEO_TITLE = "Бали, о котором вы не знали. Большой выпуск, часть 1."
VIDEO_AUTHOR = "Эльдар Казбаев"


def load_places() -> list[dict]:
    collection = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
    places = []
    for feature in collection["features"]:
        properties = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        places.append(
            {
                "id": properties["id"],
                "order": properties["order"],
                "scope": properties["scope"],
                "theme": properties["theme"],
                "kind": properties["kind"],
                "name": properties["name"],
                "nameLocal": properties["name_local"],
                "lat": lat,
                "lng": lon,
                "time": properties["time"],
                "timecode": properties["timecode"],
                "videoUrl": properties["video_url"],
                "links": properties["links"],
                "description": properties["description"],
                "quote": properties["quote"],
                "geoPrecision": properties["geo_precision"],
                "geoSource": properties["geo_source"],
                "primaryCue": properties["primary_cue"],
            }
        )
    return places


def load_routes() -> list[dict]:
    collection = json.loads((ROOT / "routes.geojson").read_text(encoding="utf-8"))
    routes = []
    for feature in collection["features"]:
        properties = feature["properties"]
        coordinates = feature["geometry"]["coordinates"]
        routes.append(
            {
                "id": properties["id"],
                "name": properties["name"],
                "summary": properties["summary"],
                "kind": properties["kind"],
                "lengthM": properties["length_m"],
                "drivingMin": properties["driving_min"],
                "videoStart": properties["video_start"],
                "videoEnd": properties["video_end"],
                "videoStartUrl": properties["video_start_url"],
                "videoEndUrl": properties["video_end_url"],
                "stops": properties["stops"],
                "waypoints": properties["waypoints"],
                "stages": properties["stages"],
                "quotes": properties["quotes"],
                "geometrySource": properties["geometry_source"],
                "reconstructionNote": properties["reconstruction_note"],
                "coordinates": [[lat, lng] for lng, lat in coordinates],
            }
        )
    return routes


def main() -> None:
    payload = {
        "meta": {
            "videoId": VIDEO_ID,
            "title": VIDEO_TITLE,
            "author": VIDEO_AUTHOR,
            "videoUrl": f"https://www.youtube.com/watch?v={VIDEO_ID}",
            "durationSeconds": 3465,
            "sourceSrt": "../Бали, о котором вы не знали. Большой выпуск, часть 1 [rYwbqscWr_I, ru] — субтитры.srt",
            "themes": {
                "nature": {"label": "Природа", "color": "#2c6f58"},
                "culture": {"label": "Культура", "color": "#a44c31"},
                "coast": {"label": "Побережье", "color": "#236f86"},
                "stay": {"label": "Жильё", "color": "#805f27"},
                "experience": {"label": "Впечатления", "color": "#6f4c8c"},
                "context": {"label": "Вне маршрута", "color": "#737b7a"},
            },
        },
        "places": load_places(),
        "routes": load_routes(),
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    (ROOT / "data.js").write_text(
        "/* Сгенерировано build_site_data.py из places.geojson и routes.geojson. */\n"
        f"window.BALI_GUIDE = {encoded};\n",
        encoding="utf-8",
    )
    print(f"data.js: {len(payload['places'])} places, {len(payload['routes'])} route(s)")


if __name__ == "__main__":
    main()
