"""Ustawienia w pliku JSON (folder, format, jakość, przełączniki, języki napisów, język okna).

macOS:   ~/Library/Application Support/Downloadly/settings.json
Windows: %APPDATA%\\Downloadly\\settings.json
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from . import APP_NAME
from .formats import FORMAT_KEYS, FORMATS, SUBTITLE_LANGS, quality_or_default
from .texts import DEFAULT_LANGUAGE, LANGUAGES


def config_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / APP_NAME


def default_folder() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.is_dir() else Path.home()


@dataclass
class Settings:
    folder: str = field(default_factory=lambda: str(default_folder()))
    format: str = "mp3"
    qualities: dict = field(default_factory=lambda: {k: f.default_quality for k, f in FORMATS.items()})
    compatible: bool = True   # MP4: H.264 + AAC
    tags: bool = True         # okładka i tagi
    subtitles: bool = False   # MP4: napisy .srt obok filmu
    sub_langs: list = field(default_factory=lambda: list(SUBTITLE_LANGS))  # kody języków, np. ["pl", "en"]
    loudnorm: bool = False    # MP3/OGG/WAV: wyrównanie głośności
    language: str = DEFAULT_LANGUAGE  # język okna: "en" albo "pl"

    def quality(self, fmt: str) -> str:
        return quality_or_default(fmt, self.qualities.get(fmt))

    def folder_path(self) -> Path:
        path = Path(self.folder).expanduser()
        return path if path.is_dir() else default_folder()

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = path or config_dir() / "settings.json"
        try:
            data = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        settings = cls()
        known = {f.name for f in fields(cls)}
        for key, value in data.items():
            if key in known and isinstance(value, type(getattr(settings, key))):
                setattr(settings, key, value)
        if settings.format not in FORMAT_KEYS:
            settings.format = "mp3"
        settings.qualities = {k: quality_or_default(k, settings.qualities.get(k)) for k in FORMAT_KEYS}
        langs = [str(x).strip().lower() for x in settings.sub_langs if isinstance(x, str) and x.strip()]
        settings.sub_langs = [x for x in langs if x.replace("-", "").isalpha()][:6] or list(SUBTITLE_LANGS)
        if settings.language not in LANGUAGES:
            settings.language = DEFAULT_LANGUAGE
        return settings

    def save(self, path: Path | None = None) -> None:
        path = path or config_dir() / "settings.json"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), "utf-8")
            tmp.replace(path)
        except OSError:
            pass  # brak zapisu ustawień nie może psuć pobierania
