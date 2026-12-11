"""Teksty pokazywane w oknie: tłumaczenia (angielski domyślnie, polski do wyboru), rozmiary, czasy,
skracanie, zrozumiałe komunikaty błędów."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional


# ---------- język interfejsu ----------

LANGUAGES = {"en": "English", "pl": "Polski"}
DEFAULT_LANGUAGE = "en"  # bez zapisanego ustawienia: angielski (języka systemu nie wykrywamy)

# Wszystkie teksty interfejsu. Polskie są takie, jak były przed dodaniem angielskiego.
STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # okno główne
        "tagline": "MP3 · MP4 · OGG · WAV from YouTube",
        "language": "Language",
        "restart_to_apply": "Restart to apply",
        "update_new": "New version {version}",
        "update_get": "Download",
        "update_checking": "checking…",
        "update_available": "new version available",
        "update_latest": "you have the latest version",
        "tools_checking": "checking yt-dlp, ffmpeg and deno…",
        "tools_no_ffmpeg": "ffmpeg ✗ (no conversion)",
        "tools_no_deno": "deno ✗ (fewer formats)",
        "shortcuts": "↵ download / search  ·  {mod}1–4 format  ·  {mod}O folder",
        "section_link": "LINK OR SEARCH",
        "section_format": "FORMAT AND QUALITY",
        "section_folder": "SAVE TO",
        "section_queue": "DOWNLOADS",
        "entry_placeholder": "Paste a link or type what to search for…",
        "paste": "Paste",
        "whole_playlist": "Whole playlist",
        "clip_only": "Only a clip",
        "clip_from": "from",
        "clip_to": "to",
        "clip_end_word": "end",
        "opt_tags": "Cover art and tags",
        "opt_compat": "Compatible MP4 (H.264 + AAC)",
        "opt_subs": "Subtitles .srt ({langs})",
        "opt_loud": "Normalize volume",
        "download": "Download",
        "open": "Open",
        "change": "Change…",
        "choose_folder": "Where should downloads be saved?",
        "clear_finished": "Clear finished",
        "empty_queue": "Your downloads will appear here.",
        "empty_queue_hint": "You can add several links, they download one after another.",
        "cancel": "Cancel",
        # podgląd i wyszukiwanie
        "preview_empty": "Paste a link or type what to search for.",
        "preview_empty_hint": "youtube.com/watch?v=…  ·  youtu.be/…  ·  playlists  ·  “lofi hip hop”",
        "not_youtube": "This doesn't look like a YouTube link.",
        "not_youtube_hint": "Copy the video address from the browser's address bar or the Share button.",
        "search_prompt": "Search YouTube: “{query}”",
        "search_prompt_hint": "↵ or Download shows a list of results to pick from",
        "checking_link": "Checking link…",
        "playlist_meta": "Playlist · {count}",
        "searching": "Searching for “{query}”…",
        "searching_hint": "YouTube · top results",
        "searched_for": "Searched for: “{query}”",
        "no_results": "Nothing found.",
        "no_results_hint": "Try something other than “{query}”",
        "results_elsewhere": "Results for “{query}” are in a separate window.",
        "results_elsewhere_hint": "Pick a video and its preview will appear here",
        "need_link": "Paste a link or type what to search for first.",
        "need_link_hint": "Copy the address from your browser and click Paste.",
        "search_title": "{app} · search",
        "search_results": "Results for “{query}”",
        "search_help": "Click a video to pick it  ·  ↑↓ and ↵ on the keyboard  ·  Esc closes",
        # kolejka
        "job_queued": "Queued",
        "job_clip": "clip {start}–{end}",
        "job_item": "video {item}/{count}",
        "job_eta": "{time} left",
        "job_converting": "Converting…",
        "job_done": "Done",
        "job_partial": "some videos failed to download",
        "job_subtitles": "subtitles {langs}",
        "job_cancelled": "Cancelled",
        "job_cancelling": "Cancelling…",
        "show": "Show",
        "retry": "Retry",
        "step_ExtractAudio": "Converting to {fmt}…",
        "step_Merger": "Merging video and audio…",
        "step_VideoRemuxer": "Saving as MP4…",
        "step_Metadata": "Adding tags…",
        "step_EmbedThumbnail": "Adding cover art…",
        "step_Loudnorm": "Converting to {fmt} and normalizing volume…",
        "step_SubtitlesConvertor": "Converting subtitles to .srt…",
        "note_subs_unavailable": "subtitles unavailable",
        "note_no_subs": "no PL/EN subtitles",
        "quit_title": "Stop downloading?",
        "quit_text": "Queued and in progress: {count}. Unfinished files will be deleted.",
        "quit_confirm": "Stop and quit",
        # formaty
        "hint_mp3": "Music for any player. The number is kb/s: the higher, the better the sound.",
        "hint_mp4": "Video with sound. The picture height is an upper limit; it goes lower when a higher one isn't available.",
        "hint_ogg": "Open Vorbis format (games, Linux, Firefox). The number is kb/s.",
        "hint_wav": "Uncompressed audio for editing and DAWs. About 10 MB per minute.",
        "playlist_folder": "Playlist",
        # fragment
        "clip_bad_start": "Enter the start as m:ss, e.g. 1:30.",
        "clip_bad_end": "Enter the end as m:ss, e.g. 2:45.",
        "clip_end_before_start": "The end must be later than the start.",
        "clip_start_too_far": "The video is {duration} long, the start is too far.",
        "clip_end_too_far": "The video is {duration} long, the end is too far.",
        "clip_empty": "Enter the start or the end of the clip.",
        # błędy pobierania
        "err_private": "This is a private video. Only the owner and people they shared it with can watch it.",
        "err_members": "Members-only video.",
        "err_age": "Age-restricted video: YouTube requires signing in, so it can't be downloaded.",
        "err_bot": "YouTube is temporarily blocking downloads from this network. Try again in a few minutes or from another network.",
        "err_429": "YouTube is temporarily blocking downloads from this network (too many requests). Try again in a few minutes.",
        "err_country": "This video isn't available in your country.",
        "err_premiere": "This is a premiere that hasn't started yet.",
        "err_live_soon": "The live stream hasn't started yet.",
        "err_live": "A live stream in progress can't be downloaded. Try again after it ends.",
        "err_removed": "The video has been removed.",
        "err_unavailable": "The video is unavailable (removed, private or blocked).",
        "err_playlist": "The playlist doesn't exist or is private.",
        "err_incomplete": "The link is incomplete. Copy it again.",
        "err_ffmpeg": "Couldn't convert the file (ffmpeg).",
        "err_disk": "Not enough disk space.",
        "err_permission": "No permission to write to the chosen folder.",
        "err_offline": "No internet connection.",
        "err_timeout": "The connection took too long. Check your internet and try again.",
        "err_format": "This video doesn't have the format you asked for. Choose a different quality.",
        "err_sign_in": "YouTube requires signing in to download this video.",
        "err_unknown": "Unknown error.",
        "err_read": "Couldn't read the video.",
        "err_nothing": "Nothing was downloaded.",
        # aktualizacje
        "upd_no_release": "There are no releases on GitHub yet.",
        "upd_rate_limit": "GitHub is temporarily limiting requests. Try again later.",
        "upd_http": "GitHub responded with error {code}.",
        "upd_offline": "No connection to GitHub. Check your internet.",
        "upd_no_version": "GitHub returned a release without a version number.",
        "upd_failed": "Couldn't check for updates ({name}).",
    },
    "pl": {
        "tagline": "MP3 · MP4 · OGG · WAV z YouTube",
        "language": "Język",
        "restart_to_apply": "Uruchom ponownie, aby zastosować",
        "update_new": "Nowa wersja {version}",
        "update_get": "Pobierz",
        "update_checking": "sprawdzam…",
        "update_available": "jest nowa wersja",
        "update_latest": "masz najnowszą wersję",
        "tools_checking": "sprawdzam yt-dlp, ffmpeg i deno…",
        "tools_no_ffmpeg": "ffmpeg ✗ (brak konwersji)",
        "tools_no_deno": "deno ✗ (mniej formatów)",
        "shortcuts": "↵ pobierz / szukaj  ·  {mod}1–4 format  ·  {mod}O folder",
        "section_link": "LINK ALBO WYSZUKIWANIE",
        "section_format": "FORMAT I JAKOŚĆ",
        "section_folder": "ZAPISZ W",
        "section_queue": "POBIERANE",
        "entry_placeholder": "Wklej link albo wpisz, czego szukać…",
        "paste": "Wklej",
        "whole_playlist": "Cała playlista",
        "clip_only": "Tylko fragment",
        "clip_from": "od",
        "clip_to": "do",
        "clip_end_word": "koniec",
        "opt_tags": "Okładka i tagi",
        "opt_compat": "Zgodne MP4 (H.264 + AAC)",
        "opt_subs": "Napisy .srt ({langs})",
        "opt_loud": "Wyrównaj głośność",
        "download": "Pobierz",
        "open": "Otwórz",
        "change": "Zmień…",
        "choose_folder": "Gdzie zapisywać pobrane pliki?",
        "clear_finished": "Wyczyść gotowe",
        "empty_queue": "Tu pojawią się pobierane pliki.",
        "empty_queue_hint": "Możesz dodać kilka linków, pobiorą się po kolei.",
        "cancel": "Anuluj",
        "preview_empty": "Wklej link albo wpisz, czego szukać.",
        "preview_empty_hint": "youtube.com/watch?v=…  ·  youtu.be/…  ·  playlisty  ·  „lofi hip hop”",
        "not_youtube": "To nie wygląda na link do YouTube.",
        "not_youtube_hint": "Skopiuj adres filmu z paska przeglądarki albo przycisku Udostępnij.",
        "search_prompt": "Szukaj na YouTube: „{query}”",
        "search_prompt_hint": "↵ albo Pobierz pokaże listę wyników do wyboru",
        "checking_link": "Sprawdzam link…",
        "playlist_meta": "Playlista · {count}",
        "searching": "Szukam „{query}”…",
        "searching_hint": "YouTube · pierwsze wyniki",
        "searched_for": "Szukano: „{query}”",
        "no_results": "Nic nie znaleziono.",
        "no_results_hint": "Spróbuj inaczej niż „{query}”",
        "results_elsewhere": "Wyniki dla „{query}” są w osobnym oknie.",
        "results_elsewhere_hint": "Wybierz film, a pojawi się tu jego podgląd",
        "need_link": "Najpierw wklej link albo wpisz, czego szukać.",
        "need_link_hint": "Skopiuj adres z przeglądarki i kliknij Wklej.",
        "search_title": "{app} · szukaj",
        "search_results": "Wyniki dla „{query}”",
        "search_help": "Kliknij film, żeby go wybrać  ·  ↑↓ i ↵ z klawiatury  ·  Esc zamyka",
        "job_queued": "W kolejce",
        "job_clip": "fragment {start}–{end}",
        "job_item": "film {item}/{count}",
        "job_eta": "zostało {time}",
        "job_converting": "Konwersja…",
        "job_done": "Gotowe",
        "job_partial": "część filmów się nie pobrała",
        "job_subtitles": "napisy {langs}",
        "job_cancelled": "Anulowano",
        "job_cancelling": "Anulowanie…",
        "show": "Pokaż",
        "retry": "Ponów",
        "step_ExtractAudio": "Konwersja do {fmt}…",
        "step_Merger": "Łączenie obrazu i dźwięku…",
        "step_VideoRemuxer": "Zapisywanie jako MP4…",
        "step_Metadata": "Dopisywanie tagów…",
        "step_EmbedThumbnail": "Dodawanie okładki…",
        "step_Loudnorm": "Konwersja do {fmt} i wyrównanie głośności…",
        "step_SubtitlesConvertor": "Zamiana napisów na .srt…",
        "note_subs_unavailable": "napisy niedostępne",
        "note_no_subs": "brak napisów PL/EN",
        "quit_title": "Przerwać pobieranie?",
        "quit_text": "W kolejce i w trakcie: {count}. Niedokończone pliki zostaną usunięte.",
        "quit_confirm": "Przerwij i zamknij",
        "hint_mp3": "Muzyka do każdego odtwarzacza. Liczba to kb/s: im więcej, tym lepszy dźwięk.",
        "hint_mp4": "Film z dźwiękiem. Wysokość obrazu to górna granica, niżej idzie, gdy wyższej nie ma.",
        "hint_ogg": "Otwarty format Vorbis (gry, Linux, Firefox). Liczba to kb/s.",
        "hint_wav": "Dźwięk bez kompresji do montażu i DAW. Około 10 MB na minutę.",
        "playlist_folder": "Playlista",
        "clip_bad_start": "Początek wpisz jako m:ss, np. 1:30.",
        "clip_bad_end": "Koniec wpisz jako m:ss, np. 2:45.",
        "clip_end_before_start": "Koniec musi być później niż początek.",
        "clip_start_too_far": "Film trwa {duration}, początek jest za daleko.",
        "clip_end_too_far": "Film trwa {duration}, koniec jest za daleko.",
        "clip_empty": "Wpisz początek albo koniec fragmentu.",
        "err_private": "To film prywatny. Może go obejrzeć tylko właściciel i osoby, którym go udostępnił.",
        "err_members": "Film tylko dla członków kanału.",
        "err_age": "Film z ograniczeniem wiekowym: YouTube wymaga zalogowania, więc nie da się go pobrać.",
        "err_bot": "YouTube chwilowo blokuje pobieranie z tej sieci. Spróbuj za kilka minut albo z innej sieci.",
        "err_429": "YouTube chwilowo blokuje pobieranie z tej sieci (za dużo zapytań). Spróbuj za kilka minut.",
        "err_country": "Film jest niedostępny w Twoim kraju.",
        "err_premiere": "To premiera, która jeszcze się nie zaczęła.",
        "err_live_soon": "Transmisja jeszcze się nie zaczęła.",
        "err_live": "Trwającej transmisji na żywo nie da się pobrać. Spróbuj po jej zakończeniu.",
        "err_removed": "Film został usunięty.",
        "err_unavailable": "Film jest niedostępny (usunięty, prywatny albo zablokowany).",
        "err_playlist": "Playlista nie istnieje albo jest prywatna.",
        "err_incomplete": "Link jest niepełny. Skopiuj go jeszcze raz.",
        "err_ffmpeg": "Nie udało się przekonwertować pliku (ffmpeg).",
        "err_disk": "Brak miejsca na dysku.",
        "err_permission": "Brak uprawnień do zapisu w wybranym folderze.",
        "err_offline": "Brak połączenia z internetem.",
        "err_timeout": "Połączenie trwało za długo. Sprawdź internet i spróbuj ponownie.",
        "err_format": "Ten film nie ma formatu, o który prosisz. Wybierz inną jakość.",
        "err_sign_in": "YouTube wymaga zalogowania, żeby pobrać ten film.",
        "err_unknown": "Nieznany błąd.",
        "err_read": "Nie udało się odczytać filmu.",
        "err_nothing": "Nic nie zostało pobrane.",
        "upd_no_release": "Na GitHubie nie ma jeszcze żadnego wydania.",
        "upd_rate_limit": "GitHub chwilowo ograniczył liczbę zapytań. Spróbuj później.",
        "upd_http": "GitHub odpowiedział błędem {code}.",
        "upd_offline": "Brak połączenia z GitHubem. Sprawdź internet.",
        "upd_no_version": "GitHub zwrócił wydanie bez numeru wersji.",
        "upd_failed": "Nie udało się sprawdzić aktualizacji ({name}).",
    },
}

_language = DEFAULT_LANGUAGE


def set_language(code: Optional[str]) -> str:
    """Ustawia język tekstów ("en" albo "pl"); nieznany kod daje angielski. Zwraca ustawiony kod."""
    global _language
    _language = code if code in LANGUAGES else DEFAULT_LANGUAGE
    return _language


def get_language() -> str:
    return _language


def translate(language: str, key: str, **values) -> str:
    """Tekst w podanym języku (brakujący klucz: angielski)."""
    table = STRINGS.get(language) or STRINGS[DEFAULT_LANGUAGE]
    text = table.get(key, STRINGS[DEFAULT_LANGUAGE][key])
    return text.format(**values) if values else text


def t(key: str, **values) -> str:
    """Tekst w bieżącym języku, np. t("update_new", version="1.3.0")."""
    return translate(_language, key, **values)


def _decimal(text: str) -> str:
    """Przecinek dziesiętny po polsku, kropka po angielsku."""
    return text.replace(".", ",") if _language == "pl" else text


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
