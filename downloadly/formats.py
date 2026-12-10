"""Formaty do wyboru i opcje dla yt-dlp, które z nich wynikają.

Opcje są takie same, jakie zbudowałby sam yt-dlp z poleceń w terminalu, np.
`-x --audio-format mp3 --audio-quality 192K --embed-metadata --embed-thumbnail --convert-thumbnails jpg`.
Fragment to `--download-sections "*0:30-1:15"`, napisy to `--write-subs --write-auto-subs --convert-subs srt`,
a wyrównanie głośności to filtr ffmpeg `loudnorm` przy konwersji dźwięku.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

from .texts import clip_label


@dataclass(frozen=True)
class Quality:
    key: str
    label: str


@dataclass(frozen=True)
class Format:
    key: str              # mp3, mp4, ogg, wav (także rozszerzenie pliku)
    label: str
    audio: bool
    codec: str            # dla yt-dlp (FFmpegExtractAudio) albo kontener wideo
    qualities: tuple[Quality, ...]
    default_quality: str
    tags: bool            # czy da się dodać okładkę i tagi
    hint: str


FORMATS: dict[str, Format] = {
    "mp3": Format("mp3", "MP3", True, "mp3",
                  (Quality("320", "320"), Quality("256", "256"), Quality("192", "192"), Quality("128", "128")),
                  "192", True, "Muzyka do każdego odtwarzacza. Liczba to kb/s: im więcej, tym lepszy dźwięk."),
    "mp4": Format("mp4", "MP4", False, "mp4",
                  (Quality("best", "Max"), Quality("1080", "1080p"), Quality("720", "720p"),
                   Quality("480", "480p"), Quality("360", "360p")),
                  "1080", True, "Film z dźwiękiem. Wysokość obrazu to górna granica, niżej idzie, gdy wyższej nie ma."),
    "ogg": Format("ogg", "OGG", True, "vorbis",
                  (Quality("256", "256"), Quality("192", "192"), Quality("128", "128")),
                  "192", True, "Otwarty format Vorbis (gry, Linux, Firefox). Liczba to kb/s."),
    "wav": Format("wav", "WAV", True, "wav", (), "", False,
                  "Dźwięk bez kompresji do montażu i DAW. Około 10 MB na minutę."),
}
FORMAT_KEYS = tuple(FORMATS)


def quality_or_default(fmt: str, quality: Optional[str]) -> str:
    """Jakość z ustawień, jeśli pasuje do formatu, a jeśli nie, domyślna."""
    spec = FORMATS[fmt]
    keys = [q.key for q in spec.qualities]
    return quality if quality in keys else spec.default_quality


# Głośność jak w serwisach streamingowych: -14 LUFS, szczyty do -1,5 dBTP.
LOUDNORM = "loudnorm=I=-14:TP=-1.5:LRA=11"
# Jednoprzebiegowy loudnorm oddaje dźwięk w 192 kHz, więc wracamy do zwykłych 48 kHz.
LOUDNORM_ARGS = ["-af", LOUDNORM, "-ar", "48000"]
SUBTITLE_LANGS = ("pl", "en")


def subtitle_patterns(langs: Sequence[str]) -> list[str]:
    """„en” → wzór na en, en-US, en-GB, es-419…

    Bez „en-orig” i bez automatycznych tłumaczeń, które yt-dlp nazywa „pl-en” (polski z angielskiego):
    YouTube szybko blokuje ich pobieranie (HTTP 429), a są słabej jakości.
    """
    # yt-dlp dopasowuje bez rozróżniania wielkości liter, więc region (wielkie litery) wymuszamy flagą (?-i:…)
    return [rf"{lang}(-(?-i:[A-Z]{{2}})|-[0-9]{{3}})?" for lang in langs]


class ClipRange:
    """`download_ranges` dla yt-dlp: jeden fragment od `start` do `end` (None = do końca)."""

    def __init__(self, start: float, end: Optional[float]) -> None:
        self.start, self.end = start, end

    def __call__(self, info_dict: dict, ydl: object):
        section = {"start_time": self.start}
        if self.end is not None:
            section["end_time"] = self.end
        yield section

    def __eq__(self, other: object) -> bool:
        return isinstance(other, ClipRange) and (self.start, self.end) == (other.start, other.end)

    def __repr__(self) -> str:
        return f"ClipRange({self.start!r}, {self.end!r})"


def output_template(playlist: bool, clip: Optional[tuple] = None) -> str:
    if playlist:
        return "%(playlist_title|Playlista)s/%(playlist_index|0)02d. %(title)s.%(ext)s"
    if clip:
        return f"%(title)s ({clip_label(*clip)}).%(ext)s"
    return "%(title)s.%(ext)s"


def build_options(fmt: str, quality: Optional[str], folder: Path, *, playlist: bool = False,
                  compatible: bool = True, tags: bool = True, clip: Optional[tuple] = None,
                  subtitles: bool = False, sub_langs: Sequence[str] = SUBTITLE_LANGS,
                  loudnorm: bool = False) -> dict:
    """Słownik opcji dla `yt_dlp.YoutubeDL` (bez haków postępu, ffmpeg i deno).

    clip: (start, koniec albo None) w sekundach, tylko dla pojedynczego filmu.
    subtitles: napisy .srt obok pliku (tylko MP4). loudnorm: wyrównanie głośności (tylko dźwięk).
    """
    spec = FORMATS[fmt]
    quality = quality_or_default(fmt, quality)
    tags = tags and spec.tags
    clip = None if playlist else clip

    options: dict = {
        "paths": {"home": str(folder)},
        # Pusty szablon pl_thumbnail: bez osobnego pliku z okładką całej playlisty.
        "outtmpl": {"default": output_template(playlist, clip), "pl_thumbnail": ""},
        "noplaylist": not playlist,
        "ignoreerrors": "only_download" if playlist else False,  # zepsuty film nie zatrzymuje playlisty
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "windowsfilenames": True,
        "trim_file_name": 150,
        "overwrites": False,
        "continuedl": True,
        "retries": 5,
        "fragment_retries": 5,
        "final_ext": spec.key,
        "format_sort": [],
        "postprocessors": [],
    }
    pps = options["postprocessors"]
    if tags:
        options["writethumbnail"] = True
        pps.append({"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"})

    if clip:
        options["download_ranges"] = ClipRange(*clip)
        # Cięcie dokładnie w podanym miejscu (krótkie przekodowanie). Bez tego ffmpeg zaczyna od najbliższej
        # klatki kluczowej, a w dźwięku z YouTube (WebM) potrafi to być sam początek filmu.
        options["force_keyframes_at_cuts"] = True
        if spec.audio:
            # Plik pośredni kodujemy z zapasem, żeby późniejsza konwersja do MP3/OGG nie traciła jakości.
            options["external_downloader_args"] = {"ffmpeg_o": ["-b:a", "320k"]}

    if spec.audio:
        options["format"] = "bestaudio/best"
        extract = {"key": "FFmpegExtractAudio", "preferredcodec": spec.codec, "nopostoverwrites": False}
        if quality:
            extract["preferredquality"] = quality
        pps.append(extract)
        if loudnorm:
            options["postprocessor_args"] = {"extractaudio+ffmpeg_o": list(LOUDNORM_ARGS)}
    else:
        options["format"] = "bv*+ba/b"
        options["merge_output_format"] = "mp4"
        height = None if quality == "best" else quality
        sort = []
        if compatible:
            sort.append("vcodec:h264")  # H.264 + AAC otworzy każdy odtwarzacz, także starszy
        if height:
            sort.append(f"res:{height}")
        if compatible:
            sort.append("acodec:aac")
        options["format_sort"] = sort
        pps.append({"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"})
        if subtitles and sub_langs:
            # Najpierw napisy dodane przez autora, a gdy ich nie ma w danym języku, automatyczne.
            options.update({"writesubtitles": True, "writeautomaticsub": True,
                            "subtitleslangs": subtitle_patterns(sub_langs), "subtitlesformat": "srt/vtt/best"})
            pps.append({"key": "FFmpegSubtitlesConvertor", "format": "srt", "when": "before_dl"})

    if tags:
        pps.append({"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": True,
                    "add_infojson": "if_exists"})
        pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
    return options
