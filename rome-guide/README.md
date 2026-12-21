# Рим по расшифровке

Публичная версия: [didenkoo.github.io/tripmap/rome-guide](https://didenkoo.github.io/tripmap/rome-guide/).

Интерактивный путеводитель по двум видео Даниила Савельева о Риме:

| Выпуск | Видео | Длительность | Материал |
|---|---|---:|---|
| I · 17.03.2024 | [РИМ \| Гуляем по центру Вечного города в 4К](https://www.youtube.com/watch?v=YqxAx3g7dR0) | 1:11:41 | 42 карточки, 1 пеший маршрут |
| II · 29.03.2025 | [Большой выпуск о РИМЕ \| Таким вы его еще не видели!](https://www.youtube.com/watch?v=gb-1wHhh5Zs) | 1:15:21 | 39 карточек, 6 пеших фрагментов |

Второй выпуск добавлен как отдельный слой: его 39 мест имеют свои таймкоды и описания. 12 мест пересекаются с первым выпуском и намеренно оставлены отдельными карточками, потому что рассказ о них другой. Поэтому всего карточек 81, а не 69.

![Интерфейс сайта: карта и список мест](preview-desktop.png)

## Что внутри

| Файл | Назначение |
|---|---|
| [index.html](index.html) | Сайт с интерактивной картой обоих выпусков. |
| [places.md](places.md) | Выпуск I: 42 места, описания, координаты, ссылки на YouTube и дословные цитаты. |
| [places-v2.md](places-v2.md) | Выпуск II: 39 карточек, 36 основных и 3 упомянутых вскользь. |
| [places.geojson](places.geojson) | Все 81 карточка в GeoJSON (WGS84, `[долгота, широта]`); у записей есть поле `video`. |
| [routes.md](routes.md) | Выпуск I: основной маршрут, этапы, геоинформация, цитаты и упомянутые направления. |
| [routes-v2.md](routes-v2.md) | Выпуск II: 6 пеших фрагментов, геоинформация, связанный текст. |
| [routes.geojson](routes.geojson) | 7 линий: 1 маршрут первого выпуска и 6 фрагментов второго; у каждой есть `video`. |
| [data.js](data.js) | Данные для сайта; генерируется из двух GeoJSON-файлов. |
| [build_site_data.py](build_site_data.py) | Сборка `data.js` после правки GeoJSON. |
| [vendor/](vendor/) | Локальные копии Leaflet 1.9.4 и Leaflet.markercluster 1.5.3 с лицензиями. |

## Запуск сайта

```bash
cd rome-guide
python3 -m http.server 8000
# открыть http://localhost:8000
```

Можно открыть `index.html` и напрямую. Скрипты и данные сайта локальные; для подложки карты нужен интернет — тайлы загружаются с `tile.openstreetmap.org`. API-ключи, трекеры и внешние шрифты не используются.

Что умеет страница:

- переключатель **«Все · 81» / «Прогулка · 42» / «Большой выпуск · 39»**;
- общая карта с маркерами, кластерами и цветом по теме: площади, архитектура, фонтаны, история, еда;
- линии маршрутов, окрашенные по выпускам: зелёный — I, терракотовый — II;
- поиск по названию, описанию, цитате и названию выпуска;
- фильтры «Основное» / «Упомянуто»;
- выбор карточки из списка или на карте: раскрываются цитата, дополнительные таймкоды, координаты и ссылка OpenStreetMap;
- ссылки «Смотреть в видео» открывают YouTube на нужной секунде;
- постоянные ссылки на место: `index.html#place=fontana-di-trevi`, `index.html#place=v2-insula-ara-coeli`;
- адаптивная раскладка для телефона.

## О карте

**MAPS.ME** — нативное мобильное приложение, а не встраиваемая веб-карта; публичного JS SDK для сайта у него нет. Поэтому используется свободный стек OpenStreetMap:

- **Leaflet 1.9.4** — BSD-2-Clause, локально в [vendor/leaflet/](vendor/leaflet/);
- **Leaflet.markercluster 1.5.3** — MIT, локально в [vendor/markercluster/](vendor/markercluster/);
- **OpenStreetMap** — данные и стандартные тайлы, © OpenStreetMap contributors, ODbL 1.0; атрибуция выведена на карте.

## Как собирались данные

1. Каждый SRT разобран на реплики с точными стартами. В `places.geojson` сохранены `primary_cue` / `quote_cues` — номера реплик исходной расшифровки, по которым можно проверить ссылку и цитату.
2. Для каждой локации выбран фрагмент, где она впервые или наиболее содержательно обсуждается. Названия в описаниях нормализованы, а **дословные цитаты оставлены как в автосубтитрах** — с ошибками распознавания. Описания — пересказ слов автора, не независимая историческая справка.
3. Координаты взяты из OpenStreetMap (Nominatim, Overpass API). Для нескольких объектов уточнены по Turismo Roma: Giardino Grande di Palazzo Venezia, Villino delle Fate, адресная точка Via Margutta 110, церковь Санти-Винченцо-э-Анастасио. Поля `geo_precision` и `geo_source` сохранены в GeoJSON.
4. Маршруты — **реконструкция**, а не GPS-трек: OSRM/FOSSGIS, профиль `foot`, затем промежуточные точки по названным в видео улицам.
   - **Выпуск I:** одна линия, 390 вершин, 5,43 км, 72,4 мин чистого хода.
   - **Выпуск II:** 6 разрозненных фрагментов, 418 вершин, 4,41 км, 58,9 мин чистого хода. Это не непрерывный маршрут: автор переезжает между районами. Подробности и ограничения — в [routes-v2.md](routes-v2.md).

### Точность отдельных координат

- **Дом Феллини**, Via Margutta 110 (`41.909450, 12.478535`): адресная точка из [Turismo Roma](https://www.turismoroma.it/en/hospitality/alloggio-uso-turistico-22091); адрес дома № 110 подтверждается [BBC Travel](https://www.bbc.co.uk/travel/article/20110608-all-roads-lead-to-rome).
- **Дом Гоголя** (`41.904245, 12.486802`): в видео назван № 126; в OSM есть отдельные адресные точки 125 и 126. Маркер стоит у № 125.
- **Палаццо Титтони** (`41.902490, 12.487700`): в OSM контур не подписан; точка интерполирована по адресу Via Rasella, 155 и является приблизительной.
- **Villino delle Fate** (`41.918643, 12.502316`) и **Giardino Grande di Palazzo Venezia** (`41.896408, 12.481096`): точки Turismo Roma.
- **Палацци дельи Амбашатори** (`41.918656, 12.501701`): центр OSM-контура; арка находится на Виа-Дора.
- **Пиццерия Dar Poeta, Kilo, L’Isola d’Oro, Pastificio Guerra:** координаты OSM-точек заведений; адреса указаны в `geo_source`.
- Пинчо, Трастевере, Джаниколо, квартал Коппеде, Ватикан и Тиволи отмечены центрами районов/объектов, а не конкретным входом.
- Улицы и площади отмечены центральной точкой геометрии OSM и не являются точкой входа.

## GeoJSON

`places.geojson` — FeatureCollection из 81 Point-объекта, у каждого `properties.video` равно `"v1"` или `"v2"`. Основные поля: `id`, `video`, `order`, `scope`, `theme`, `kind`, `name`, `name_it`, `description`, `quote`, `time`, `timecode`, `video_url`, `links`, `geo_precision`, `geo_source`, `primary_cue`, `quote_cues`.

`routes.geojson` — FeatureCollection из 7 LineString-объектов. У каждого есть `video`: `main-walk` — единственная линия первого выпуска; шесть `v2-*` — фрагменты второго. В свойствах: `length_m`, `walking_min`, `video_start`, `video_end`, `waypoints`, `stops`, `quotes`, `reconstruction_note`.

Координаты в GeoJSON — строго **`[долгота, широта]`**, WGS84. В Markdown-файлах для читаемости указаны «широта, долгота».

После правки GeoJSON пересоберите данные сайта:

```bash
cd rome-guide
python3 build_site_data.py
```

## Лицензии и источники

- Видео и расшифровки принадлежат Даниилу Савельеву; цитаты приводятся с указанием автора и ссылками на таймкоды.
- Геоданные и тайлы карты: © участники OpenStreetMap, ODbL 1.0; [условия](https://www.openstreetmap.org/copyright).
- Маршруты: FOSSGIS/OSRM, [routing.openstreetmap.de](https://routing.openstreetmap.de/), данные OpenStreetMap.
- Leaflet — BSD-2-Clause ([лицензия](vendor/leaflet/LICENSE)); Leaflet.markercluster — MIT ([лицензия](vendor/markercluster/MIT-LICENCE.txt)).
- Дополнительные адресные точки: [Turismo Roma](https://www.turismoroma.it/) · [Villino delle Fate](https://turismoroma.it/it/luoghi/villino-delle-fate) · [Giardino Grande di Palazzo Venezia](https://www.turismoroma.it/it/luoghi/giardino-grande-di-palazzo-venezia).
