# Загрузка расшифровок YouTube

Готовые разборы расшифровок:

- [Бали](https://didenkoo.github.io/tripmap/bali-guide/) ([README](bali-guide/README.md)) — 2 видеовыпуска, 31 локация, автомобильный маршрут по северу и восточный маршрут;
- [Рим](https://didenkoo.github.io/tripmap/rome-guide/) ([README](rome-guide/README.md)) — 3 видеовыпуска, 76 локаций, 8 пеших маршрутов, отдельные ссылки на источники и интерактивная карта.
- [Великий Новгород](https://didenkoo.github.io/tripmap/novgorod-guide/) ([README](novgorod-guide/README.md)) — 2 видеовыпуска, 39 локаций, пешие и автомобильный маршруты, прогулка на теплоходе по Волхову и интерактивная карта.
- [Псков](https://didenkoo.github.io/tripmap/pskov-guide/) ([README](pskov-guide/README.md)) — 3 видеовыпуска, 41 локация, 7 маршрутов (пять пеших и два автомобильных), Псковский Кром, Мирожский монастырь, Изборск, Печоры и Пушкинские Горы.
- [Витебск](https://didenkoo.github.io/tripmap/vitebsk-guide/) ([README](vitebsk-guide/README.md)) — 3 видеовыпуска, 60 локаций, 5 маршрутов по городу и Витебщине, Успенский собор, ратуша, Славянский базар, Белая церковь и Смоляны.

На каждой карте есть кнопка **«Я здесь»**: браузер по ней запрашивает разрешение и показывает текущее местоположение синей точкой с кругом точности. Сайт не сохраняет координаты; геолокация доступна по HTTPS или на localhost.

Чтобы открыть путеводитель по Бали на iPhone в той же Wi-Fi сети, запустите `bali-guide/serve-lan.command` и введите напечатанный адрес в Safari.

Скрипт `youtube_transcript.py` получает субтитры видео через `yt-dlp` и сохраняет:

- читаемый текст, разбитый на абзацы, — `* — расшифровка.txt`;
- субтитры с таймкодами — `* — субтитры.srt`.

Если для нужного языка есть загруженные автором субтитры, скрипт выберет их; иначе — автоматическую расшифровку YouTube. Тексты автоматических субтитров сохраняются без ручной корректуры, поэтому в именах собственных и пунктуации возможны ошибки.

## Установка

Нужен Python 3.10 или новее.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Использование

```bash
# Оригинальный язык видео (по умолчанию), файлы появятся в transcripts/
.venv/bin/python youtube_transcript.py "https://www.youtube.com/watch?v=YqxAx3g7dR0"

# Несколько видео за один запуск
.venv/bin/python youtube_transcript.py URL1 URL2

# Список ссылок из файла (по одной в строке; строки с # игнорируются)
.venv/bin/python youtube_transcript.py --batch-file urls.txt

# Конкретные языки в порядке приоритета
.venv/bin/python youtube_transcript.py -l ru,en -o transcripts URL

# Посмотреть доступные дорожки, ничего не скачивая
.venv/bin/python youtube_transcript.py --list-languages URL
```

Вместо полной ссылки можно передать 11-символьный ID видео. Повторный запуск не скачивает уже готовые файлы; для обновления используйте `--overwrite`.

## Параметры

| Параметр | Назначение |
|---|---|
| `-l, --language LANG` | Код языка (`ru`, `en`, …), список через запятую или `original`. По умолчанию берётся язык оригинала. |
| `-o, --output-dir DIR` | Каталог для результатов. По умолчанию `transcripts`. |
| `--batch-file FILE` | Читает ссылки из файла. |
| `--list-languages` | Показывает ручные и автоматические дорожки. |
| `--overwrite` | Перезаписывает существующие файлы. |
| `--cookies FILE` | Cookies в формате Netscape для видео, требующих входа в аккаунт. |

Файлы называются по схеме `<название> [<ID видео>, <язык>] — расшифровка.txt` и `… — субтитры.srt`. Если YouTube начал отвечать ошибкой, сначала обновите `yt-dlp`:

```bash
.venv/bin/python -m pip install -U -r requirements.txt
```

Проверить сам скрипт без обращения к YouTube:

```bash
.venv/bin/python -m unittest discover -s tests
```
