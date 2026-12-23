#!/usr/bin/env python3
"""Собирает routes.geojson из остановок и OSRM/FOSSGIS.

Линия — реконструкция, а не GPS-трек автора. Скрипт требует интернет.
Запускать из каталога moscow-guide после author_places.py.
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

from author_places import CUES, PLACES, VIDEO_IDS, timecode, youtube

ROOT = Path(__file__).resolve().parent
PLACES_BY_ID = {place["id"]: place for place in PLACES}
SOURCES = {
    (place["id"], source["video"]): source
    for place in PLACES
    for source in place["sources"]
}


def route(source_spec, video, kind, summary, reconstruction_note, stage_specs):
    place_ids = source_spec["stops"]
    stops = [PLACES_BY_ID[place_id] for place_id in place_ids]
    for place in stops:
        assert (place["id"], video) in SOURCES, (place["id"], video)
    coordinates = ";".join(f"{place['lon']:.6f},{place['lat']:.6f}" for place in stops)
    profile = "routed-foot" if kind == "walking" else "routed-car"
    url = (
        f"https://routing.openstreetmap.de/{profile}/route/v1/driving/"
        f"{coordinates}?overview=full&geometries=geojson&steps=false"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "tripmap-moscow-guide/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.load(response)
            assert payload.get("code") == "Ok", payload.get("code")
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 + attempt * 2)
    osrm = payload["routes"][0]
    legs = osrm["legs"]
    assert len(legs) == len(stops) - 1
    total_distance = round(sum(leg["distance"] for leg in legs), 1)
    total_duration = round(sum(leg["duration"] for leg in legs) / 60, 1)

    stages = []
    for index, (name, stage_summary, first_leg, last_leg) in enumerate(stage_specs, start=1):
        assert 0 <= first_leg <= last_leg < len(legs)
        stage = {
            "id": f"{source_spec['id']}-stage-{index}",
            "name": name,
            "first_leg": first_leg,
            "last_leg": last_leg,
            "summary": stage_summary,
            "distance_m": round(sum(leg["distance"] for leg in legs[first_leg:last_leg + 1]), 1),
        }
        stage["walking_min" if kind == "walking" else "driving_min"] = round(
            sum(leg["duration"] for leg in legs[first_leg:last_leg + 1]) / 60, 1
        )
        stages.append(stage)
    assert abs(sum(stage["distance_m"] for stage in stages) - total_distance) < 0.2

    # Берём по одной реплике из каждого этапа: этого достаточно для перехода к видео.
    quote_stops = [stops[stage["first_leg"]] for stage in stages]
    quotes = []
    for place in quote_stops:
        item = SOURCES[(place["id"], video)]
        cues = CUES[video]
        end_seconds = cues[item["quote_cues"][-1] - 1][1]
        quotes.append({
            "time": item["time"],
            "timecode": item["timecode"],
            "end_time": end_seconds,
            "end_timecode": timecode(end_seconds),
            "url": item["url"],
            "text": item["quote"],
        })
    stop_times = [SOURCES[(place_id, video)]["time"] for place_id in place_ids]
    start_seconds, end_seconds = min(stop_times), max(stop_times)
    properties = {
        "id": source_spec["id"],
        "name": source_spec["name"],
        "kind": kind,
        "video": video,
        "summary": summary,
        "length_m": total_distance,
        "video_start": start_seconds,
        "video_end": end_seconds,
        "video_start_url": youtube(VIDEO_IDS[video], start_seconds),
        "video_end_url": youtube(VIDEO_IDS[video], end_seconds),
        "stops": place_ids,
        "waypoints": place_ids,
        "stages": stages,
        "quotes": quotes,
        "geometry_source": (
            f"FOSSGIS/OSRM, {'пеший' if kind == 'walking' else 'автомобильный'} профиль "
            f"(routing.openstreetmap.de); {len(stops)} путевых точек, данные OpenStreetMap"
        ),
        "reconstruction_note": reconstruction_note,
    }
    properties["walking_min" if kind == "walking" else "driving_min"] = total_duration
    return {
        "type": "Feature",
        "id": source_spec["id"],
        "geometry": {"type": "LineString", "coordinates": osrm["geometry"]["coordinates"]},
        "properties": properties,
    }


ROUTES = [
    (
        {"id": "v1-day-route", "name": "Маршрут одного дня: от Воробьёвых гор до Арбата",
         "stops": ["vorobyovy-gory", "mgu", "luzhniki-cable-car", "gorky-park",
                   "muzeon", "cathedral-christ-saviour", "red-october", "ges-2",
                   "red-square", "zaryadye", "alexander-garden", "old-arbat"]},
        "v1", "walking",
        "Пешая реконструкция маршрута выходного дня Евгения Скворцова: Воробьёвы горы, МГУ, Лужники, Парк Горького, Музеон, Храм Христа Спасителя, Красный Октябрь, ГЭС-2, Красная площадь, Зарядье, Александровский сад и Старый Арбат.",
        "В видео автор не проходит весь путь пешком: между некоторыми точками он советует канатную дорогу, электросамокат или велосипед. Линия — реконструкция пешего маршрута OSRM, а не записанный трек; время не учитывает осмотр достопримечательностей.",
        [
            ("Воробьёвы горы, МГУ и Лужники", "Смотровая площадка на Воробьёвых горах, главное здание МГУ и стадион «Лужники» с канатной дорогой.", 0, 1),
            ("Парк Горького и Музеон", "Пешеходный мост, парк Горького с «Гаражом», затем «Музеон» и Новая Третьяковка.", 2, 3),
            ("Храм, Красный Октябрь и ГЭС-2", "Храм Христа Спасителя, бывшая фабрика «Красный Октябрь», «Стрелка» и ГЭС-2 с «Большой глиной».", 4, 6),
            ("Красная площадь, Зарядье и Арбат", "Красная площадь, парк «Зарядье», Александровский сад с Могилой Неизвестного Солдата и Старый Арбат.", 7, 10),
        ],
    ),
]


if __name__ == "__main__":
    features = [route(*spec) for spec in ROUTES]
    collection = {"type": "FeatureCollection", "features": features}
    (ROOT / "routes.geojson").write_text(
        json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for feature in features:
        p = feature["properties"]
        print(p["id"], p["kind"], p["length_m"], len(feature["geometry"]["coordinates"]),
              p.get("walking_min"), p.get("driving_min"))
