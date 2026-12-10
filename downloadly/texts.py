"""Teksty pokazywane w oknie: rozmiary, czasy, skracanie, zrozumiałe komunikaty błędów."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional


def human_size(size: Optional[float]) -> str:
    if size is None or size < 0:
        return "?"
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1000 or unit == "GB":
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}".replace(".", ",")
        size /= 1000
    return "?"  # pragma: no cover


def human_speed(speed: Optional[float]) -> str:
    return f"{human_size(speed)}/s" if speed else ""


def human_time(seconds: Optional[float]) -> str:
    """3:07, 1:02:03; pusty tekst, gdy nie wiadomo."""
    if seconds is None or seconds < 0:
        return ""
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def shorten(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: max(1, limit - 1)].rstrip() + "…"


def display_path(path: Path) -> str:
    """Ścieżka z ~ zamiast folderu domowego."""
    try:
        return "~/" + str(path.relative_to(Path.home())).replace("\\", "/") if path != Path.home() else "~"
    except ValueError:
        return str(path)


def films(count: int) -> str:
    """1 film, 2 filmy, 5 filmów, 22 filmy."""
    if count == 1:
        return "1 film"
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return f"{count} filmy"
    return f"{count} filmów"


_ANSI = re.compile(r"\x1b\[[0-9;]*m")

# (fragment komunikatu yt-dlp, wyjaśnienie po polsku); pierwsze dopasowanie wygrywa
_ERRORS = (
    ("private video", "To film prywatny. Może go obejrzeć tylko właściciel i osoby, którym go udostępnił."),
    ("members-only", "Film tylko dla członków kanału."),
    ("join this channel", "Film tylko dla członków kanału."),
    ("confirm your age", "Film z ograniczeniem wiekowym: YouTube wymaga zalogowania, więc nie da się go pobrać."),
    ("age-restricted", "Film z ograniczeniem wiekowym: YouTube wymaga zalogowania, więc nie da się go pobrać."),
    ("not a bot", "YouTube chwilowo blokuje pobieranie z tej sieci. Spróbuj za kilka minut albo z innej sieci."),
    ("http error 429", "YouTube chwilowo blokuje pobieranie z tej sieci (za dużo zapytań). Spróbuj za kilka minut."),
    ("not available in your country", "Film jest niedostępny w Twoim kraju."),
    ("blocked it in your country", "Film jest niedostępny w Twoim kraju."),
    ("premieres in", "To premiera, która jeszcze się nie zaczęła."),
    ("this live event will begin", "Transmisja jeszcze się nie zaczęła."),
    ("is live", "Trwającej transmisji na żywo nie da się pobrać. Spróbuj po jej zakończeniu."),
    ("removed", "Film został usunięty."),
    ("video unavailable", "Film jest niedostępny (usunięty, prywatny albo zablokowany)."),
    ("this video is unavailable", "Film jest niedostępny (usunięty, prywatny albo zablokowany)."),
    ("playlist does not exist", "Playlista nie istnieje albo jest prywatna."),
    ("incomplete youtube id", "Link jest niepełny. Skopiuj go jeszcze raz."),
    ("ffmpeg", "Nie udało się przekonwertować pliku (ffmpeg)."),
    ("no space left", "Brak miejsca na dysku."),
    ("permission denied", "Brak uprawnień do zapisu w wybranym folderze."),
    ("read-only file system", "Brak uprawnień do zapisu w wybranym folderze."),
    ("getaddrinfo", "Brak połączenia z internetem."),
    ("name or service not known", "Brak połączenia z internetem."),
    ("nodename nor servname", "Brak połączenia z internetem."),
    ("network is unreachable", "Brak połączenia z internetem."),
    ("timed out", "Połączenie trwało za długo. Sprawdź internet i spróbuj ponownie."),
    ("requested format is not available", "Ten film nie ma formatu, o który prosisz. Wybierz inną jakość."),
    ("sign in", "YouTube wymaga zalogowania, żeby pobrać ten film."),
)


def friendly_error(message: str) -> str:
    """Zamienia komunikat yt-dlp na zdanie zrozumiałe dla człowieka."""
    clean = _ANSI.sub("", message or "").strip()
    low = clean.lower()
    for needle, text in _ERRORS:
        if needle in low:
            return text
    clean = re.sub(r"^(ERROR:\s*)?(\[[^\]]+\]\s*)?([\w-]{11}:\s*)?", "", clean)
    return shorten(clean or "Nieznany błąd.", 160)


_TIME = re.compile(r"^(?:(\d+):)?(?:(\d+):)?(\d+(?:[.,]\d+)?)$")


def parse_time(text: str) -> Optional[float]:
    """„1:30” → 90, „1:02:03” → 3723, „45” → 45; None, gdy tekst nie jest czasem.

    Minuty i sekundy po dwukropku muszą być mniejsze niż 60 (oprócz pierwszej liczby).
    """
    text = (text or "").strip().replace(" ", "")
    match = _TIME.match(text)
    if not match:
        return None
    first, second, last = match.groups()
    seconds = float(last.replace(",", "."))
    parts = [int(p) for p in (first, second) if p is not None]
    if parts and seconds >= 60:
        return None
    if len(parts) == 2 and parts[1] >= 60:
        return None
    total = seconds
    for multiplier, value in zip((60, 3600), reversed(parts)):
        total += value * multiplier
    return total


def clip_label(start: float, end: Optional[float]) -> str:
    """Dopisek do nazwy pliku z fragmentem, np. „0.30-1.15” (bez dwukropków: Windows ich nie lubi)."""
    def short(value: float) -> str:
        return human_time(value).replace(":", ".")

    return f"{short(start)}-{short(end) if end is not None else 'koniec'}"


def check_clip(start_text: str, end_text: str, duration: Optional[float]) -> tuple[Optional[tuple], str]:
    """Sprawdza pola „od” i „do”. Zwraca ((start, end), "") albo (None, opis błędu).

    Puste „od” to początek filmu, puste „do” to jego koniec (end = None).
    """
    start = parse_time(start_text) if (start_text or "").strip() else 0.0
    end = parse_time(end_text) if (end_text or "").strip() else None
    if start is None:
        return None, "Początek wpisz jako m:ss, np. 1:30."
    if (end_text or "").strip() and end is None:
        return None, "Koniec wpisz jako m:ss, np. 2:45."
    if end is not None and end <= start:
        return None, "Koniec musi być później niż początek."
    if duration and start >= duration:
        return None, f"Film trwa {human_time(duration)}, początek jest za daleko."
    if duration and end is not None and end > duration + 1:
        return None, f"Film trwa {human_time(duration)}, koniec jest za daleko."
    if start == 0 and end is None:
        return None, "Wpisz początek albo koniec fragmentu."
    return (start, end), ""


def human_views(views: Optional[int]) -> str:
    """300 wyświetleń, 12 tys. wyświetleń, 1,2 mln wyświetleń, 3,4 mld wyświetleń."""
    if views is None or views < 0:
        return ""
    for limit, unit in ((1_000_000_000, "mld"), (1_000_000, "mln"), (1_000, "tys.")):
        if views >= limit:
            value = views / limit
            number = f"{value:.1f}".replace(".", ",").replace(",0", "") if value < 10 else str(int(value))
            return f"{number} {unit} wyświetleń"
    if views == 1:
        return "1 wyświetlenie"
    if views % 10 in (2, 3, 4) and views % 100 not in (12, 13, 14):
        return f"{views} wyświetlenia"
    return f"{views} wyświetleń"


def subtitle_langs(files: list) -> list[str]:
    """[„Film.en.srt”, „Film.pl.srt”] → ["EN", "PL"]."""
    return [Path(Path(f).stem).suffix.lstrip(".").upper() for f in files if Path(Path(f).stem).suffix]
