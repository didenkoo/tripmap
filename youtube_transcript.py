#!/usr/bin/env python3
"""Скачивает расшифровки YouTube в читаемый TXT и субтитры SRT.

Скрипт получает метаданные и дорожки субтитров через yt-dlp, выбирает
подходящий язык, разбирает YouTube JSON3 и сохраняет два файла:
  * текстовую расшифровку, разбитую на абзацы;
  * SRT с таймкодами.

Пример:
    python youtube_transcript.py "https://www.youtube.com/watch?v=..."
    python youtube_transcript.py -l ru,en -o transcripts URL1 URL2
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import textwrap
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from yt_dlp import YoutubeDL
except ModuleNotFoundError as exc:  # --help должен работать и без установленного yt-dlp
    if exc.name != "yt_dlp":
        raise
    YoutubeDL = None  # type: ignore[assignment]


YOUTUBE_ID_RE = re.compile(r"^[0-9A-Za-z_-]{11}$")
SOUND_CUE_RE = re.compile(
    r"\[(?:музыка|music|аплодисменты|applause|смех|laughter|"
    r"вздох(?:и|ов)?|sighs?|тишина|silence)\]",
    re.IGNORECASE,
)
SENTENCE_END_RE = re.compile(r"[.!?…。！？](?:[\"'»”\])]*)?$")

DEFAULT_OUTPUT_DIR = Path("transcripts")
DEFAULT_LANGUAGE = "original"


@dataclass
class Cue:
    start_ms: int
    end_ms: int | None
    text: str


@dataclass(frozen=True)
class CaptionTrack:
    language_code: str
    kind: str  # "manual" или "automatic"
    name: str
    url: str


def normalize_text(value: Any) -> str:
    """Схлопывает пробелы и переносы строк, не меняя язык текста."""
    return " ".join(str(value or "").split())


def normalize_language_code(code: str) -> str:
    return code.strip().replace("_", "-").lower()


def normalize_video_input(value: str) -> str:
    """Превращает голый YouTube ID в URL; остальные ссылки не трогает."""
    value = value.strip()
    if YOUTUBE_ID_RE.fullmatch(value):
        return f"https://www.youtube.com/watch?v={value}"
    return value


def _strip_original_suffix(code: str) -> str:
    return code.removesuffix("-orig")


def _track_containers(info: dict[str, Any]) -> tuple[dict[str, list[Any]], dict[str, list[Any]]]:
    manual = info.get("subtitles") or {}
    automatic = info.get("automatic_captions") or {}
    if not isinstance(manual, dict):
        manual = {}
    if not isinstance(automatic, dict):
        automatic = {}
    return manual, automatic


def detect_original_language(
    info: dict[str, Any],
    manual: dict[str, list[Any]] | None = None,
    automatic: dict[str, list[Any]] | None = None,
) -> str:
    """Определяет язык оригинала по метаданным либо по пометкам *-orig."""
    if manual is None or automatic is None:
        manual, automatic = _track_containers(info)

    metadata_language = normalize_language_code(str(info.get("language") or ""))
    if metadata_language:
        return metadata_language

    original_keys = sorted(
        _strip_original_suffix(normalize_language_code(str(key)))
        for key in automatic
        if normalize_language_code(str(key)).endswith("-orig")
    )
    if original_keys:
        return original_keys[0]

    if len(manual) == 1:
        return _strip_original_suffix(normalize_language_code(next(iter(manual))))

    for fallback in ("en", "ru"):
        if any(normalize_language_code(k) == fallback for k in manual):
            return fallback
        if any(normalize_language_code(k) == fallback for k in automatic):
            return fallback

    known = list(manual) + list(automatic)
    return _strip_original_suffix(normalize_language_code(str(known[0]))) if known else ""


def parse_requested_languages(values: Sequence[str] | None) -> list[str]:
    """Разбирает -l ru,en, -l en и значение по умолчанию original."""
    raw_values = list(values) if values else [DEFAULT_LANGUAGE]
    requested: list[str] = []
    for raw_value in raw_values:
        for part in str(raw_value).split(","):
            code = normalize_language_code(part)
            if code and code not in requested:
                requested.append(code)
    return requested or [DEFAULT_LANGUAGE]


def _pick_json3(entries: Sequence[Any]) -> dict[str, Any] | None:
    for entry in entries:
        if (
            isinstance(entry, dict)
            and entry.get("ext") == "json3"
            and entry.get("url")
        ):
            return entry
    return None


def _language_match_score(track_key: str, wanted: str) -> int:
    """2 — точное совпадение, 1 — тот же основной язык, 0 — не подходит."""
    base = _strip_original_suffix(normalize_language_code(track_key))
    wanted = normalize_language_code(wanted)
    if base == wanted:
        return 2
    if base.split("-", 1)[0] == wanted.split("-", 1)[0]:
        return 1
    return 0


def _best_key(
    tracks: dict[str, list[Any]],
    wanted: str,
    *,
    automatic: bool,
    original: str,
) -> str | None:
    scored: list[tuple[tuple[int, ...], str]] = []
    wanted_primary = normalize_language_code(wanted).split("-", 1)[0]
    original_primary = normalize_language_code(original).split("-", 1)[0]
    wanted_is_original = bool(original_primary) and wanted_primary == original_primary

    for raw_key, entries in tracks.items():
        key = normalize_language_code(str(raw_key))
        match_score = _language_match_score(key, wanted)
        if not match_score or not _pick_json3(entries):
            continue

        if automatic:
            base = _strip_original_suffix(key)
            has_orig_suffix = key.endswith("-orig")
            exact = int(base == normalize_language_code(wanted))
            # Для языка оригинала YouTube отдаёт более точную ASR-дорожку
            # с суффиксом -orig. Для переводов, наоборот, обычную дорожку.
            correct_variant = int(has_orig_suffix == wanted_is_original)
            rank = (0 if correct_variant else 1, 0 if exact else 1, key)
        else:
            rank = (0 if match_score == 2 else 1, key)

        scored.append((rank, str(raw_key)))

    if not scored:
        return None
    return min(scored)[1]


def _make_track(
    collection: dict[str, list[Any]],
    key: str,
    *,
    kind: str,
) -> CaptionTrack | None:
    entries = collection.get(key)
    if not isinstance(entries, list):
        return None
    entry = _pick_json3(entries)
    if entry is None:
        return None
    language_code = normalize_language_code(key)
    name = normalize_text(entry.get("name") or key)
    return CaptionTrack(
        language_code=language_code,
        kind=kind,
        name=name,
        url=str(entry["url"]),
    )


def choose_caption(info: dict[str, Any], requested_languages: Sequence[str]) -> CaptionTrack | None:
    """Выбирает ручную дорожку (при наличии) или автоматическую.

    Языки перебираются в порядке приоритета. Внутри языка ручные субтитры
    важнее автоматических. Для языка оригинала автоматическая дорожка
    с суффиксом -orig предпочтительнее обычной автоматической.
    """
    manual_raw, automatic_raw = _track_containers(info)
    manual = {normalize_language_code(str(k)): v for k, v in manual_raw.items()}
    automatic = {normalize_language_code(str(k)): v for k, v in automatic_raw.items()}
    original = detect_original_language(info, manual_raw, automatic_raw)

    expanded: list[str] = []
    for wanted in requested_languages:
        if wanted == "original":
            if original:
                wanted = original
            elif automatic:
                # Крайний случай: метаданных о языке нет, но есть *-orig.
                wanted = detect_original_language(info, manual_raw, automatic_raw)
            else:
                wanted = ""
        if wanted and wanted not in expanded:
            expanded.append(wanted)

    for wanted in expanded:
        for tracks, kind in ((manual, "manual"), (automatic, "automatic")):
            key = _best_key(
                tracks,
                wanted,
                automatic=kind == "automatic",
                original=original,
            )
            if key is not None:
                return _make_track(tracks, key, kind=kind)

    return None


def available_languages(info: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Возвращает список (код, название, тип) для --list-languages."""
    manual, automatic = _track_containers(info)
    result: list[tuple[str, str, str]] = []
    for kind, collection in (("manual", manual), ("automatic", automatic)):
        for raw_key in sorted(collection, key=lambda value: normalize_language_code(str(value))):
            entries = collection.get(raw_key) or []
            if not _pick_json3(entries):
                continue
            first = _pick_json3(entries) or {}
            result.append(
                (
                    normalize_language_code(str(raw_key)),
                    normalize_text(first.get("name") or raw_key),
                    "вручную" if kind == "manual" else "авто",
                )
            )
    return result


def clean_caption_text(raw: str) -> str:
    text = html.unescape(raw)
    text = SOUND_CUE_RE.sub(" ", text)
    return normalize_text(text)


def parse_json3(payload: Any) -> list[Cue]:
    """Разбирает формат YouTube timedtext json3 в последовательность реплик.

    YouTube для автоматических субтитров присылает отдельные события для
    каждой новой реплики и события-переносы строки (aAppend). Пустые события
    пропускаются, поэтому один и тот же текст не повторяется.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise TypeError("Некорректный JSON3: отсутствует список events")

    cues: list[Cue] = []
    for event in payload["events"]:
        if not isinstance(event, dict):
            continue
        segments = event.get("segs")
        if not isinstance(segments, list):
            continue

        raw_text = "".join(
            str(segment.get("utf8", ""))
            for segment in segments
            if isinstance(segment, dict)
        )
        text = clean_caption_text(raw_text)
        if not text:
            continue

        try:
            start_ms = max(0, int(event.get("tStartMs") or 0))
            duration_ms = max(0, int(event.get("dDurationMs") or 0))
        except (TypeError, ValueError):
            continue

        cues.append(
            Cue(
                start_ms=start_ms,
                end_ms=start_ms + duration_ms if duration_ms else None,
                text=text,
            )
        )
    return cues


def finalize_cues(cues: Iterable[Cue], duration_ms: int | None = None) -> list[Cue]:
    """Сортирует реплики и убирает перекрытия таймкодов.

    В json3 длительность показа реплики часто больше интервала до следующей:
    текст «прокручивается» поверх следующего. Для SRT каждая реплика должна
    заканчиваться не позже начала следующей.
    """
    ordered = sorted(
        (
            Cue(cue.start_ms, cue.end_ms, cue.text.strip())
            for cue in cues
            if cue.text.strip() and cue.start_ms >= 0
        ),
        key=lambda cue: cue.start_ms,
    )

    unique: list[Cue] = []
    for cue in ordered:
        if unique and cue.start_ms == unique[-1].start_ms:
            if cue.text == unique[-1].text:
                continue
            # Очень редкий случай: две разные реплики с одним стартом.
            unique[-1].text = f"{unique[-1].text} {cue.text}".strip()
            if cue.end_ms is not None:
                previous_end = unique[-1].end_ms or 0
                unique[-1].end_ms = max(previous_end, cue.end_ms)
            continue
        if unique and cue.text == unique[-1].text:
            continue
        unique.append(cue)

    result: list[Cue] = []
    for index, cue in enumerate(unique):
        start_ms = cue.start_ms
        if duration_ms is not None and start_ms >= duration_ms:
            continue

        next_start = unique[index + 1].start_ms if index + 1 < len(unique) else None
        natural_end = cue.end_ms if cue.end_ms and cue.end_ms > start_ms else None
        wanted_end = natural_end if natural_end is not None else (
            next_start if next_start is not None else start_ms + 2_000
        )

        limits = [wanted_end]
        if next_start is not None:
            limits.append(next_start)
        if duration_ms is not None:
            limits.append(duration_ms)
        end_ms = min(limits)

        if end_ms <= start_ms:
            fallback_limit = next_start if next_start is not None else duration_ms
            end_ms = fallback_limit if fallback_limit is not None else start_ms + 1_000
        if end_ms <= start_ms:
            continue

        result.append(Cue(start_ms, end_ms, cue.text))
    return result


def _infer_duration_ms(info: dict[str, Any], cues: Sequence[Cue]) -> int | None:
    raw_duration = info.get("duration")
    if raw_duration is not None:
        try:
            return max(0, round(float(raw_duration) * 1000))
        except (TypeError, ValueError):
            pass
    ends = [cue.end_ms for cue in cues if cue.end_ms and cue.end_ms > cue.start_ms]
    return max(ends) if ends else None


def _srt_timestamp(milliseconds: int) -> str:
    hours, milliseconds = divmod(max(0, milliseconds), 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    seconds, milliseconds = divmod(milliseconds, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def cues_to_srt(cues: Sequence[Cue], line_width: int = 42) -> str:
    blocks: list[str] = []
    for number, cue in enumerate(cues, 1):
        if cue.end_ms is None:
            raise ValueError("Перед созданием SRT таймкоды должны быть финализированы")
        lines = textwrap.wrap(
            cue.text,
            width=line_width,
            break_long_words=False,
            break_on_hyphens=False,
        ) or [cue.text]
        blocks.append(
            f"{number}\n"
            f"{_srt_timestamp(cue.start_ms)} --> {_srt_timestamp(cue.end_ms)}\n"
            f"{chr(10).join(lines)}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def build_paragraphs(
    cues: Sequence[Cue],
    target_chars: int = 650,
    max_chars: int = 1_800,
) -> list[str]:
    """Собирает короткие реплики в абзацы, не разрывая слова."""
    paragraphs: list[str] = []
    buffer: list[str] = []
    buffer_len = 0

    for index, cue in enumerate(cues):
        buffer.append(cue.text)
        buffer_len += len(cue.text) + 1

        next_cue = cues[index + 1] if index + 1 < len(cues) else None
        gap_ms = (next_cue.start_ms - cue.start_ms) if next_cue is not None else 10**12
        ends_sentence = bool(SENTENCE_END_RE.search(cue.text))
        next_is_lowercase = bool(next_cue and next_cue.text[:1].islower())

        should_break = (
            next_cue is None
            or buffer_len >= max_chars
            or (
                ends_sentence
                and not next_is_lowercase
                and (buffer_len >= target_chars or gap_ms >= 6_500)
            )
        )
        if should_break:
            paragraphs.append(" ".join(buffer))
            buffer = []
            buffer_len = 0

    if buffer:
        paragraphs.append(" ".join(buffer))

    # Одиночные обрывки вроде «Так что» лучше присоединить к соседнему абзацу.
    merged: list[str] = []
    for paragraph in paragraphs:
        if merged and len(paragraph) < 180:
            merged[-1] = f"{merged[-1]} {paragraph}"
        else:
            merged.append(paragraph)
    return merged


def _format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    total = max(0, round(float(seconds)))
    hours, remainder = divmod(total, 3_600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _format_upload_date(raw_date: Any) -> str:
    value = str(raw_date or "").strip()
    if re.fullmatch(r"\d{8}", value):
        return f"{value[6:8]}.{value[4:6]}.{value[:4]}"
    return value or "—"


def _source_url(info: dict[str, Any]) -> str:
    video_id = str(info.get("id") or "").strip()
    if video_id:
        return f"https://www.youtube.com/watch?v={video_id}"
    return str(info.get("webpage_url") or info.get("original_url") or "")


def render_plain_text(
    info: dict[str, Any],
    track: CaptionTrack,
    cues: Sequence[Cue],
    duration_ms: int | None,
) -> str:
    title = normalize_text(info.get("title")) or "Без названия"
    uploader = normalize_text(info.get("uploader") or info.get("channel")) or "—"
    published = _format_upload_date(info.get("upload_date"))
    kind = "автоматическая расшифровка YouTube" if track.kind == "automatic" else "субтитры YouTube"
    duration = _format_duration(duration_ms / 1000 if duration_ms is not None else info.get("duration"))
    header = (
        f"{title}\n"
        f"Автор: {uploader}\n"
        f"Источник: {_source_url(info)}\n"
        f"Опубликовано: {published} · Длительность: {duration}\n"
        f"Дорожка: {track.name} [{track.language_code}, {kind}]\n"
        "Примечание: текст приведён без ручной корректуры.\n"
    )
    paragraphs = build_paragraphs(cues)
    return header + "\n" + "\n\n".join(paragraphs) + "\n"


def safe_filename_part(value: Any, limit: int = 110) -> str:
    """Убирает символы, недопустимые в именах файлов большинства ОС."""
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(value or ""))
    text = re.sub(r"\s+", " ", text).strip(" .")
    if len(text) > limit:
        text = text[:limit].rstrip(" .")
    return text or "video"


def output_paths(
    output_dir: Path,
    info: dict[str, Any],
    track: CaptionTrack,
) -> tuple[Path, Path]:
    title = safe_filename_part(info.get("title"))
    video_id = safe_filename_part(info.get("id") or "video", limit=40)
    language = safe_filename_part(track.language_code, limit=30)
    base = f"{title} [{video_id}, {language}]"
    return (
        output_dir / f"{base} — расшифровка.txt",
        output_dir / f"{base} — субтитры.srt",
    )


def build_ydl_options(cookies: Path | None = None) -> dict[str, Any]:
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 3,
        "extractor_retries": 2,
    }
    if cookies is not None:
        options["cookiefile"] = str(cookies)
    return options


def _download_json3(ydl: Any, track: CaptionTrack, attempts: int = 3) -> Any:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            response = ydl.urlopen(track.url)
            try:
                raw = response.read()
            finally:
                response.close()
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8-sig")
            return json.loads(raw)
        except Exception as exc:  # noqa: BLE001 — сеть/подпись/временный ответ YouTube
            last_error = exc
            if attempt < attempts:
                time.sleep(1.5 * attempt)
    raise RuntimeError(f"Не удалось скачать дорожку {track.language_code}: {last_error}") from last_error


def _print_languages(info: dict[str, Any]) -> None:
    title = normalize_text(info.get("title")) or str(info.get("id") or "")
    print(f"  {title}")
    rows = available_languages(info)
    if not rows:
        print("  Субтитры и автоматические расшифровки отсутствуют.")
        return
    for code, name, kind in rows:
        print(f"  {code:<16} {name} [{kind}]")


def _process_input(ydl: Any, value: str, args: argparse.Namespace) -> None:
    info = ydl.extract_info(normalize_video_input(value), download=False)
    if not isinstance(info, dict):
        raise TypeError("yt-dlp не вернул метаданные видео")
    if info.get("_type") in {"playlist", "multi_video"}:
        raise RuntimeError(
            "Это плейлист. Передайте ссылки на отдельные видео "
            "или используйте --batch-file."
        )

    if args.list_languages:
        _print_languages(info)
        return

    requested = parse_requested_languages(args.language)
    track = choose_caption(info, requested)
    if track is None:
        available = ", ".join(sorted({code for code, _, _ in available_languages(info)}))
        wanted = ", ".join(requested)
        raise RuntimeError(
            f"Не найдена подходящая дорожка для языка: {wanted}."
            + (f" Доступные: {available}." if available else " У видео нет субтитров.")
        )

    txt_path, srt_path = output_paths(args.output_dir, info, track)
    if not args.overwrite and txt_path.exists() and srt_path.exists():
        print("  Уже существует; пропускаю (используйте --overwrite для обновления).")
        print(f"  {txt_path}")
        print(f"  {srt_path}")
        return

    payload = _download_json3(ydl, track)
    raw_cues = parse_json3(payload)
    if not raw_cues:
        raise RuntimeError("Дорожка субтитров пуста или не содержит текста")

    duration_ms = _infer_duration_ms(info, raw_cues)
    cues = finalize_cues(raw_cues, duration_ms)
    if not cues:
        raise RuntimeError("После разбора субтитров не осталось реплик")

    plain_text = render_plain_text(info, track, cues, duration_ms)
    srt_text = cues_to_srt(cues)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    txt_path.write_text(plain_text, encoding="utf-8")
    srt_path.write_text(srt_text, encoding="utf-8")

    title = normalize_text(info.get("title")) or str(info.get("id") or "")
    print(f"  {title}")
    print(
        f"  Дорожка: {track.language_code} "
        f"({track.kind == 'automatic' and 'авто' or 'вручную'}), "
        f"{len(cues)} реплик"
    )
    print(f"  TXT: {txt_path}")
    print(f"  SRT: {srt_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Скачивает текстовую расшифровку и SRT-субтитры YouTube.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Примеры:\n"
            "  python youtube_transcript.py https://www.youtube.com/watch?v=...\n"
            "  python youtube_transcript.py -l ru,en -o transcripts URL1 URL2\n"
            "  python youtube_transcript.py --batch-file urls.txt\n"
            "  python youtube_transcript.py --list-languages URL\n"
        ),
    )
    parser.add_argument("urls", nargs="*", help="Ссылка на YouTube или 11-символьный ID видео")
    parser.add_argument(
        "-l",
        "--language",
        action="append",
        metavar="LANG",
        help=(
            "Язык дорожки: код (ru, en), список через запятую или original. "
            "Можно повторять; по умолчанию original."
        ),
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Каталог для файлов (по умолчанию: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--batch-file",
        type=Path,
        metavar="FILE",
        help="Файл со ссылками: по одной в строке; пустые строки и #-комментарии пропускаются",
    )
    parser.add_argument(
        "--list-languages",
        action="store_true",
        help="Показать доступные дорожки и выйти, ничего не скачивая",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Перезаписать уже существующие TXT и SRT",
    )
    parser.add_argument(
        "--cookies",
        type=Path,
        metavar="FILE",
        help="Cookies в формате Netscape для видео, требующих входа в аккаунт",
    )
    return parser


def collect_inputs(args: argparse.Namespace, parser: argparse.ArgumentParser) -> list[str]:
    values = list(args.urls or [])
    if args.batch_file is not None:
        try:
            lines = args.batch_file.read_text(encoding="utf-8-sig").splitlines()
        except OSError as exc:
            parser.error(f"Не удалось прочитать --batch-file: {exc}")
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                values.append(stripped)

    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = normalize_video_input(value)
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    if not result:
        parser.error("Укажите ссылку на видео, ID или --batch-file.")
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    inputs = collect_inputs(args, parser)

    if YoutubeDL is None:
        print(
            "Ошибка: не установлен yt-dlp. Выполните:\n"
            "  python3 -m pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 2
    if args.cookies is not None and not args.cookies.is_file():
        parser.error(f"Файл cookies не найден: {args.cookies}")

    failed = 0
    try:
        with YoutubeDL(build_ydl_options(args.cookies)) as ydl:
            for index, value in enumerate(inputs, 1):
                print(f"[{index}/{len(inputs)}] {value}", flush=True)
                try:
                    _process_input(ydl, value, args)
                except Exception as exc:  # noqa: BLE001 — ошибка одного URL не должна останавливать пакет
                    failed += 1
                    print(f"  Ошибка: {exc}", file=sys.stderr, flush=True)
    except KeyboardInterrupt:
        print("\nОстановлено пользователем.", file=sys.stderr)
        return 130

    if failed:
        print(f"Готово с ошибками: успешно {len(inputs) - failed}, с ошибкой {failed}.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
