#!/usr/bin/env python3
"""Собирает data.js для сайта из places.geojson и routes.geojson.

Запуск из каталога rome-guide:
    python3 build_site_data.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

VIDEOS = [
    {
        "id": "v1",
        "order": 1,
        "videoId": "YqxAx3g7dR0",
        "title": "РИМ | Гуляем по центру Вечного города в 4К",
        "shortTitle": "Прогулка по центру",
        "switchLabel": "Прогулка",
        "mark": "I",
        "published": "17.03.2024",
        "year": 2024,
        "durationSeconds": 4301,
        "duration": "1:11:41",
        "color": "#245447",
        "author": "Даниил Савельев",
        "summary": "Линейная прогулка от Пьяцца-дель-Пополо до Колизея: Виа-Маргутта, Испанская лестница, Треви, Пьяцца-Венеция и Императорские форумы.",
        "sourceSrt": "../РИМ — Гуляем по центру Вечного города в 4К — субтитры.srt",
    },
    {
        "id": "v2",
        "order": 2,
        "videoId": "gb-1wHhh5Zs",
        "title": "Большой выпуск о РИМЕ | Таким вы его еще не видели!",
        "shortTitle": "Большой выпуск",
        "switchLabel": "Большой выпуск",
        "mark": "II",
        "published": "29.03.2025",
        "year": 2025,
        "durationSeconds": 4521,
        "duration": "1:15:21",
        "color": "#b5563d",
        "author": "Даниил Савельев",
        "summary": "Тематический выпуск о Риме: инсулы и повседневность древнего города, квартал Коппеде, Палаццо Барберини и Колонна, Трастевере, Виа-делла-Кончилиационе, Треви и Джаниколо.",
        "sourceSrt": "../Большой выпуск о РИМЕ — Таким вы его еще не видели! — субтитры.srt",
    },
    {
        "id": "v3",
        "order": 3,
        "videoId": "3RjMgHXK1FA",
        "title": "РИМ для своих: места, куда ходят ТОЛЬКО местные",
        "shortTitle": "Рим для своих",
        "switchLabel": "Для своих",
        "mark": "III",
        "published": "22.07.2025",
        "year": 2025,
        "durationSeconds": 2622,
        "duration": "43:42",
        "color": "#6d4c8b",
        "author": "А виза нужна? · Наташа @local_rome",
        "summary": "Город глазами местной: тихая Виа-Джулия, средневековый дворик, Кампо-де-Фьори, Галерея Спада, Еврейское гетто, Капитолий, обед и Bar San Calisto в Трастевере.",
        "sourceSrt": "../РИМ для своих — места, куда ходят ТОЛЬКО местные — субтитры.srt",
    },
]

THEMES = {
    "space": {"label": "Площади и улицы", "color": "#b9553b"},
    "architecture": {"label": "Архитектура", "color": "#a34332"},
    "fountain": {"label": "Фонтаны", "color": "#2f7d8c"},
    "history": {"label": "Памятники и история", "color": "#82622f"},
    "food": {"label": "Еда и кафе", "color": "#6f7f4c"},
    "context": {"label": "Вне маршрута", "color": "#737b7a"},
}


def load_places() -> list[dict]:
    collection = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
    places = []
    for feature in collection["features"]:
        properties = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        sources = []
        for source in properties["sources"]:
            sources.append(
                {
                    "video": source["video"],
                    "time": source["time"],
                    "timecode": source["timecode"],
                    "url": source["url"],
                    "description": source["description"],
                    "quote": source["quote"],
                    "links": source["links"],
                    "scope": source["scope"],
                    "order": source["order"],
                    "primary": source["primary"],
                    "primaryCue": source["primary_cue"],
                }
            )
        places.append(
            {
                "id": properties["id"],
                "theme": properties["theme"],
                "kind": properties["kind"],
                "name": properties["name"],
                "nameIt": properties["name_it"],
                "lat": lat,
                "lng": lon,
                "geoPrecision": properties["geo_precision"],
                "geoSource": properties["geo_source"],
                "sources": sources,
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
                "video": properties.get("video", "v1"),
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
                "stages": properties.get("stages", []),
                "quotes": properties["quotes"],
                "geometrySource": properties["geometry_source"],
                "reconstructionNote": properties["reconstruction_note"],
                "coordinates": [[lat, lng] for lng, lat in coordinates],
            }
        )
    return routes


def main() -> None:
    for video in VIDEOS:
        video["videoUrl"] = f"https://www.youtube.com/watch?v={video['videoId']}"
    payload = {
        "meta": {
            "title": "Рим по расшифровке",
            "videos": VIDEOS,
            "themes": THEMES,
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
    print(
        f"data.js: {len(payload['places'])} cards, "
        f"{len(payload['routes'])} routes, {len(VIDEOS)} videos"
    )


if __name__ == "__main__":
    main()
