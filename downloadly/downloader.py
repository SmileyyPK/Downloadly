"""Pobieranie przez yt-dlp w wątku w tle.

Okno nie dotyka yt-dlp bezpośrednio. Wysyła zadania (`Job`) do `Downloader`, a ten zgłasza
zmiany przez funkcję `notify(job_id, zmiany)`. Okno odbiera je przez kolejkę, bo Tk działa
tylko w jednym wątku.
"""

from __future__ import annotations

import itertools
import queue
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from .formats import build_options
from .texts import friendly_error

# Stany zadania
QUEUED, DOWNLOADING, CONVERTING, DONE, ERROR, CANCELLED = (
    "queued", "downloading", "converting", "done", "error", "cancelled")
FINISHED_STATES = (DONE, ERROR, CANCELLED)

_ids = itertools.count(1)


@dataclass
class Job:
    url: str
    fmt: str
    quality: Optional[str]
    folder: Path
    playlist: bool = False
    compatible: bool = True
    tags: bool = True
    title: str = ""
    id: int = field(default_factory=lambda: next(_ids))
    state: str = QUEUED
    files: list = field(default_factory=list)
    error: str = ""
    cancel: threading.Event = field(default_factory=threading.Event, repr=False)


@dataclass
class VideoInfo:
    title: str
    channel: str = ""
    duration: Optional[float] = None
    thumbnail: Optional[bytes] = None
    is_playlist: bool = False
    count: int = 0


class Cancelled(Exception):
    pass


class _Logger:
    """yt-dlp pisze tu zamiast do terminala; zapamiętujemy tylko ostatni błąd."""

    def __init__(self) -> None:
        self.last_error = ""

    def debug(self, msg: str) -> None:
        pass

    info = debug

    def warning(self, msg: str) -> None:
        pass

    def error(self, msg: str) -> None:
        self.last_error = msg


def _ydl_class():
    import yt_dlp

    return yt_dlp.YoutubeDL


def _tool_options() -> dict:
    from .tools import ydl_tool_options

    return ydl_tool_options()


def fetch_info(url: str, playlist: bool, thumbnail_url: Optional[str] = None, *,
               ydl_class=None, tool_options: Optional[dict] = None) -> VideoInfo:
    """Tytuł, kanał, długość i miniatura (bez pobierania filmu). Rzuca RuntimeError z polskim opisem."""
    ydl_class = ydl_class or _ydl_class()
    logger = _Logger()
    options = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": not playlist,
               "extract_flat": "in_playlist", "logger": logger, "playlistend": 500,
               **(tool_options if tool_options is not None else _tool_options())}
    try:
        with ydl_class(options) as ydl:
            info = ydl.extract_info(url, download=False, process=True)
            if info is None:
                raise RuntimeError(logger.last_error or "Nie udało się odczytać filmu.")
            is_list = info.get("_type") == "playlist"
            entries = [e for e in (info.get("entries") or []) if e]
            result = VideoInfo(
                title=info.get("title") or url,
                channel=info.get("channel") or info.get("uploader") or "",
                duration=None if is_list else info.get("duration"),
                is_playlist=is_list,
                count=info.get("playlist_count") or len(entries) if is_list else 0,
            )
            if is_list and not thumbnail_url and entries:
                thumbs = entries[0].get("thumbnails") or []
                thumbnail_url = thumbs[-1]["url"] if thumbs else None
            if thumbnail_url:
                try:
                    result.thumbnail = ydl.urlopen(thumbnail_url).read()
                except Exception:
                    result.thumbnail = None
            return result
    except RuntimeError as exc:
        raise RuntimeError(friendly_error(str(exc))) from None
    except Exception as exc:  # DownloadError, ExtractorError, sieć…
        raise RuntimeError(friendly_error(str(exc) or logger.last_error)) from None


class Downloader:
    """Jeden wątek, który pobiera zadania po kolei."""

    def __init__(self, notify: Callable[[int, dict], None], *, ydl_class=None,
                 tool_options: Optional[dict] = None) -> None:
        self.notify = notify
        self._ydl_class = ydl_class
        self._tool_options = tool_options
        self._queue: "queue.Queue[Optional[Job]]" = queue.Queue()
        self._thread = threading.Thread(target=self._loop, name="downloadly-worker", daemon=True)
        self._thread.start()
        self.current: Optional[Job] = None

    # ---------- API dla okna ----------

    def add(self, job: Job) -> Job:
        self._queue.put(job)
        return job

    def stop(self) -> None:
        if self.current:
            self.current.cancel.set()
        self._queue.put(None)

    def join(self, timeout: Optional[float] = None) -> None:
        self._thread.join(timeout)

    # ---------- wątek ----------

    def _loop(self) -> None:
        while True:
            job = self._queue.get()
            if job is None:
                return
            if job.cancel.is_set():
                job.state = CANCELLED
                self.notify(job.id, {"state": CANCELLED})
                continue
            self.current = job
            try:
                self.run(job)
            finally:
                self.current = None

    def run(self, job: Job) -> None:
        """Pobiera jedno zadanie (w bieżącym wątku) i zgłasza postęp."""
        ydl_class = self._ydl_class or _ydl_class()
        tools = self._tool_options if self._tool_options is not None else _tool_options()
        logger = _Logger()
        seen: set[str] = set()     # pliki tymczasowe do sprzątnięcia po anulowaniu
        last = {"fraction": -1.0}

        def check_cancel() -> None:
            if job.cancel.is_set():
                raise Cancelled()

        def progress(d: dict) -> None:
            check_cancel()
            info = d.get("info_dict") or {}
            for key in ("tmpfilename", "filename"):
                if d.get(key):
                    seen.add(d[key])
            if not job.title and info.get("title"):
                job.title = info["title"]
                self.notify(job.id, {"title": job.title})
            if d.get("status") != "downloading":
                return
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            part = (d.get("downloaded_bytes") or 0) / total if total else 0.0
            # Film MP4 to zwykle dwa pliki (obraz i dźwięk), a playlista to wiele filmów.
            parts = info.get("requested_formats") or []
            if len(parts) > 1:
                ids = [p.get("format_id") for p in parts]
                index = ids.index(info.get("format_id")) if info.get("format_id") in ids else 0
                part = (index + part) / len(parts)
            item, count = info.get("playlist_index"), info.get("n_entries") or info.get("playlist_count")
            fraction = part
            if job.playlist and item and count:
                fraction = (item - 1 + part) / count
            fraction = max(0.0, min(1.0, fraction))
            if abs(fraction - last["fraction"]) < 0.004 and part < 1:
                return
            last["fraction"] = fraction
            self.notify(job.id, {"state": DOWNLOADING, "progress": fraction, "speed": d.get("speed"),
                                 "eta": d.get("eta"), "item": item if job.playlist else None,
                                 "count": count if job.playlist else None,
                                 "title": info.get("title") if job.playlist else None})

        def postprocess(d: dict) -> None:
            check_cancel()
            if d.get("status") == "started" and d.get("postprocessor") in (
                    "ExtractAudio", "Merger", "VideoRemuxer", "EmbedThumbnail", "Metadata"):
                self.notify(job.id, {"state": CONVERTING, "step": d.get("postprocessor")})

        def finished_file(path: str) -> None:
            job.files.append(Path(path))

        options = build_options(job.fmt, job.quality, job.folder, playlist=job.playlist,
                                compatible=job.compatible, tags=job.tags)
        options.update(tools)
        options.update({"logger": logger, "progress_hooks": [progress],
                        "postprocessor_hooks": [postprocess], "post_hooks": [finished_file]})

        job.state = DOWNLOADING
        self.notify(job.id, {"state": DOWNLOADING, "progress": 0.0})
        try:
            with ydl_class(options) as ydl:
                code = ydl.download([job.url])
            check_cancel()
            if job.files:
                job.state = DONE
                self.notify(job.id, {"state": DONE, "progress": 1.0, "files": list(job.files),
                                     "partial": bool(code)})
            else:
                raise RuntimeError(logger.last_error or "Nic nie zostało pobrane.")
        except Cancelled:
            self._finish_cancel(job, seen)
        except Exception as exc:
            if job.cancel.is_set():  # yt-dlp potrafi opakować nasz wyjątek we własny
                self._finish_cancel(job, seen)
                return
            job.state = ERROR
            job.error = friendly_error(str(exc) or logger.last_error)
            self.notify(job.id, {"state": ERROR, "error": job.error})

    def _finish_cancel(self, job: Job, seen: set[str]) -> None:
        finals = {str(p) for p in job.files}
        for name in seen - finals:
            path = Path(name)
            stem = Path(path.name.removesuffix(".part").removesuffix(".ytdl")).stem
            base = re.sub(r"\.f[\w-]+$", "", stem)  # „Film.f137.mp4.part” → „Film”
            leftovers = [path, Path(name + ".part"), Path(name + ".ytdl")]
            leftovers += [path.with_name(base + ext) for ext in (".jpg", ".webp", ".png")]  # miniatura
            for candidate in leftovers:
                try:
                    if candidate.is_file():
                        candidate.unlink()
                except OSError:
                    pass
        job.state = CANCELLED
        self.notify(job.id, {"state": CANCELLED})
