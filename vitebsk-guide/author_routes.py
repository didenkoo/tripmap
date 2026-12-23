#!/usr/bin/env python3
"""Собирает routes.geojson из остановок и OSRM/FOSSGIS.

Линии — реконструкция, а не GPS-трек авторов. Скрипт требует интернет.
Запускать из каталога vitebsk-guide после author_places.py.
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
    request = urllib.request.Request(url, headers={"User-Agent": "tripmap-pskov-guide/1.0"})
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
        {"id": "v1-heritage-walk", "name": "Витебск на выходные: храмы, скульптуры и Ратуша",
         "stops": ["uspensky-cathedral", "pushkin-monument-bridge", "golden-fish",
                   "voskresenskaya-church", "town-hall", "art-bench", "makhnov-monument",
                   "friendly-lantern", "olgerd-monument", "chagall-house-museum",
                   "marko-city", "blue-house", "slavyansky-bazar-amphitheatre",
                   "babushka-flowers", "three-bayonets", "chagall-art-school",
                   "stena-gallery", "arena-deserto", "first-tram", "vitba-factory"]},
        "v1", "walking",
        "Пешая реконструкция по главным городским местам первого выпуска: Успенский собор, Пушкинский мост, ратуша, скульптуры и музеи, амфитеатр, «Три штыка» и фабрика «Витьба».",
        "Порядок остановок собран в связную прогулку по карте; в ролике Виталик Бульба посещает их вперемешку с гастрономическими остановками. Линия — реконструкция OSRM, а не записанный трек.",
        [
            ("Успенская гора, Пушкинский мост и Рыночная площадь", "От главного собора — к мосту Пушкина, Золотой рыбке, Воскресенской церкви и ратуше.", 0, 3),
            ("Скульптуры, Шагал и «Марко-Сити»", "Арт-скамейка, Махнов, фонарь, Ольгерд, дом-музей Шагала и пирамида «Марко-Сити».", 4, 10),
            ("Амфитеатр, «Три штыка» и улица Ленина", "Синий дом, амфитеатр, «Бабушка с цветами», мемориал и музеи на Ленина.", 11, 17),
            ("Фабрика «Витьба»", "От памятника первому трамваю — к кондитерской фабрике.", 18, 18),
        ],
    ),
    (
        {"id": "v1-food-walk", "name": "Гастрономический Витебск Виталика Бульбы",
         "stops": ["mon-marque", "dvorik-cafe", "pelmennaya", "lmk-cafe", "smile-coffee",
                   "khutka-smachna", "pushkin-times", "gosti-restobar", "khutorok",
                   "la-terrazza", "malinki", "vitebsky-traktir", "humans", "royal-hotel",
                   "kurume", "luna-coffee", "rebro-grill", "arena-pizza"]},
        "v1", "walking",
        "Пешая гастрономическая реконструкция по заведениям из первого выпуска: от «Мон Марка» и легендарной пельменной до рамена, кофе и «Арены Пиццы».",
        "Заведения из разных дней и районов собраны в одну линию. Это схема по карте, а не реальный гастрономический маршрут одного дня автора.",
        [
            ("Завтрак, пельменная и кофейни Суворова", "«Мон Марк», «Дворик», пельменная, LMK, Smile Coffee и «Хутка-Смачна».", 0, 4),
            ("Рестораны и сладости центра", "«Пушкин Таймс», «Гости», «Хуторок», La Terrazza, «Малинки», «Витебский трактир», Humans и Royal.", 5, 12),
            ("Ленина, Советская и площадь Победы", "Раменная «Курумэ», «Луна», «Ребро» и «Арена Пицца».", 13, 16),
        ],
    ),
    (
        {"id": "v1-zdravnevo-drive", "name": "В Здравнёво: усадьба Репина",
         "stops": ["hotel-vitebsk", "zdravnevo"]},
        "v1", "driving",
        "Короткая автомобильная поездка из Витебска к музею-усадьбе Ильи Репина «Здравнёво» — финальная точка первого выпуска.",
        "Точка старта условная: автор не говорит, откуда именно выехал в Здравнёво, поэтому началом выбран отель из его выпуска. Время и дорога — оценка OSRM, а не записанный трек.",
        [
            ("Гостиница «Витебск» → Здравнёво", "Около 20 километров на северо-восток; автор говорит, что ехать примерно 15 минут.", 0, 0),
        ],
    ),
    (
        {"id": "v2-vitebsk-region-drive", "name": "Витебщина: Белая церковь, мосты и Смоляны",
         "stops": ["white-church", "water-mill", "sharki-bridge", "beshenkovichi-pontoon",
                   "trubetsky-museum", "anchors-alley", "beshenkovichi-suspension",
                   "gralyovo-quarry", "smolyany-alexievskaya", "smolyany-castle",
                   "smolyany-catholic"]},
        "v2", "driving",
        "Автомобильная поездка Артёма Рындевича по Витебщине: Белая церковь, водяная мельница, два подвесных и понтонный мосты, частный музей, карьер Гралево и руины Смолян.",
        "Точка ночлега из видео не названа, поэтому в линию не включена. Поездка в ролике растянута на два дня; дороги, время и порядок остановок — реконструкция OSRM.",
        [
            ("Белая церковь → водяная мельница → Шарки", "Троицкая церковь на озере, руины мельницы XIX века и подвесной мост в Шарках.", 0, 1),
            ("Бешенковичи: переправа, музей и якоря", "Понтонный мост, домашний музей Андрея Трубецкого, Якорная аллея и второй подвесной мост.", 2, 5),
            ("Карьер Гралево", "Доломитовый карьер в десяти километрах от Витебска.", 6, 6),
            ("Смоляны: церковь, замок и костёл", "Руины Алексеевской церкви, замка «Белый Ковель» и костёла с монастырским корпусом.", 7, 9),
        ],
    ),
    (
        {"id": "v3-history-walk", "name": "Витебск исторический: от площади Победы к Успенской горе",
         "stops": ["victory-square", "three-bayonets", "los-monument", "pokrovsky-cathedral",
                   "chagall-school-building", "marko-city", "slavyansky-bazar-amphitheatre",
                   "art-bench", "uspensky-cathedral", "makhnov-monument", "mayakovsky-square",
                   "voskresenskaya-church", "town-hall", "governor-palace",
                   "heroes-1812-square", "heroes-cemetery"]},
        "v3", "walking",
        "Пешая историческая прогулка по фильму Андрея Апрельского: площадь Победы и «Три штыка», училище Шагала, амфитеатр, Успенский собор, ратуша, губернаторский дворец и места памяти.",
        "Порядок остановок упорядочен по карте для одной прогулки. В ролике автор несколько раз возвращается к уже пройденным местам; линия — реконструкция OSRM. Вокзал, которым заканчивается фильм, вынесен за маршрут.",
        [
            ("Площадь Победы, училище Шагала и «Марко-Сити»", "Мемориал, памятник Евдокии Лось, Покровский собор, училище и пирамида «Марко-Сити».", 0, 4),
            ("Амфитеатр, Успенская гора и памятник Махнову", "Летний амфитеатр, «Сидейка», Успенский собор, великан Махнов и сквер Маяковского.", 5, 9),
            ("Рыночная площадь, ратуша, дворец и места памяти", "Воскресенская церковь, ратуша, губернаторский дворец, сквер 1812 года и военное кладбище.", 10, 14),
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
