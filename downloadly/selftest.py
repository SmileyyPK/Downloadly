"""Test bez internetu: prawdziwy yt-dlp + ffmpeg na klipie z lokalnego serwera HTTP.

ffmpeg robi 2-sekundowy klip MP4 (obraz + dźwięk 440 Hz), mały serwer na 127.0.0.1 go
udostępnia, a `Downloader` pobiera go i konwertuje dokładnie tak jak film z YouTube.
Używają go testy (tests/test_downloader.py) i test spakowanej aplikacji (packaging/entry.py).
"""

from __future__ import annotations

import contextlib
import functools
import http.server
import subprocess
import sys
import threading
from pathlib import Path
from typing import Iterator

from .tools import ffmpeg_path


def make_clip(folder: Path, seconds: int = 2) -> Path:
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("brak ffmpeg")
    clip = folder / "klip.mp4"
    kwargs = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"testsrc=size=160x120:rate=15:duration={seconds}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
                    "-c:v", "mpeg4", "-c:a", "aac", "-shortest", str(clip)],
                   check=True, capture_output=True, timeout=120, **kwargs)
    return clip


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


@contextlib.contextmanager
def serve(folder: Path) -> Iterator[str]:
    """Serwer HTTP z plikami z `folder`; zwraca adres bazowy."""
    handler = functools.partial(_QuietHandler, directory=str(folder))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def run(folder: Path, fmt: str = "mp3") -> Path:
    """Pobiera klip jako `fmt` do `folder/out` i zwraca ścieżkę pliku. Rzuca błąd, gdy coś nie działa."""
    from .downloader import DONE, Downloader, Job

    source = folder / "src"
    out = folder / "out"
    source.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    make_clip(source)
    events: list = []
    downloader = Downloader(lambda job_id, change: events.append(change))
    try:
        with serve(source) as base:
            job = Job(url=f"{base}/klip.mp4", fmt=fmt, quality=None, folder=out, tags=False)
            downloader.run(job)
    finally:
        downloader.stop()
    if job.state != DONE or not job.files:
        raise RuntimeError(f"pobieranie {fmt} nie wyszło: {job.state} {job.error}")
    result = job.files[0]
    if result.suffix != f".{fmt}" or result.stat().st_size < 1000:
        raise RuntimeError(f"zły plik wynikowy: {result}")
    return result
