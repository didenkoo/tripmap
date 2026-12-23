#!/usr/bin/env python3
"""Собирает data.js для сайта из places.geojson и routes.geojson и обновляет docs.

Запуск из каталога novgorod-guide:
    python3 build_site_data.py

После правки GeoJSON пересоберите data.js, places.md и routes.md этой командой.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO_ID = "ThBx4319Ems"
VIDEO_URL = f"https://www.youtube.com/watch?v={VIDEO_ID}"
SOURCE_SRT = (
    "../transcripts/Великий Новгород. Маршрут на выходные 3D - Демократия, "
    "Достопримечательности, Древняя Русь [ThBx4319Ems, ru-orig] — субтитры.srt"
)
VIDEO = {
    "id": "v1",
    "videoId": VIDEO_ID,
    "title": "Великий Новгород. Маршрут на выходные 3D - Демократия, Достопримечательности, Древняя Русь",
    "shortTitle": "Великий Новгород",
    "switchLabel": "Маршрут на выходные",
    "mark": "I",
    "published": "14.01.2022",
    "year": 2022,
    "durationSeconds": 2638,
    "duration": "43:58",
    "color": "#8e5139",
    "author": "Юлия Акименко",
    "summary": "Два дня в Великом Новгороде: вокзал, Кремль, Софийский собор, Торговая сторона, улица Ильина и прогулка на теплоходе по Волхову.",
    "sourceSrt": SOURCE_SRT,
}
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


def load_places() -> list[dict]:
    collection = json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))
    places = []
    for feature in collection["features"]:
        properties = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"]
        source = properties["sources"][0]
        item = {
            "id": properties["id"],
            "name": properties["name"],
            "nameLocal": properties["name_local"],
            "kind": properties["kind"],
            "theme": properties["theme"],
            "lat": lat,
            "lng": lon,
            "geoPrecision": properties["geo_precision"],
            "geoSource": properties["geo_source"],
        }
        for key, value in source.items():
            item[camel(key)] = value
        item["sources"] = [
            {camel(key): value for key, value in src.items()}
            for src in properties["sources"]
        ]
        places.append(item)
    return places


def load_routes() -> list[dict]:
    collection = json.loads((ROOT / "routes.geojson").read_text(encoding="utf-8"))
    routes = []
    for feature in collection["features"]:
        properties = feature["properties"]
        route = {camel(key): value for key, value in properties.items() if key not in {"stages", "video_start_url", "video_end_url"}}
        route["coordinates"] = [[lat, lon] for lon, lat in feature["geometry"]["coordinates"]]
        route["stages"] = [
            {camel(key): value for key, value in stage.items()}
            for stage in properties.get("stages", [])
        ]
        route["videoStartUrl"] = properties.get("video_start_url")
        route["videoEndUrl"] = properties.get("video_end_url")
        routes.append(route)
    return routes


def num1(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def build_places_md(places: list[dict]) -> str:
    features = [f["properties"] for f in json.loads((ROOT / "places.geojson").read_text(encoding="utf-8"))["features"]]
    by_id = {f["id"]: f for f in features}
    route = [p for p in places if p["scope"] == "route"]
    context = [p for p in places if p["scope"] == "context"]
    lines = [
        "# Места из видео о Великом Новгороде",
        "",
        f"Видео: [{VIDEO_URL}]({VIDEO_URL}) · автор: {VIDEO['author']} · длительность {VIDEO['duration']}.",
        "",
        f"**{len(places)} мест:** {len(route)} в маршрутах и {len(context)} вне маршрута. "
        "Номера соответствуют рекомендованной пешей последовательности; список в гиде на сайте отсортирован по времени рассказа.",
        "",
        "Координаты — WGS84. Все ссылки на YouTube ведут на секунду, с которой начинается соответствующий фрагмент. "
        "Геоданные и описания также лежат в [places.geojson](places.geojson).",
        "",
        "> Описания — пересказ слов автора; названия и пунктуация в них нормализованы. Цитаты приведены дословно по русским автосубтитрам YouTube и могут содержать ошибки распознавания. Утверждения автора не проверялись.",
        "",
        "## Маршруты",
        "",
    ]
    for item in sorted(route, key=lambda p: p["order"] or 999):
        lines.extend(place_markdown(item, by_id[item["id"]]))
    lines.extend(["", "## Вне маршрута", ""])
    for item in sorted(context, key=lambda p: p["time"]):
        lines.extend(place_markdown(item, by_id[item["id"]]))
    lines.extend([
        "",
        "## Примечания к геоданным",
        "",
        "- **Юрьев монастырь** и **церковь Благовещения на Городище** находятся в южной части города, куда туристка попадает на теплоходе. Юрьев монастырь виден с воды и отмечен вне маршрута: остановки у него в рассказе нет. Название монастыря в субтитрах не произносится; объект опознан по кадру и положению на речном маршруте.",
        "- **Отель «Рахманинов»** назван в заголовке YouTube-главы, а не в субтитрах. Координата — здание по адресу Большая Московская улица, 10, где, по официальному сайту отеля, он находится.",
        "- **Кафе-бар «Телеграф»** привязан к адресу Людогоща, 2. Точка учреждения в OpenStreetMap не найдена: маркер стоит на здании этого адреса, а не на входе в кафе.",
        "- **Красная изба** — действующий туристский информационный центр на Сенной площади, 5. Координата — здание инфоцентра в OpenStreetMap.",
        "- **Точка теплохода** — причал у пешеходного моста в OpenStreetMap. Точное место посадки на теплоход «Вече» в видео не названо, поэтому это ориентир, а не подтверждённая стоянка.",
        "- **Озеро Ильмень** показано точкой в центре водоёма; это не место высадки. **Река Волхов** отмечена точкой в русле у Рюрикова городища, а её линия реконструирована по руслу.",
        "- **Улица Ильина** отмечена точкой на её линии, а не адресом конкретного дома. **Торговая сторона** — центром исторического района.",
        "",
        "## Источники и лицензии",
        "",
        "- Видео и его расшифровка принадлежат Юлии Акименко; цитаты приводятся с указанием автора и ссылками на таймкоды.",
        "- Геоданные и тайлы карты: © участники OpenStreetMap, ODbL 1.0; [условия](https://www.openstreetmap.org/copyright).",
        "- Пеший маршрут: FOSSGIS/OSRM, [routing.openstreetmap.de](https://routing.openstreetmap.de/), данные OpenStreetMap. Речная линия построена по руслу Волхова из OpenStreetMap relation 13954358.",
        "- Фотография на главной странице: [St. Sophia Cathedral in Veliky Novgorod (general view from the belfry)](https://commons.wikimedia.org/wiki/File:St._Sophia_Cathedral_in_Veliky_Novgorod_(general_view_from_the_belfry).jpg), автор Vityavo, CC0 1.0.",
        "- Leaflet — BSD-2-Clause ([лицензия](vendor/leaflet/LICENSE)); Leaflet.markercluster — MIT ([лицензия](vendor/markercluster/MIT-LICENCE.txt)).",
        "",
    ])
    return "\n".join(lines)


def place_markdown(item: dict, geo: dict) -> list[str]:
    source = geo["sources"][0]
    lines = []
    if item["scope"] == "route":
        lines.append(f"### {item['order']:02d}. {item['name']}")
    else:
        lines.append(f"### {item['name']}")
    lines.append("")
    lines.append(
        f"**Тип:** {item['kind']} · **Координаты (широта, долгота):** `{item['lat']:.6f}, {item['lng']:.6f}` · "
        f"**Карта:** [OpenStreetMap](https://www.openstreetmap.org/?mlat={item['lat']:.6f}&mlon={item['lng']:.6f}#map=18/{item['lat']:.6f}/{item['lng']:.6f}) · "
        f"**Видео:** [{item['timecode']}]({VIDEO_URL}&t={item['time']}s)"
    )
    lines.append("")
    lines.append(f"**Название на латинице:** {item['nameLocal']}")
    lines.append("")
    lines.append(f"**Описание из видео:** {item['description']}")
    lines.append("")
    lines.append(f"> **Цитата из субтитров:** «{source['quote']}»")
    lines.append("")
    extra = source["links"][1:]
    if extra:
        links = "; ".join(f"[{link['label']}]({link['url']})" for link in extra)
        lines.append(f"**Дополнительные фрагменты:** {links}")
        lines.append("")
    lines.append(f"**Точность координаты:** `{item['geoPrecision']}` — {item['geoSource']}")
    lines.append("")
    return lines


def build_routes_md(routes: list[dict], places: list[dict]) -> str:
    by_id = {p["id"]: p for p in places}
    lines = [
        "# Маршруты и ориентиры",
        "",
        f"Видео: [{VIDEO_URL}]({VIDEO_URL}).",
        "",
        "В выпуске два разных способа увидеть город. Пешая линия — реконструкция для карты, а не записанный трек; речная линия показывает направление прогулки на теплоходе.",
        "",
    ]
    walk = next(r for r in routes if r["id"] == "novgorod-weekend-walk")
    boat = next(r for r in routes if r["id"] == "volkhov-boat-ride")
    lines += [
        "## 1. Пеший маршрут на выходные",
        "",
        f"**Линия:** вокзал → Красная изба → Кремль → Софийский собор → Владычный двор → Грановитая палата → Софийская звонница → Присутственные места → Соколиный двор → памятник «Тысячелетие России» → пляж → кафе и гастробар → пешеходный мост → Гостиный двор → Ярославово дворище → Никольский собор → отель → улица Ильина → церковь Спаса Преображения.",
        "",
        f"- **Длина реконструкции:** {num1(walk['lengthM'] / 1000)} км",
        f"- **Чистое время ходьбы по OSRM:** {walk['walkingMin']:.0f} мин",
        f"- **Геометрия:** LineString, {len(walk['coordinates'])} вершин; [routes.geojson](routes.geojson) → объект `{walk['id']}`.",
        "- **Статус:** реконструкция FOSSGIS/OSRM, пеший профиль, 20 путевых точек; это не GPS-трек автора.",
        "",
        "### Этапы",
        "",
        "| Этап | Что происходит | Длина | Время ходьбы |",
        "|---|---|---:|---:|",
    ]
    for i, stage in enumerate(walk["stages"], start=1):
        lines.append(f"| {i}. {stage['name']} | {stage['summary']} | {num1(stage['distanceM'] / 1000)} км | {stage['walkingMin']:.0f} мин |")
    lines += [
        "",
        "### Точки в рекомендованной последовательности",
        "",
        "| № | Место | В видео | Широта, долгота |",
        "|---:|---|---|---|",
    ]
    for pid in walk["stops"]:
        place = by_id[pid]
        lines.append(f"| {place['order']} | [{place['name']}]({VIDEO_URL}&t={place['time']}s) | [{place['timecode']}]({VIDEO_URL}&t={place['time']}s) | `{place['lat']:.6f}, {place['lng']:.6f}` |")
    lines += [
        "",
        "### Оговорки к пешей линии",
        "",
        "- **Это не хронология видео и не расписание.** Порядок точек выбран так, чтобы связать описанные места в удобную прогулку; автор осматривает их в другом порядке, а некоторые возвращения к ним происходят в разные дни.",
        "- **OSRM ведёт линию по улицам, дворам и набережным OpenStreetMap.** Она может отличаться от реальных тропинок, входов и мест, где стояла автор. Чистое время ходьбы не включает остановки, музеи, обед и подъём на звонницу.",
        "- **Маршрут не охватывает теплоход, Рюриково городище и церковь Благовещения** — это отдельная речная часть ниже.",
        "- **Точки «Юрьев монастырь», «Торговая сторона», «Озеро Ильмень» и «Река Волхов»** не входят в список остановок пешего маршрута: первые две — контекстные места, остальные — природные ориентиры.",
        "",
        "## 2. На теплоходе по Волхову",
        "",
        f"**Линия:** причал у пешеходного моста → вниз по Волхову мимо Рюрикова городища → район Юрьева монастыря. Длина схематичной линии по руслу — {num1(boat['lengthM'] / 1000)} км; это не судовой трек и не оценка времени рейса.",
        "",
        f"- **Видео:** [{tc(boat['videoStart'])}–{tc(boat['videoEnd'])}]({boat['videoStartUrl']}).",
        f"- **Геометрия:** LineString, {len(boat['coordinates'])} вершин; [routes.geojson](routes.geojson) → объект `{boat['id']}`.",
        f"- **Источник линии:** {boat['geometrySource']}.",
        f"- **Оговорка:** {boat['reconstructionNote']}",
        "",
        "### Остановки и ориентиры по рассказу",
        "",
        "| № | Место | В видео | Широта, долгота |",
        "|---:|---|---|---|",
    ]
    for pid in boat["stops"]:
        place = by_id[pid]
        lines.append(f"| {place['order']} | [{place['name']}]({VIDEO_URL}&t={place['time']}s) | [{place['timecode']}]({VIDEO_URL}&t={place['time']}s) | `{place['lat']:.6f}, {place['lng']:.6f}` |")
    monastery = by_id["yuriev-monastery"]
    lines += [
        f"| — | [{monastery['name']}]({VIDEO_URL}&t={monastery['time']}s) (виден с воды) | [{monastery['timecode']}]({VIDEO_URL}&t={monastery['time']}s) | `{monastery['lat']:.6f}, {monastery['lng']:.6f}` |",
        "",
        "**Где смотреть в видео:** " + "; ".join(f"[{q['timecode']}]({q['url']})" for q in boat["quotes"]) + ".",
        "",
        "## 3. Общие оговорки",
        "",
        "- Времена в таблицах — начала фрагментов YouTube, а не длительность визитов.",
        "- Маршрут использует данные OpenStreetMap и OSRM/FOSSGIS; координаты отдельных объектов и адресов указаны в [places.md](places.md) и в полях `geo_precision` / `geo_source`.",
        "- Линия не заменяет навигатор и карту города: перед поездкой проверьте часы работы музеев, храмов, кафе и теплохода.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    places = load_places()
    routes = load_routes()
    payload = {
        "meta": {
            "title": "Великий Новгород по расшифровке",
            "videos": [{**VIDEO, "videoUrl": VIDEO_URL}],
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
        f"data.js: {len(places)} cards, {len(routes)} routes, "
        f"{len(places)} places; docs regenerated"
    )


if __name__ == "__main__":
    main()
