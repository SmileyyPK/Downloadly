"""Formaty do wyboru i opcje dla yt-dlp, które z nich wynikają.

Opcje są takie same, jakie zbudowałby sam yt-dlp z poleceń w terminalu, np.
`-x --audio-format mp3 --audio-quality 192K --embed-metadata --embed-thumbnail --convert-thumbnails jpg`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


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


def output_template(playlist: bool) -> str:
    if playlist:
        return "%(playlist_title|Playlista)s/%(playlist_index|0)02d. %(title)s.%(ext)s"
    return "%(title)s.%(ext)s"


def build_options(fmt: str, quality: Optional[str], folder: Path, *, playlist: bool = False,
                  compatible: bool = True, tags: bool = True) -> dict:
    """Słownik opcji dla `yt_dlp.YoutubeDL` (bez haków postępu, ffmpeg i deno)."""
    spec = FORMATS[fmt]
    quality = quality_or_default(fmt, quality)
    tags = tags and spec.tags

    options: dict = {
        "paths": {"home": str(folder)},
        # Pusty szablon pl_thumbnail: bez osobnego pliku z okładką całej playlisty.
        "outtmpl": {"default": output_template(playlist), "pl_thumbnail": ""},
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

    if spec.audio:
        options["format"] = "bestaudio/best"
        extract = {"key": "FFmpegExtractAudio", "preferredcodec": spec.codec, "nopostoverwrites": False}
        if quality:
            extract["preferredquality"] = quality
        pps.append(extract)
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

    if tags:
        pps.append({"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": True,
                    "add_infojson": "if_exists"})
        pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
    return options
