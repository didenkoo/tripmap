#!/usr/bin/env python3
"""Собирает data.js и документацию по материалам трёх выпусков о Витебске.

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
        "videoId": "oLMBjRft75Q",
        "title": "Почему все едут в Минск, а надо в Витебск? ВИТЕБСК НА ВЫХОДНЫЕ",
        "shortTitle": "Витебск на выходные",
        "switchLabel": "Бульба",
        "mark": "I",
        "published": "13.11.2026",
        "year": 2026,
        "durationSeconds": 2131,
        "duration": "35:31",
        "color": "#9a5234",
        "author": "Виталик Бульба",
        "summary": "Витебск на выходные: Успенский собор, ратуша, дом Шагала, «Славянский базар», скульптуры, кафе и усадьба Репина «Здравнёво».",
        "sourceSrt": "../transcripts/Почему все едут в Минск, а надо в Витебск ВИТЕБСК НА ВЫХОДНЫЕ [oLMBjRft75Q, ru-orig] — субтитры.srt",
    },
    {
        "id": "v2",
        "order": 2,
        "videoId": "ZQoWltQ-x3g",
        "title": "Витебщина и места, о которых вы не знали. ЕДЗЕМ по Беларуси",
        "shortTitle": "Витебщина",
        "switchLabel": "Рындевич",
        "mark": "II",
        "published": "19.09.2021",
        "year": 2021,
        "durationSeconds": 2058,
        "duration": "34:18",
        "color": "#286d79",
        "author": "Артём Рындевич",
        "summary": "Витебская область: Белая церковь, водяная мельница, подвесные мосты в Шарках и Бешенковичах, музей инструментов, карьер Гралево и Смоляны.",
        "sourceSrt": "../transcripts/Витебщина и места, о которых вы не знали. ЕДЗЕМ по Беларуси [ZQoWltQ-x3g, ru-orig] — субтитры.srt",
    },
    {
        "id": "v3",
        "order": 3,
        "videoId": "J7pKuUiyNTk",
        "title": "Витебск — восток Беларуси. Прогулка по Витебску; история и современность. Сентябрь 2021",
        "shortTitle": "Восток Беларуси",
        "switchLabel": "Апрельский",
        "mark": "III",
        "published": "02.10.2021",
        "year": 2021,
        "durationSeconds": 2762,
        "duration": "46:02",
        "color": "#7b5d36",
        "author": "Андрей Апрельский",
        "summary": "Большая прогулка по Витебску: площадь Победы, губернаторский дворец, Успенская гора, ратуша, училище Шагала, Славянский базар и вокзал.",
        "sourceSrt": "../transcripts/Витебск — восток Беларуси. Прогулка по Витебску; история и современность. Сентябрь 2021 [J7pKuUiyNTk, ru-orig] — субтитры.srt",
    },
]
VIDEOS_BY_ID = {video["id"]: video for video in VIDEOS}

THEMES = {
    "history": {"label": "История и археология", "color": "#8c5a35"},
    "temple": {"label": "Храмы и фрески", "color": "#99404d"},
    "architecture": {"label": "Архитектура", "color": "#5c6d69"},
    "urban": {"label": "Улицы и город", "color": "#3d6a80"},
    "nature": {"label": "Природа и вода", "color": "#2f7664"},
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
        "# Места из видео о Витебске",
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
        "- **Арт-скамейка «Сидейка»** и **скульптура «Бабушка с цветами»** не имеют собственных точек в OpenStreetMap. Маркеры поставлены по публикациям о местах установки — у перекрёстка Суворова и Комиссара Крылова и напротив Синего дома; координаты приблизительные.",
        "- **Кафе «Мон Марк»**, **LMK**, **Smile Coffee** и другие заведения привязаны к зданиям по адресам из городских публикаций. В OSM для дома 8 на Суворова указано заведение «Шагал»; это тот же адрес кафе. Для **«Гостей»** использована точка дома 1 по улице Толстого.",
        "- **Пельменная** — OSM node 473746354 на улице Янки Купалы, 12/5. **«Хутка-Смачна»** — way 172610778 на проспекте Фрунзе. **«Арена Пицца»** — OSM node 9449816456 у площади Победы. **«Хуторок»** — OSM way 30659703 (в OSM подпись «Мікалаеўскі хутарок»); название «Хуторок» взято из подписи к главе видео.",
        "- **«Арена Десерто»** и **«Ребро»** имеют по несколько точек в городе; выбраны адреса, соответствующие выпуску: Ленина, 16А и Советская, 15. **«Луна»** привязана к дому 15 на Советской улице.",
        "- **Гостиница Royal** и **«Курумэ»** отмечены по адресам Суворова, 12 и Ленина, 54; в OpenStreetMap эти заведения не подписаны своими названиями. **Дом-музей Марка Шагала** — отдельная точка на Покровской, 11, а **музей истории художественного училища** — на улице Марка Шагала, 5.",
        "- **Троицкая (Белая) церковь** — OSM way 370613534 на полуострове Черейского озера. **Водяная мельница** — OSM way 372356352 у Каменного Кривого. **Подвесной мост в Шарках** и **понтонный мост в Бешенковичах** имеют точные OSM-координаты; подвесной мост в Бешенковичах — way 372221301.",
        "- **Музей Андрея Трубецкого** находится по адресу Бешенковичи, улица Набережная, 6; в OSM точной точки музея нет, поэтому маркер стоит на улице приблизительно. **Якорная аллея** отмечена центром городского парка.",
        "- **Карьер Гралево** — OSM way 171587250. В автосубтитрах он назван «Лёва»; это ошибка распознавания, название «Гралево» подтверждается подписью к главе видео и OSM.",
        "- **Смоляны** представлены тремя отдельными точками: руины Алексеевской церкви, башня замка «Белый Ковель» и руины костёла с монастырским корпусом. **Военное кладбище** отмечено могилой Миная Шмырёва; **вокзал** — железнодорожной станцией в OpenStreetMap.",
        "",
        "## Источники и лицензии",
        "",
        "- Видео и расшифровки принадлежат Виталику Бульбе, Артёму Рындевичу и Андрею Апрельскому; цитаты приводятся с указанием автора и ссылками на таймкоды.",
        "- Геоданные и тайлы карты: © участники OpenStreetMap, ODbL 1.0; [условия](https://www.openstreetmap.org/copyright).",
        "- Пешие и автомобильные линии: FOSSGIS/OSRM, [routing.openstreetmap.de](https://routing.openstreetmap.de/), данные OpenStreetMap.",
        "- Фотография на главной странице: [Витебск. Успенский собор](https://commons.wikimedia.org/wiki/File:Витебск._Успенский_собор..JPG), автор Борис Мавлютов, CC BY-SA 3.0.",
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
        "В гиде пять реконструкций: три пешие прогулки по Витебску и две автомобильные поездки по области. "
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
            "title": "Витебск по расшифровке",
            "videos": [{**video, "videoUrl": video_url(video)} for video in VIDEOS],
            "themes": THEMES,
        },
        "places": places,
        "routes": routes,
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).replace("</", "<\\/")
    (ROOT / "data.js").write_text(
        "/* Сгенерировано build_site_data.py из places.geojson и routes.geojson. */\n"
        f"window.VITEBSK_GUIDE = {encoded};\n",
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
