#!/usr/bin/env python3
"""Авторские данные о Москве и сборка GeoJSON из автосубтитров.

Цитаты не набираются руками, а вырезаются из SRT по номерам реплик.
После правки мест запустите этот скрипт, затем build_site_data.py.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRANSCRIPTS = ROOT.parent / "transcripts"

VIDEO_IDS = {"v1": "pIVl6ufuAYo"}
SRT = {
    "v1": "ДОСТОПРИМЕЧАТЕЛЬНОСТИ МОСКВЫ, которые стоит посетить каждому! "
          "Где погулять в МОСКВЕ в первый раз [pIVl6ufuAYo, ru-orig] — субтитры.srt",
}


def parse_srt(path: Path) -> list[tuple[int, int, str]]:
    cues = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8").strip()):
        lines = block.splitlines()
        match = re.match(
            r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", lines[1]
        )
        assert match, lines[:2]
        h1, m1, s1, _ = map(int, match.groups()[:4])
        h2, m2, s2, _ = map(int, match.groups()[4:])
        cues.append((h1 * 3600 + m1 * 60 + s1, h2 * 3600 + m2 * 60 + s2, " ".join(lines[2:])))
    return cues


def timecode(seconds: int) -> str:
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def youtube(video_id: str, seconds: int) -> str:
    return f"https://www.youtube.com/watch?v={video_id}&t={seconds}s"


CUES = {video: parse_srt(TRANSCRIPTS / name) for video, name in SRT.items()}


def source(video, start, end, description, scope="route", order=None, primary=False):
    cues = CUES[video]
    quote_cues = list(range(start, end + 1))
    quote = " ".join(cues[index - 1][2] for index in quote_cues)
    start_seconds = cues[start - 1][0]
    link = youtube(VIDEO_IDS[video], start_seconds)
    return {
        "video": video,
        "time": start_seconds,
        "timecode": timecode(start_seconds),
        "url": link,
        "description": description,
        "quote": quote,
        "links": [{
            "time": start_seconds,
            "timecode": timecode(start_seconds),
            "label": "Фрагмент видео",
            "url": link,
        }],
        "scope": scope,
        "order": order,
        "primary": primary,
        "primary_cue": start,
        "quote_cues": quote_cues,
    }


PLACES = [
    # ——— Маршрут одного дня, в порядке глав видео ———
    {
        "id": "vorobyovy-gory", "name": "Воробьёвы горы", "name_local": "Vorobyovy Gory Viewpoint",
        "kind": "Смотровая площадка", "theme": "nature", "lon": 37.5421782, "lat": 55.7092933,
        "geo_precision": "смотровая площадка",
        "geo_source": "OpenStreetMap way 45785063 (Смотровая площадка на Воробьёвых горах), центр",
        "sources": [
            source("v1", 17, 24, "Первая точка маршрута — Воробьёвы горы. Смотровая площадка находится на уровне 80 метров над рекой; по словам автора, отсюда открывается вид на Москву, а когда-то это было место сбора любителей быстрой езды на дорогих и уникальных автомобилях.", order=1, primary=True),
        ],
    },
    {
        "id": "mgu", "name": "Главное здание МГУ", "name_local": "Lomonosov Moscow State University",
        "kind": "Университет", "theme": "architecture", "lon": 37.5307556, "lat": 55.7029101,
        "geo_precision": "здание",
        "geo_source": "OpenStreetMap relation 3433571 (Главное здание МГУ), центр",
        "sources": [
            source("v1", 25, 32, "Главное здание МГУ, которое хорошо видно со смотровой площадки на Воробьёвых горах. Автор отмечает, что в главном корпусе справа и слева находятся общежития, где до сих пор живут студенты.", order=2, primary=True),
        ],
    },
    {
        "id": "luzhniki-cable-car", "name": "Лужники и канатная дорога", "name_local": "Luzhniki Stadium and Cable Car",
        "kind": "Стадион и канатная дорога", "theme": "urban", "lon": 37.5537673, "lat": 55.7157445,
        "geo_precision": "стадион",
        "geo_source": "OpenStreetMap relation 162802 (Большая спортивная арена, Лужники), центр; канатная дорога — way 272262247",
        "sources": [
            source("v1", 33, 50, "Лужники и новая канатная дорога. Автор с удовольствием проехал по ней и советует: по его словам, в понедельник проезд стоил 100 рублей, в среду — 250, а в выходные и праздники — 400. Вокруг стадиона — атмосфера спорта: бегуны, велосипедисты и просто гуляющие.", order=3, primary=True),
        ],
    },
    {
        "id": "gorky-park", "name": "Парк Горького", "name_local": "Gorky Park",
        "kind": "Парк", "theme": "nature", "lon": 37.602194, "lat": 55.730059,
        "geo_precision": "территория парка",
        "geo_source": "OpenStreetMap relation 2791365 (Парк Горького), центр",
        "sources": [
            source("v1", 51, 65, "Парк Горького, куда можно добраться на электросамокате или велосипеде. Автор вспоминает, что при смене управляющего парк стал одним из самых популярных мест у молодёжи; здесь есть галереи современного искусства, в том числе «Гараж», и прокат велосипедов и самокатов.", order=4, primary=True),
        ],
    },
    {
        "id": "muzeon", "name": "Парк искусств «Музеон»", "name_local": "Muzeon Park of Arts",
        "kind": "Парк искусств", "theme": "urban", "lon": 37.606756, "lat": 55.735609,
        "geo_precision": "территория парка",
        "geo_source": "OpenStreetMap relation 3224482 (Парк искусств Музеон), центр",
        "sources": [
            source("v1", 66, 71, "Парк искусств «Музеон»: по словам автора, здесь можно увидеть более тысячи скульптур разных эпох и познакомиться с современным искусством.", order=5, primary=True),
        ],
    },
    {
        "id": "cathedral-christ-saviour", "name": "Храм Христа Спасителя", "name_local": "Cathedral of Christ the Saviour",
        "kind": "Собор", "theme": "temple", "lon": 37.6055105, "lat": 55.7445243,
        "geo_precision": "собор",
        "geo_source": "OpenStreetMap relation 7314898 (Храм Христа Спасителя), центр",
        "sources": [
            source("v1", 73, 82, "Храм Христа Спасителя — одна из главных достопримечательностей Москвы. Автор советует зайти даже нерелигиозным людям: интерьер, по его словам, захватывает дух. В XX веке храм был разрушен, а в начале 1990-х заложили камень, с которого началось восстановление.", order=6, primary=True),
        ],
    },
    {
        "id": "red-october", "name": "Фабрика «Красный Октябрь»", "name_local": "Red October Factory",
        "kind": "Культурный квартал", "theme": "architecture", "lon": 37.6090169, "lat": 55.7403572,
        "geo_precision": "корпус фабрики",
        "geo_source": "OpenStreetMap way 160194400 (Берсеневская набережная, 6с2), центр",
        "sources": [
            source("v1", 83, 85, "Красный Октябрь — бывшая кондитерская фабрика на Берсеневской набережной, к которой автор идёт по мосту от храма. Рядом, по его словам, не менее знаменитая «Стрелка».", order=7, primary=True),
        ],
    },
    {
        "id": "ges-2", "name": "ГЭС-2 и «Большая глина № 4»", "name_local": "GES-2 and Big Clay No. 4",
        "kind": "Дом культуры и арт-объект", "theme": "urban", "lon": 37.61287, "lat": 55.74274,
        "geo_precision": "здание",
        "geo_source": "OpenStreetMap relation 13573685 (ГЭС-2), центр",
        "sources": [
            source("v1", 91, 94, "ГЭС-2 — бывшая электростанция, ставшая домом культуры и пространством современного искусства. В видео автор показывает «памятник глине» — скандальную 12-метровую скульптуру «Большая глина № 4» Урса Фишера перед зданием. В 2025 году скульптуру перенесли с Болотной набережной на Ленинский проспект.", order=8, primary=True),
        ],
    },
    {
        "id": "red-square", "name": "Красная площадь", "name_local": "Red Square",
        "kind": "Площадь", "theme": "history", "lon": 37.6215013, "lat": 55.7535908,
        "geo_precision": "площадь",
        "geo_source": "OpenStreetMap relation 1577673 (Красная площадь), центр",
        "sources": [
            source("v1", 95, 108, "Красная площадь и Кремль. Автор рассуждает, что слово «красная» могло означать «красивая», и отмечает, что зимой здесь заливают каток и устраивают рождественскую ярмарку.", order=9, primary=True),
        ],
    },
    {
        "id": "zaryadye", "name": "Парк «Зарядье»", "name_local": "Zaryadye Park",
        "kind": "Парк", "theme": "nature", "lon": 37.6289521, "lat": 55.7512136,
        "geo_precision": "территория парка",
        "geo_source": "OpenStreetMap relation 1555621 (парк «Зарядье»), центр",
        "sources": [
            source("v1", 109, 117, "Парк «Зарядье»: здесь можно гулять часами, а среди растений встречаются виды со всей страны, в том числе редкие. Название напоминает о месте за торговыми рядами старой Москвы, за стенами Кремля.", order=10, primary=True),
        ],
    },
    {
        "id": "alexander-garden", "name": "Александровский сад", "name_local": "Alexander Garden",
        "kind": "Сад", "theme": "history", "lon": 37.6135068, "lat": 55.7521461,
        "geo_precision": "территория сада",
        "geo_source": "OpenStreetMap relation 1362325 (Александровский сад), центр",
        "sources": [
            source("v1", 118, 127, "Александровский сад. До XVIII века на его месте текла Неглинная, которую по приказу Александра I убрали под землю. Автор советует не пропустить сад и сохранить его виды на фотографиях.", order=11, primary=True),
        ],
    },
    {
        "id": "old-arbat", "name": "Старый Арбат", "name_local": "Old Arbat",
        "kind": "Пешеходная улица", "theme": "urban", "lon": 37.5926913, "lat": 55.7498123,
        "geo_precision": "пешеходная улица",
        "geo_source": "OpenStreetMap way 18876101 (улица Арбат), центр",
        "sources": [
            source("v1", 128, 142, "Старый Арбат — любимое место автора, где он впервые побывал в 1994 году. Его привлекают люди, магазинчики и уличные художники; здесь проходят ярмарки, выставки, фестивали и уличные концерты. В конце маршрута можно отдохнуть в одном из многочисленных баров, ресторанов или кафе.", order=12, primary=True),
        ],
    },

    # ——— Упомянуты по ходу маршрута, но не входят в его нумерацию ———
    {
        "id": "new-tretyakov", "name": "Новая Третьяковка", "name_local": "New Tretyakov Gallery",
        "kind": "Музей", "theme": "context", "lon": 37.6062274, "lat": 55.7348087,
        "geo_precision": "здание",
        "geo_source": "OpenStreetMap node 2468882311 (Новая Третьяковка, Крымский Вал, 10)",
        "sources": [
            source("v1", 72, 73, "Новая Третьяковка рядом с Музеоном. Автор говорит, что часто здесь бывает.", scope="context", primary=True),
        ],
    },
    {
        "id": "strelka-institute", "name": "Институт «Стрелка»", "name_local": "Strelka Institute",
        "kind": "Институт и культурный центр", "theme": "context", "lon": 37.609435, "lat": 55.742314,
        "geo_precision": "здание",
        "geo_source": "OpenStreetMap node 11196018706 (Институт медиа, архитектуры и дизайна «Стрелка»)",
        "sources": [
            source("v1", 85, 90, "Институт медиа, архитектуры и дизайна «Стрелка». По словам автора, в 2009 году его основали при поддержке бара «Стрелка», а 28 февраля 2022 года институт приостановил деятельность.", scope="context", primary=True),
        ],
    },
    {
        "id": "tomb-unknown-soldier", "name": "Могила Неизвестного Солдата", "name_local": "Tomb of the Unknown Soldier",
        "kind": "Мемориал", "theme": "context", "lon": 37.6160495, "lat": 55.7548368,
        "geo_precision": "мемориал",
        "geo_source": "OpenStreetMap relation 16492515 (Могила Неизвестного Солдата), центр",
        "sources": [
            source("v1", 125, 127, "Могила Неизвестного Солдата в Александровском саду — знаковое место, куда приходят в памятные дни.", scope="context", primary=True),
        ],
    },
]


def build_places():
    features = []
    for place in PLACES:
        props = {key: value for key, value in place.items() if key not in ("lon", "lat")}
        features.append({
            "type": "Feature",
            "id": place["id"],
            "geometry": {"type": "Point", "coordinates": [place["lon"], place["lat"]]},
            "properties": props,
        })
    return {"type": "FeatureCollection", "features": features}


if __name__ == "__main__":
    collection = build_places()
    (ROOT / "places.geojson").write_text(
        json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"places.geojson: {len(PLACES)} places, "
          f"{sum(len(p['sources']) for p in PLACES)} sources")
