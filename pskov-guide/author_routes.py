#!/usr/bin/env python3
"""Собирает routes.geojson из остановок и OSRM/FOSSGIS.

Линии — реконструкция, а не GPS-трек авторов. Скрипт требует интернет.
Запускать из каталога pskov-guide после author_places.py.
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
        {"id": "v1-krom-walk", "name": "Псков: Кром, собор и Гремячая башня",
         "stops": ["krom", "dovmont-town", "trinity-cathedral", "trinity-bell-tower", "gremyachaya-tower"]},
        "v1", "walking",
        "Пешая реконструкция по местам первого выпуска в городе: Кром и Довмонтов город, Троицкий собор с колокольней и Гремячая башня.",
        "Порядок точек выбран для связной прогулки, а не повторяет хронометраж выпуска. Линия не заменяет входные билеты и режим работы объектов.",
        [
            ("Кром, Довмонтов город и Троицкий собор", "Каменная крепость, фундаменты храмов Довмонтова города и главный собор Пскова.", 0, 1),
            ("Троицкая колокольня и Гремячая башня", "От колокольни с башенными часами — к круглой башне на Гремячей горе.", 2, 3),
        ],
    ),
    (
        {"id": "v1-pskov-region-drive", "name": "Псковская область: Чудское озеро, Печоры и Пушкинские Горы",
         "stops": ["ice-battle-museum", "pskov-pechersky-monastery", "pechory-seminary", "seto-museum", "mikhailovskoye", "zoograd"]},
        "v1", "driving",
        "Большая автомобильная реконструкция по героям выпуска: Самолва и Музей Ледового побоища, Печоры, Сигово, Михайловское и Зооград.",
        "Это схема автомобильного маршрута по шести остановкам, а не записанный трек. Автор посещал места не за один день; порядок и дороги восстановлены по OSM/FOSSGIS.",
        [
            ("Самолва → Печоры: музей и монастырь", "Музей Ледового побоища, Псково-Печерский монастырь и духовная семинария.", 0, 1),
            ("Сигово → Михайловское", "Усадьба народа сето и пушкинское родовое имение.", 2, 3),
            ("Зооград", "Частный зоопарк в Пушкинских Горах.", 4, 4),
        ],
    ),
    (
        {"id": "v2-krom-walk", "name": "Кром, набережные и Запсковье",
         "stops": ["gremyachaya-tower", "kuopio-park", "new-pskov-bridge", "golden-embankment",
                   "sovetskaya-embankment", "krom", "trinity-cathedral", "krom-walls", "russia-sign",
                   "olgin-cross", "chapel-anastasia"]},
        "v2", "walking",
        "Первая часть прогулки Андрея Василискова: Гремячая башня и парк Куопио, новый мост, набережные, Кром с Троицким собором и Ольгинская набережная.",
        "Порядок остановок выстроен в удобную прогулку по карте; у автора сюжеты чередуются свободнее. Это реконструкция OSRM/FOSSGIS, а не GPS-трек.",
        [
            ("Гремячая башня → Куопио → новый мост", "Один из любимых видов автора, парк на берегу Псковы и пешеходный мост.", 0, 1),
            ("Набережные, Кром и Троицкий собор", "Золотая и Советская набережные, вход в Кром и собор.", 2, 5),
            ("Стены Крома и Ольгинская набережная", "Подъём на стены, надпись про Россию, Ольгин крест и часовня.", 6, 9),
        ],
    ),
    (
        {"id": "v2-center-walk", "name": "Вокзал, обед и центр: вторая часть прогулки",
         "stops": ["railway-station", "cafe-misha", "church-joachim-anna", "planetarium", "theater",
                   "house-of-crafts", "eiffel-mural"]},
        "v2", "walking",
        "Вторая часть городской прогулки: вокзал, кафе «Миша», церковь Иоакима и Анны, планетарий, театр, Дом ремёсел и дворовый мурал.",
        "Линия связывает места из разных эпизодов ролика и не повторяет реальный трек автора. Порядок выбран по карте.",
        [
            ("Вокзал, «Миша» и церковь Иоакима и Анны", "От вокзала на Октябрьский проспект и к старинной церкви среди хрущёвок.", 0, 1),
            ("Планетарий, театр, Дом ремёсел и мурал", "Бывшая церковь под звёздным куполом, театр, резной дом во дворе и Эйфелева башня.", 2, 5),
        ],
    ),
    (
        {"id": "v3-krom-history-walk", "name": "Кром, Довмонтов город и Мирожь: история Пскова",
         "stops": ["krom", "trinity-cathedral", "dovmont-town", "persi-wall",
                   "mirozhsky-monastery", "pokrovskaya-tower", "pokrov-church"]},
        "v3", "walking",
        "Пеший маршрут по первой половине фильма «Моя Россия»: Кром и Троицкий собор, Довмонтов город, стена Перси, Мирожский монастырь и Покровский угол.",
        "Композиция фильма монтажная; линия собирает названные места в последовательную прогулку. Путь является реконструкцией OSRM/FOSSGIS.",
        [
            ("Кром, Троицкий собор, Довмонтов город и Перси", "Главные святыни и фортификации Пскова.", 0, 2),
            ("Мирожский монастырь и Покровский угол", "Фрески Спасо-Преображенского собора, Покровская башня и храм от Пролома.", 3, 5),
        ],
    ),
    (
        {"id": "v3-churches-walk", "name": "Псковские храмы и Запсковье",
         "stops": ["nikola-so-ukhokhi", "vasily-on-gorka", "epiphany-zapskovye", "gremyachaya-tower"]},
        "v3", "walking",
        "Короткий пеший маршрут по храмам, о которых рассказывает документальный фильм: Никола со Усохи, Василий на Горке и Богоявление на Запсковье, затем Гремячая башня.",
        "Храмы упоминаются в фильме в разных исторических сюжетах; маршрут — реконструкция по карте.",
        [
            ("Никола со Усохи → Василий на Горке → Богоявление → Гремячая башня",
             "Церкви-хранилища, осадный колокол, образец гармонии Ле Корбюзье и башня у Псковы.", 0, 2),
        ],
    ),
    (
        {"id": "v3-izborsk-pechory-drive", "name": "Изборск, Печоры и места памяти",
         "stops": ["alexander-nevsky-monument", "sixth-company-memorial", "truvorovo-gorodishche",
                   "truvor-cross", "nikolsky-izborsk", "izborsk-fortress", "maly-monastery",
                   "pskov-pechersky-monastery"]},
        "v3", "driving",
        "Автомобильный маршрут по второй половине фильма: памятник на Соколихе, Черёха, Труворово городище и Изборская крепость, Мальский монастырь и Псково-Печерская обитель.",
        "Реальные поездки авторов не показаны; это реконструкция по дорогам OpenStreetMap. Расстояния и время — оценка OSRM, не расписание.",
        [
            ("Соколиха → Черёха → Труворово городище", "Памятник Александру Невскому, купол памяти 6-й роты и древнее городище.", 0, 1),
            ("Крест, Никольская церковь и Изборская крепость", "Святыни и стены Изборска на Журавьей горе.", 2, 4),
            ("Мальский монастырь и Псково-Печерская обитель", "Мальский монастырь и монастырь над пещерами.", 5, 6),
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
