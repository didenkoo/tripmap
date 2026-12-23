#!/usr/bin/env python3
"""Собирает data.js и документацию по видео о Москве.

Запуск из каталога moscow-guide:
    python3 build_site_data.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent

VIDEOS = [
    {
        "id": "v1",
        "order": 1,
        "videoId": "pIVl6ufuAYo",
        "title": "ДОСТОПРИМЕЧАТЕЛЬНОСТИ МОСКВЫ, которые стоит посетить каждому! Где погулять в МОСКВЕ в первый раз?",
        "shortTitle": "Москва за один день",
        "switchLabel": "Скворцов",
        "mark": "I",
        "published": "27.06.2022",
        "year": 2022,
        "durationSeconds": 423,
        "duration": "7:03",
        "color": "#9a4a35",
        "author": "Евгений Скворцов",
        "summary": "Маршрут одного дня по Москве: Воробьёвы горы, МГУ, Лужники, Парк Горького, Музеон, Храм Христа Спасителя, Красный Октябрь, ГЭС-2, Красная площадь, Зарядье, Александровский сад и Старый Арбат.",
        "sourceSrt": "../transcripts/ДОСТОПРИМЕЧАТЕЛЬНОСТИ МОСКВЫ, которые стоит посетить каждому! Где погулять в МОСКВЕ в первый раз [pIVl6ufuAYo, ru-orig] — субтитры.srt",
    },
]
VIDEOS_BY_ID = {video["id"]: video for video in VIDEOS}

THEMES = {
    "history": {"label": "История и город", "color": "#8c5a35"},
    "temple": {"label": "Храмы", "color": "#99404d"},
    "architecture": {"label": "Архитектура", "color": "#5c6d69"},
    "urban": {"label": "Улицы и город", "color": "#3d6a80"},
    "nature": {"label": "Природа и парки", "color": "#2f7664"},
    "context": {"label": "Вне маршрута", "color": "#737b7a"},
}


def camel(key: str) -> str:
    return re.sub(r"_([a-z])", lambda match: match.group(1).upper(), key)


def tc(seconds: int) -> str:
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def video_url(video: dict) -> str:
    return f"https://www.youtube.com/watch?v={video['videoId']}"


def load_places() -> list[dict]:
    collection = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
    places = []
    for feature in collection["features"]:
        properties = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        sources = []
        for raw in properties["sources"]:
            sources.append({camel(key): value for key, value in raw.items()})
        places.append({
            "id": properties["id"],
            "name": properties["name"],
            "nameLocal": properties["name_local"],
            "kind": properties["kind"],
            "theme": properties["theme"],
            "lat": lat,
            "lng": lon,
            "geoPrecision": properties["geo_precision"],
            "geoSource": properties["geo_source"],
            "sources": sources,
        })
    return places


def load_routes() -> list[dict]:
    collection = json.loads((ROOT / "routes.geojson").read_text(encoding="utf-8"))
    routes = []
    for feature in collection["features"]:
        properties = feature["properties"]
        route = {camel(key): value for key, value in properties.items() if key != "stages"}
        route["stages"] = [
            {camel(key): value for key, value in stage.items()}
            for stage in properties.get("stages", [])
        ]
        route["coordinates"] = [[lat, lon] for lon, lat in feature["geometry"]["coordinates"]]
        routes.append(route)
    return routes


def num1(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def primary_source(sources: list[dict]) -> dict:
    return next(source for source in sources if source["primary"])


def plural_place(count: int) -> str:
    mod100 = count % 100
    mod10 = count % 10
    if 11 <= mod100 <= 19:
        return "мест"
    if mod10 == 1:
        return "место"
    if 2 <= mod10 <= 4:
        return "места"
    return "мест"


def place_markdown(item: dict) -> list[str]:
    lines = [
        f"### {item['name']}",
        "",
        f"**Тип:** {item['kind']} · **Тема:** {THEMES[item['theme']]['label']}",
        "",
        f"**Координаты (широта, долгота):** `{item['lat']:.6f}, {item['lng']:.6f}` · "
        f"**Карта:** [OpenStreetMap](https://www.openstreetmap.org/?mlat={item['lat']:.6f}&mlon={item['lng']:.6f}#map=18/{item['lat']:.6f}/{item['lng']:.6f})",
        "",
        f"**Название на латинице:** {item['nameLocal']}",
        "",
    ]
    for source in item["sources"]:
        video = VIDEOS_BY_ID[source["video"]]
        order = f" · **номер на маршруте:** {source['order']:02d}" if source["scope"] == "route" else ""
        lines += [
            f"**Видео:** [{source['timecode']}]({source['url']}) · **Выпуск {video['mark']}** · {video['author']}{order}",
            "",
            f"**Описание из видео:** {source['description']}",
            "",
            f"> **Цитата из субтитров:** «{source['quote']}»",
            "",
        ]
    lines += [
        f"**Источник координаты:** `{item['geoPrecision']}` — {item['geoSource']}",
        "",
    ]
    return lines


def build_places_md(places: list[dict]) -> str:
    route_places = [p for p in places if any(s["scope"] == "route" for s in p["sources"])]
    context_places = [p for p in places if not any(s["scope"] == "route" for s in p["sources"])]
    route_places.sort(key=lambda item: primary_source(item["sources"])["order"] or 999)
    context_places.sort(key=lambda item: primary_source(item["sources"])["time"])
    video = VIDEOS[0]
    lines = [
        "# Места из видео о Москве",
        "",
        f"- **Выпуск I** — [{video['title']}]({video_url(video)}) · {video['author']} · {video['duration']}.",
        "",
        f"**{len(places)} {plural_place(len(places))}:** {len(route_places)} в маршруте одного дня и "
        f"{len(context_places)} упомянуты по ходу маршрута. Одно место — одна карточка; "
        "у каждого источника свой таймкод, описание и дословная цитата.",
        "",
        "Координаты — WGS84. Все ссылки на YouTube ведут на секунду, с которой начинается фрагмент. "
        "Геоданные и описания также лежат в [places.geojson](places.geojson).",
        "",
        "> Описания — пересказ слов автора; названия и пунктуация в них нормализованы. "
        "Цитаты приведены дословно по русским автосубтитрам YouTube и могут содержать ошибки распознавания. "
        "Утверждения автора не проверялись.",
        "",
        "## Маршрут одного дня",
        "",
    ]
    for item in route_places:
        lines.extend(place_markdown(item))
    lines += ["", "## Упомянуты по ходу маршрута", ""]
    for item in context_places:
        lines.extend(place_markdown(item))
    lines += [
        "",
        "## Примечания к геоданным",
        "",
        "- **Воробьёвы горы** — центр OSM-контура смотровой площадки (way 45785063). "
        "**МГУ**, **Лужники**, **Парк Горького**, **Музеон**, **Храм Христа Спасителя**, "
        "**Красная площадь**, **Зарядье** и **Александровский сад** отмечены центрами OSM-отношений.",
        "- **Красный Октябрь** — точка корпуса 6с2 на Берсеневской набережной; это историческая "
        "территория фабрики, а не один музей. **Старый Арбат** отмечен центром OSM-линии пешеходной улицы.",
        "- **ГЭС-2** отмечена центром здания. Скульптура «Большая глина № 4» Урса Фишера стояла "
        "напротив ГЭС-2 во время съёмки в 2022 году; по сообщениям СМИ, в 2025 году её перенесли "
        "с Болотной набережной на Ленинский проспект. Поэтому отдельного маркера для скульптуры нет.",
        "- **Новая Третьяковка**, **Институт «Стрелка»** и **Могила Неизвестного Солдата** упомянуты "
        "в видео по ходу прогулки и вынесены во вкладку «Вне маршрута».",
        "- **Институт «Стрелка»** отмечен OSM-точкой бывшего института; в видео 2022 года автор "
        "говорит о приостановке его деятельности.",
        "",
        "## Источники и лицензии",
        "",
        "- Видео и расшифровка принадлежат Евгению Скворцову; цитаты приводятся с указанием автора и ссылками на таймкоды.",
        "- Геоданные и тайлы карты: © участники OpenStreetMap, ODbL 1.0; [условия](https://www.openstreetmap.org/copyright).",
        "- Линия маршрута: FOSSGIS/OSRM, [routing.openstreetmap.de](https://routing.openstreetmap.de/), данные OpenStreetMap.",
        "- Leaflet — BSD-2-Clause ([лицензия](vendor/leaflet/LICENSE)); Leaflet.markercluster — MIT ([лицензия](vendor/markercluster/MIT-LICENCE.txt)).",
        "",
    ]
    return "\n".join(lines)


def build_routes_md(routes: list[dict], places: list[dict]) -> str:
    by_id = {place["id"]: place for place in places}
    video = VIDEOS[0]
    lines = [
        "# Маршрут и ориентиры",
        "",
        "В гиде одна реконструкция — маршрут одного дня по Москве. "
        "Это не GPS-трек; конкретный путь автора в видео не записан.",
        "",
        f"Видео: [{video['title']}]({video_url(video)}) · {video['duration']}.",
        "",
    ]
    for route in routes:
        kind = "пеший" if route["kind"] == "walking" else route["kind"]
        lines += [
            f"## {route['name']}",
            "",
            route["summary"],
            "",
            f"- **Вид:** {kind}",
            f"- **Длина линии:** {num1(route['lengthM'] / 1000)} км",
            f"- **Оценка времени:** {route['walkingMin']:.0f} мин пешком",
            f"- **В видео:** [{tc(route['videoStart'])}–{tc(route['videoEnd'])}]({route['videoStartUrl']})",
            f"- **Геометрия:** [routes.geojson](routes.geojson) → `{route['id']}`",
            f"- **Источник линии:** {route['geometrySource']}",
            f"- **Оговорка:** {route['reconstructionNote']}",
            "",
            "### Этапы",
            "",
            "| Этап | Участок | Длина | Оценка времени |",
            "|---|---|---:|---:|",
        ]
        for index, stage in enumerate(route["stages"], start=1):
            lines.append(
                f"| {index}. {stage['name']} | {stage['summary']} | "
                f"{num1(stage['distanceM'] / 1000)} км | {stage['walkingMin']:.0f} мин |"
            )
        lines += [
            "",
            "### Точки",
            "",
            "| № | Место | В этом видео | Широта, долгота |",
            "|---:|---|---|---|",
        ]
        for stop_id in route["stops"]:
            place = by_id[stop_id]
            source = next(s for s in place["sources"] if s["video"] == video["id"])
            lines.append(
                f"| {source['order']} | [{place['name']}]({source['url']}) | "
                f"[{source['timecode']}]({source['url']}) | "
                f"`{place['lat']:.6f}, {place['lng']:.6f}` |"
            )
        lines.append("")
    lines += [
        "## Общие оговорки",
        "",
        "- Времена в таблицах — начала фрагментов YouTube, а не длительность визитов.",
        "- Линия использует данные OpenStreetMap и OSRM/FOSSGIS. Порядок номеров на маркерах соответствует рассказу автора.",
        "- В ролике между некоторыми точками автор предлагает канатную дорогу, электросамокат или велосипед; линия — оценка пешего пути, а не запись трека.",
        "- Линия не заменяет навигатор и карту города: перед поездкой проверьте часы работы музеев, храмов, парков и кафе.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    places = load_places()
    routes = load_routes()
    payload = {
        "meta": {
            "title": "Москва по расшифровке",
            "videos": [{**video, "videoUrl": video_url(video)} for video in VIDEOS],
            "themes": THEMES,
        },
        "places": places,
        "routes": routes,
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    (ROOT / "data.js").write_text(
        "/* Сгенерировано build_site_data.py из places.geojson и routes.geojson. */\n"
        f"window.MOSCOW_GUIDE = {encoded};\n",
        encoding="utf-8",
    )
    (ROOT / "places.md").write_text(build_places_md(places), encoding="utf-8")
    (ROOT / "routes.md").write_text(build_routes_md(routes, places), encoding="utf-8")
    print(
        f"data.js: {len(places)} places, {sum(len(p['sources']) for p in places)} sources, "
        f"{len(routes)} routes, {len(VIDEOS)} videos; docs regenerated"
    )


if __name__ == "__main__":
    main()
