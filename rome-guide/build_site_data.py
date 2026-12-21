#!/usr/bin/env python3
"""Собирает data.js для сайта из places.geojson и routes.geojson.

Запуск из каталога rome-guide:
    python3 build_site_data.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO_ID = "YqxAx3g7dR0"
VIDEO_TITLE = "РИМ | Гуляем по центру Вечного города в 4К"
VIDEO_AUTHOR = "Даниил Савельев"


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
                "nameIt": properties["name_it"],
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
                "walkingMin": properties["walking_min"],
                "videoStart": properties["video_start"],
                "videoEnd": properties["video_end"],
                "videoStartUrl": properties["video_start_url"],
                "videoEndUrl": properties["video_end_url"],
                "stops": properties["stops"],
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
            "durationSeconds": 4301,
            "sourceSrt": "../РИМ — Гуляем по центру Вечного города в 4К — субтитры.srt",
            "themes": {
                "space": {"label": "Площади и улицы", "color": "#b9553b"},
                "architecture": {"label": "Архитектура", "color": "#a34332"},
                "fountain": {"label": "Фонтаны", "color": "#2f7d8c"},
                "history": {"label": "Памятники и история", "color": "#82622f"},
                "context": {"label": "Вне маршрута", "color": "#737b7a"},
            },
        },
        "places": load_places(),
        "routes": load_routes(),
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    (ROOT / "data.js").write_text(
        "/* Сгенерировано build_site_data.py из places.geojson и routes.geojson. */\n"
        f"window.ROME_GUIDE = {encoded};\n",
        encoding="utf-8",
    )
    print(f"data.js: {len(payload['places'])} places, {len(payload['routes'])} route(s)")


if __name__ == "__main__":
    main()
