#!/usr/bin/env python3
"""Собирает data.js и документацию по материалам трёх выпусков о Пскове.

Запуск из каталога novgorod-guide:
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
        "videoId": "Mta-CJ02-hg",
        "title": "Псков | Жизнь своих | Первый канал | 2025",
        "shortTitle": "Жизнь своих",
        "switchLabel": "Кривцов",
        "mark": "I",
        "published": "13.04.2025",
        "year": 2025,
        "durationSeconds": 2555,
        "duration": "42:35",
        "color": "#9a5234",
        "author": "Евгений Кривцов",
        "summary": "Телевизионное путешествие по Псковщине: Кром и Гремячая башня, Ледовое побоище, Печоры, народ сето, Михайловское и Пушкинские Горы.",
        "sourceSrt": "../transcripts/Псков Жизнь своих Первый канал 2025 [Mta-CJ02-hg, ru-orig] — субтитры.srt",
    },
    {
        "id": "v2",
        "order": 2,
        "videoId": "83HAgTUFVZA",
        "title": "Россия начинается здесь? Я съездил в Псков и мне понравилось",
        "shortTitle": "Я съездил в Псков",
        "switchLabel": "Василисков",
        "mark": "II",
        "published": "28.11.2025",
        "year": 2025,
        "durationSeconds": 2478,
        "duration": "41:18",
        "color": "#286d79",
        "author": "Андрей Василисков",
        "summary": "Городская прогулка Андрея Василискова: Кром, Гремячая башня и парк Куопио, набережные, кафе «Миша», планетарий, театр, Дом ремёсел и вокзал.",
        "sourceSrt": "../transcripts/Россия начинается здесь Я съездил в Псков и мне понравилось [83HAgTUFVZA, ru-orig] — субтитры.srt",
    },
    {
        "id": "v3",
        "order": 3,
        "videoId": "JWwE3cNhsKA",
        "title": "Псков. Россия начинается здесь",
        "shortTitle": "Россия начинается здесь",
        "switchLabel": "Шуванников",
        "mark": "III",
        "published": "25.04.2022",
        "year": 2022,
        "durationSeconds": 4591,
        "duration": "1:16:31",
        "color": "#7b5d36",
        "author": "Владимир Шуванников · «Моя Россия»",
        "summary": "Документальный фильм об обороне Пскова и Псковской земли: Кром, Довмонтов город, Мирожский монастырь, Покровский угол, Изборск, Печоры и места памяти.",
        "sourceSrt": "../transcripts/Псков. Россия начинается здесь [JWwE3cNhsKA, ru-orig] — субтитры.srt",
    },
]
VIDEOS_BY_ID = {video["id"]: video for video in VIDEOS}

THEMES = {
    "history": {"label": "История и археология", "color": "#8c5a35"},
    "temple": {"label": "Храмы и фрески", "color": "#99404d"},
    "architecture": {"label": "Архитектура", "color": "#5c6d69"},
    "urban": {"label": "Улицы и город", "color": "#3d6a80"},
    "nature": {"label": "Природа и парки", "color": "#2f7664"},
    "food": {"label": "Еда и кафе", "color": "#a7692e"},
    "stay": {"label": "Где остановиться", "color": "#76567d"},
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
            source = {camel(key): value for key, value in raw.items()}
            sources.append(source)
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


def sources_for_video(sources: list[dict], video_id: str) -> list[dict]:
    return [source for source in sources if source["video"] == video_id]


def source_label(source: dict) -> str:
    return f"Выпуск {VIDEOS_BY_ID[source['video']]['mark']}"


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


def build_places_md(places: list[dict]) -> str:
    route_places = [p for p in places if any(s["scope"] == "route" for s in p["sources"])]
    context_places = [p for p in places if not any(s["scope"] == "route" for s in p["sources"])]

    def route_key(item: dict):
        routes = [s for s in item["sources"] if s["scope"] == "route"]
        first = min(routes, key=lambda s: (VIDEOS_BY_ID[s["video"]]["order"], s["order"] or 999))
        return (VIDEOS_BY_ID[first["video"]]["order"], first["order"] or 999, first["time"])

    def context_key(item: dict):
        first = primary_source(item["sources"])
        return (VIDEOS_BY_ID[first["video"]]["order"], first["time"])

    lines = [
        "# Места из видео о Пскове",
        "",
    ]
    for video in VIDEOS:
        lines.append(
            f"- **Выпуск {video['mark']}** — [{video['title']}]({video_url(video)}) · "
            f"{video['author']} · {video['duration']}."
        )
    lines += [
        "",
        f"**{len(places)} {plural_place(len(places))}:** {len(route_places)} в маршрутах хотя бы одного выпуска и "
        f"{len(context_places)} вне маршрута. Одно место — одна карточка; у неё может быть "
        "несколько источников `sources[]` с отдельными таймкодами, цитатами и маршрутными номерами.",
        "",
        "Координаты — WGS84. Все ссылки на YouTube ведут на секунду, с которой начинается фрагмент. "
        "Геоданные и описания также лежат в [places.geojson](places.geojson).",
        "",
        "> Описания — пересказ слов авторов; названия и пунктуация в них нормализованы. Цитаты приведены дословно по русским автосубтитрам YouTube и могут содержать ошибки распознавания. Утверждения авторов не проверялись.",
        "",
        "## Маршруты",
        "",
    ]
    for item in sorted(route_places, key=route_key):
        lines.extend(place_markdown(item))
    lines += ["", "## Вне маршрута", ""]
    for item in sorted(context_places, key=context_key):
        lines.extend(place_markdown(item))
    lines += [
        "",
        "## Примечания к геоданным",
        "",
        "- **Псковский Кром** показан центром OSM-отношения крепости, а **Троицкий собор** и **Троицкая колокольня** — отдельными зданиями внутри него. **Стены Крома** отмечены смотровой точкой на стене, **Довмонтов город** и **Перси** — центрами своих OSM-отношений.",
        "- **Псково-Печерская духовная семинария** отсутствует в OpenStreetMap. Маркер стоит по адресу Юрьевская улица, 82А, по координате из городского каталога; точка приблизительная.",
        "- **Музей-усадьба народа сето** привязана к музею в деревне Сигово (OSM way 331804764). В выпуске название деревни не звучит, но семью Лыйв и музей связывают публикации о сето.",
        "- **Зооград** — частный зоопарк Андрея Голощапова в Пушкинских Горах (OSM way 117544326, Западная улица, 34). В выпуске название зоопарка не произносится, а владелец назван.",
        "- **Чудское озеро** — условная точка в акватории в районе Узмени. Точное место Ледового побоища и Вороньего камня неизвестно; в выпуске обсуждают именно эту неопределённость. Маркер не является точной привязкой события.",
        "- **Новый мост через Пскову** — OSM way 1298046194 у Крома; его неформальное прозвище «штакетник» звучит только в видео. **Золотая набережная** и **Советская набережная** показаны отдельными точками у Крома.",
        "- **Дом ремёсел** — OSM way 96345995 на улице Некрасова, 8. **Мурал с Эйфелевой башней** привязан к дому 15 на улице Красных Партизан по городским публикациям; точная стена во дворе не размечена.",
        "- **Памятник Александру Невскому** стоит на горе Соколиха, а **памятник 6-й роте** — в Черёхе; оба объекта находятся за пределами исторического центра и включены в автомобильный маршрут третьего выпуска. **Мальский монастырь** отмечен OSM-точкой у Мальского озера.",
        "- **Изборск** представлен отдельными точками городища, креста, Никольской церкви и крепости. **Труворово городище** и **Изборская крепость** — разные OSM-объекты на соседних холмах.",
        "- **Кафе «Миша»** — OSM node 1441964033 на Октябрьском проспекте, 15. **Планетарий** и **Дом ремёсел** — здания в OpenStreetMap; **вокзал** — историческое здание на Вокзальной улице, 23.",
        "",
        "## Источники и лицензии",
        "",
        "- Видео и расшифровки принадлежат Евгению Кривцову и Первому каналу, Андрею Василискову, Владимиру Шуванникову и каналу «Моя Россия»; цитаты приводятся с указанием автора и ссылками на таймкоды.",
        "- Геоданные и тайлы карты: © участники OpenStreetMap, ODbL 1.0; [условия](https://www.openstreetmap.org/copyright).",
        "- Пешие и автомобильные линии: FOSSGIS/OSRM, [routing.openstreetmap.de](https://routing.openstreetmap.de/), данные OpenStreetMap.",
        "- Фотография на главной странице: [Pskov asv07-2018 Kremlin before sunset](https://commons.wikimedia.org/wiki/File:Pskov_asv07-2018_Kremlin_before_sunset.jpg), автор A.Savin, Free Art License 1.3.",
        "- Leaflet — BSD-2-Clause ([лицензия](vendor/leaflet/LICENSE)); Leaflet.markercluster — MIT ([лицензия](vendor/markercluster/MIT-LICENCE.txt)).",
        "",
    ]
    return "\n".join(lines)


def place_markdown(item: dict) -> list[str]:
    sources = item["sources"]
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
    route_numbers = [
        f"{source_label(source)} — {source['order']:02d}"
        for source in sources
        if source["scope"] == "route"
    ]
    if route_numbers:
        lines += [f"**Номера маркеров:** {', '.join(route_numbers)}.", ""]

    for source in sources:
        video = VIDEOS_BY_ID[source["video"]]
        lines += [
            f"#### Выпуск {video['mark']} · {video['author']}",
            "",
            f"**Видео:** [{source['timecode']}]({source['url']}) · **Точность:** `{item['geoPrecision']}`",
            "",
            f"**Описание из видео:** {source['description']}",
            "",
            f"> **Цитата из субтитров:** «{source['quote']}»",
            "",
        ]
        extra = source["links"][1:]
        if extra:
            lines.append("**Дополнительные фрагменты:** " + "; ".join(
                f"[{link['label']}]({link['url']})" for link in extra
            ))
            lines.append("")

    lines += [
        f"**Источник координаты:** `{item['geoPrecision']}` — {item['geoSource']}",
        "",
    ]
    return lines


def route_minutes(route: dict) -> str:
    if route.get("walkingMin") is not None:
        return f"{route['walkingMin']:.0f} мин пешком"
    if route.get("drivingMin") is not None:
        return f"{route['drivingMin']:.0f} мин на автомобиле"
    return "—"


def build_routes_md(routes: list[dict], places: list[dict]) -> str:
    by_id = {place["id"]: place for place in places}
    lines = [
        "# Маршруты и ориентиры",
        "",
        "В гиде семь реконструкций: пешие прогулки по Пскову и две автомобильные поездки по области. "
        "Это не GPS-треки; конкретные пути авторов в видео не записаны.",
        "",
    ]
    for video in VIDEOS:
        own_routes = [route for route in routes if route["video"] == video["id"]]
        lines += [
            f"## Выпуск {video['mark']} · {video['author']} — «{video['shortTitle']}»",
            "",
            f"Видео: [{video['title']}]({video_url(video)}) · {video['duration']}.",
            "",
            f"В выпуске {len(own_routes)} {plural_route(len(own_routes))}.",
            "",
        ]
        for route in own_routes:
            kind = {"walking": "пеший", "boat": "речной", "driving": "автомобильный"}.get(route["kind"], route["kind"])
            lines += [
                f"### {route['name']}",
                "",
                route["summary"],
                "",
                f"- **Вид:** {kind}",
                f"- **Длина линии:** {num1(route['lengthM'] / 1000)} км",
                f"- **Оценка времени:** {route_minutes(route)}",
            ]
            if route.get("videoStart") is not None:
                lines.append(
                    f"- **В видео:** [{tc(route['videoStart'])}–{tc(route['videoEnd'])}]({route['videoStartUrl']})"
                )
            lines += [
                f"- **Геометрия:** [routes.geojson](routes.geojson) → `{route['id']}`",
                f"- **Источник линии:** {route.get('geometrySource', '—')}",
                f"- **Оговорка:** {route.get('reconstructionNote', '—')}",
                "",
            ]
            stages = route.get("stages", [])
            if stages:
                lines += [
                    "#### Этапы",
                    "",
                    "| Этап | Участок | Длина | Оценка времени |",
                    "|---|---|---:|---:|",
                ]
                for i, stage in enumerate(stages, start=1):
                    if stage.get("distanceM") is not None:
                        length = f"{num1(stage['distanceM'] / 1000)} км"
                    else:
                        length = "—"
                    minutes = stage.get("walkingMin")
                    if minutes is None:
                        minutes = stage.get("drivingMin")
                    elapsed = f"{minutes:.0f} мин" if minutes is not None else "—"
                    lines.append(f"| {i}. {stage['name']} | {stage.get('summary', '')} | {length} | {elapsed} |")
                lines.append("")
            lines += [
                "#### Точки",
                "",
                "| № | Место | В этом видео | Широта, долгота |",
                "|---:|---|---|---|",
            ]
            for stop_id in route["stops"]:
                place = by_id[stop_id]
                source = next(s for s in place["sources"] if s["video"] == video["id"])
                lines.append(
                    f"| {source['order'] if source['order'] is not None else '—'} | "
                    f"[{place['name']}]({source['url']}) | [{source['timecode']}]({source['url']}) | "
                    f"`{place['lat']:.6f}, {place['lng']:.6f}` |"
                )
            lines.append("")
    lines += [
        "## Общие оговорки",
        "",
        "- Времена в таблицах — начала фрагментов YouTube, а не длительность визитов.",
        "- Маршрутные линии используют данные OpenStreetMap и OSRM/FOSSGIS. Порядок чисел на маркерах задан внутри каждого выпуска; в режиме «Все» показан основной источник места и его номер.",
        "- Пешие линии не включают подъёмы, музеи, обед и другие остановки. Автомобильные линии — схемы по дорогам OpenStreetMap, а не расписание общественного транспорта.",
        "- Линия не заменяет навигатор и карту города: перед поездкой проверьте часы работы музеев, храмов, кафе и парков.",
        "",
    ]
    return "\n".join(lines)


def plural_route(count: int) -> str:
    mod100 = count % 100
    mod10 = count % 10
    if 11 <= mod100 <= 19:
        return "маршрутов"
    if mod10 == 1:
        return "маршрут"
    if 2 <= mod10 <= 4:
        return "маршрута"
    return "маршрутов"


def main() -> None:
    places = load_places()
    routes = load_routes()
    payload = {
        "meta": {
            "title": "Псков по расшифровке",
            "videos": [{**video, "videoUrl": video_url(video)} for video in VIDEOS],
            "themes": THEMES,
        },
        "places": places,
        "routes": routes,
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    (ROOT / "data.js").write_text(
        "/* Сгенерировано build_site_data.py из places.geojson и routes.geojson. */\n"
        f"window.PSKOV_GUIDE = {encoded};\n",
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
