#!/usr/bin/env python3
"""Собирает data.js и документацию по материалам двух выпусков о Новгороде.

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
        "videoId": "ThBx4319Ems",
        "title": "Великий Новгород. Маршрут на выходные 3D - Демократия, Достопримечательности, Древняя Русь",
        "shortTitle": "Маршрут на выходные",
        "switchLabel": "Акименко",
        "mark": "I",
        "published": "14.01.2022",
        "year": 2022,
        "durationSeconds": 2638,
        "duration": "43:58",
        "color": "#8e5139",
        "author": "Юлия Акименко",
        "summary": "Два дня в Великом Новгороде: вокзал, Кремль, Софийский собор, Торговая сторона, улица Ильина и прогулка на теплоходе по Волхову.",
        "sourceSrt": "../transcripts/Великий Новгород. Маршрут на выходные 3D - Демократия, Достопримечательности, Древняя Русь [ThBx4319Ems, ru-orig] — субтитры.srt",
    },
    {
        "id": "v2",
        "order": 2,
        "videoId": "FtsHmR8plSU",
        "title": "Великий Новгород: СКУКА или СТОИТ ТОГО?",
        "shortTitle": "Скука или стоит того?",
        "switchLabel": "Рындевич",
        "mark": "II",
        "published": "30.10.2026",
        "year": 2026,
        "durationSeconds": 1848,
        "duration": "30:48",
        "color": "#2d6f82",
        "author": "Артём Рындевич",
        "summary": "Взгляд Артёма Рындевича: Детинец, Софийский собор, Торговая сторона, Ильина улица, фрески Феофана Грека, Витославлицы и музеи Кремля.",
        "sourceSrt": "../transcripts/Великий Новгород СКУКА или СТОИТ ТОГО [FtsHmR8plSU, ru-orig] — субтитры.srt",
    },
]
VIDEOS_BY_ID = {video["id"]: video for video in VIDEOS}

THEMES = {
    "history": {"label": "История и археология", "color": "#8c5a35"},
    "temple": {"label": "Храмы и фрески", "color": "#99404d"},
    "architecture": {"label": "Архитектура", "color": "#5c6d69"},
    "urban": {"label": "Улицы и город", "color": "#3d6a80"},
    "nature": {"label": "Река и берега", "color": "#2f7664"},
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
        "# Места из видео о Великом Новгороде",
        "",
    ]
    for video in VIDEOS:
        lines.append(
            f"- **Выпуск {video['mark']}** — [{video['title']}]({video_url(video)}) · "
            f"{video['author']} · {video['duration']}."
        )
    lines += [
        "",
        f"**{len(places)} мест:** {len(route_places)} в маршрутах хотя бы одного выпуска и "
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
        "- **Юрьев монастырь** и **Перынский скит** находятся в южной части города, куда туристка первого выпуска попадает на теплоходе. В первом видео название монастыря не произносится: он опознан по виду с реки; во втором автор прямо называет Юрьевский монастырь и Перынский скит. Оба объекта остаются вне линий маршрутов.",
        "- **Отель «Рахманинов»** назван в заголовке YouTube-главы первого выпуска, а не в субтитрах. Координата — здание по адресу Большая Московская улица, 10, где, по официальному сайту отеля, он находится.",
        "- **Кафе-бар «Телеграф»** привязан к адресу Людогоща, 2. Точка учреждения в OpenStreetMap не найдена: маркер стоит на здании этого адреса, а не на входе в кафе.",
        "- **Красная изба** — туристский информационный центр на Сенной площади, 5; координата — здание инфоцентра в OpenStreetMap.",
        "- **Боевой ход Кремля** — обзорная дорожка по стене; в OSM отмечен музейный объект «Новгородский Боевой ход» (node 6833342770). Это ближайшая к рассказу точка, а не начало конкретной лестницы.",
        "- **Ресторан «Гусли»** — OSM node 13755097101 на Большой Московской, 20/4. Вакансии и справочники указывают адрес Ильина улица, 8; вероятно, это один дом на углу. Маркер показывает место ресторана, а не отдельный вход.",
        "- **Реставрационная мастерская Грековых** и **Музей письменности** находятся в одном здании (Кремль, 13) по данным Новгородского музея-заповедника; в OpenStreetMap это две отдельные точки в нескольких десятках метров друг от друга. В маршруте музеи соединены коротким пешим фрагментом.",
        "- **Отель «Юрьевское подворье»** привязан к OSM node 597787040 (Юрьевское шоссе, 6А). **Витославлицы** — территория музея (OSM relation 2907704), а не вход. **Перынский скит** отмечен храмом Рождества Богородицы (OSM way 46777998).",
        "- **Кафе «Культурная рюмочная»** — OSM node 10727083305 (улица Газон, 5/2); **бар «Завод»** — OSM node 5327934721 (улица Германа, 2). **Знаменский собор** — OSM relation 17336294 (Ильина улица, 26), **церковь Иоанна Предтечи на Опоках** — OSM way 28258528 (Ильина улица, 1А).",
        "- **Пешеходный мост** — середина моста (OSM way 23256190). **Пляж** — центр OSM-отношения «Новгородский пляж» (relation 5401574). **Улица Ильина** — точка на линии улицы (OSM way 31380428), а не конкретный дом. **Торговая сторона** и **Софийская сторона** — центры исторических районов (relation 14093886 и 14093962).",
        "- **Теплоход «Вече»** — причал у пешеходного моста (OSM node 7886544485); точное место посадки в ролике не названо.",
        "- **Озеро Ильмень** показано точкой в центре водоёма, а не местом высадки. **Река Волхов** отмечена точкой в русле у Рюрикова городища, а её линия реконструирована по руслу (OSM relation 13954358).",
        "",
        "## Источники и лицензии",
        "",
        "- Видео и расшифровки принадлежат Юлии Акименко и Артёму Рындевичу; цитаты приводятся с указанием автора и ссылками на таймкоды.",
        "- Геоданные и тайлы карты: © участники OpenStreetMap, ODbL 1.0; [условия](https://www.openstreetmap.org/copyright).",
        "- Пешие и автомобильные линии: FOSSGIS/OSRM, [routing.openstreetmap.de](https://routing.openstreetmap.de/), данные OpenStreetMap. Речная линия построена по руслу Волхова из OpenStreetMap relation 13954358.",
        "- Фотография на главной странице: [St. Sophia Cathedral in Veliky Novgorod (general view from the belfry)](https://commons.wikimedia.org/wiki/File:St._Sophia_Cathedral_in_Veliky_Novgorod_(general_view_from_the_belfry).jpg), автор Vityavo, CC0 1.0.",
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
        "В гиде две разные реконструкции: пешие прогулки, рейс по Волхову и автомобильная поездка в Юрьево. "
        "Это не GPS-треки и не судовой журнал; конкретные пути авторов в видео не записаны.",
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
        "- Пешие линии не включают подъёмы, музеи, обед и другие остановки. Автомобильная линия в Юрьево — схема такси, а не маршрут общественного транспорта.",
        "- Линия не заменяет навигатор и карту города: перед поездкой проверьте часы работы музеев, храмов, кафе и теплохода.",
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
            "title": "Великий Новгород по расшифровке",
            "videos": [{**video, "videoUrl": video_url(video)} for video in VIDEOS],
            "themes": THEMES,
        },
        "places": places,
        "routes": routes,
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    (ROOT / "data.js").write_text(
        "/* Сгенерировано build_site_data.py из places.geojson и routes.geojson. */\n"
        f"window.NOVGOROD_GUIDE = {encoded};\n",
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
