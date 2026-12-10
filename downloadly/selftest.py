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


def make_clip(folder: Path, seconds: int = 4) -> Path:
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
    """Serwer plików z obsługą `Range`: ffmpeg przewija plik przy pobieraniu fragmentu."""

    def log_message(self, *args) -> None:
        pass

    def send_head(self):  # type: ignore[override]
        import os
        import re

        match = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        path = self.translate_path(self.path)
        if not match or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        start = int(match.group(1))
        end = min(int(match.group(2)) if match.group(2) else size - 1, size - 1)
        if start >= size:
            self.send_error(416)
            return None
        handle = open(path, "rb")
        handle.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        return _Limited(handle, end - start + 1)

    def end_headers(self) -> None:
        if not self.headers.get("Range"):
            self.send_header("Accept-Ranges", "bytes")
        super().end_headers()


class _Limited:
    """Plik, z którego `copyfile` przeczyta najwyżej `left` bajtów."""

    def __init__(self, handle, left: int) -> None:
        self.handle, self.left = handle, left

    def read(self, size: int = -1) -> bytes:
        if self.left <= 0:
            return b""
        size = self.left if size < 0 else min(size, self.left)
        data = self.handle.read(size)
        self.left -= len(data)
        return data

    def close(self) -> None:
        self.handle.close()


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


def duration(path: Path) -> float:
    """Długość pliku w sekundach (z komunikatów ffmpeg, bez ffprobe)."""
    import re

    kwargs = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    out = subprocess.run([ffmpeg_path() or "ffmpeg", "-hide_banner", "-i", str(path)], capture_output=True,
                         text=True, timeout=60, **kwargs)
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", out.stderr)
    if not match:
        raise RuntimeError(f"nie znam długości pliku {path}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def run(folder: Path, fmt: str = "mp3", **job_options) -> Path:
    """Pobiera klip jako `fmt` do `folder/out` i zwraca ścieżkę pliku. Rzuca błąd, gdy coś nie działa.

    job_options trafiają do `Job`, np. clip=(1, 3) albo loudnorm=True.
    """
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
            job = Job(url=f"{base}/klip.mp4", fmt=fmt, quality=None, folder=out, tags=False, **job_options)
            downloader.run(job)
    finally:
        downloader.stop()
    if job.state != DONE or not job.files:
        raise RuntimeError(f"pobieranie {fmt} nie wyszło: {job.state} {job.error}")
    result = job.files[0]
    if result.suffix != f".{fmt}" or result.stat().st_size < 1000:
        raise RuntimeError(f"zły plik wynikowy: {result}")
    return result
