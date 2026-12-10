"""Downloadly: filmy i muzyka z YouTube jako MP3, MP4, OGG albo WAV."""

try:  # plik dopisuje packaging/build.py na podstawie tagu wersji
    from ._build_version import VERSION as __version__
except ImportError:
    __version__ = "1.1.0"

APP_NAME = "Downloadly"
REPO = "Downloadly"  # github.com/SmileyyPK/<REPO>: stąd sprawdzanie aktualizacji
