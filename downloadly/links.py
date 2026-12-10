"""Rozpoznawanie linków do YouTube.

`parse()` dostaje to, co wkleił użytkownik (czasem z tekstem dookoła), i zwraca porządny link
albo None. Nie łączy się z internetem.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import parse_qs, urlencode, urlparse

_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be",
          "www.youtube-nocookie.com", "youtube-nocookie.com"}
_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_LIST_ID = re.compile(r"^[A-Za-z0-9_-]{10,64}$")
# Pierwszy kawałek tekstu, który wygląda na adres (z protokołem albo bez).
_CANDIDATE = re.compile(r"(?<![\w.-])(?:https?://)?(?:[\w-]+\.)*(?:youtube(?:-nocookie)?\.com|youtu\.be)/\S*", re.I)


@dataclass(frozen=True)
class Link:
    url: str                    # link, który dostaje yt-dlp
    video_id: Optional[str]     # None dla samej playlisty
    playlist_id: Optional[str]  # None, gdy link nie wskazuje playlisty

    @property
    def is_playlist_only(self) -> bool:
        return self.video_id is None and self.playlist_id is not None

    @property
    def thumbnail(self) -> Optional[str]:
        return f"https://i.ytimg.com/vi/{self.video_id}/mqdefault.jpg" if self.video_id else None

    def with_playlist(self, whole: bool) -> str:
        """Link do całej playlisty albo tylko do jednego filmu."""
        if whole and self.playlist_id:
            return "https://www.youtube.com/playlist?" + urlencode({"list": self.playlist_id})
        if self.video_id:
            return "https://www.youtube.com/watch?" + urlencode({"v": self.video_id})
        return self.url


def parse(text: str) -> Optional[Link]:
    """Zwraca link do filmu/playlisty z YouTube albo None, gdy w tekście go nie ma."""
    match = _CANDIDATE.search((text or "").strip())
    if not match:
        return None
    raw = match.group(0).rstrip(").,;'\"")
    if not raw.lower().startswith(("http://", "https://")):
        raw = "https://" + raw
    parts = urlparse(raw)
    host = (parts.hostname or "").lower()
    if host not in _HOSTS:
        return None
    query = parse_qs(parts.query)
    segments = [s for s in parts.path.split("/") if s]

    video_id = None
    if host == "youtu.be":
        video_id = segments[0] if segments else None
    elif segments[:1] == ["watch"]:
        video_id = (query.get("v") or [None])[0]
    elif len(segments) >= 2 and segments[0] in ("shorts", "live", "embed", "v", "e"):
        video_id = segments[1]
    if video_id is not None and not _VIDEO_ID.match(video_id):
        return None

    playlist_id = (query.get("list") or [None])[0]
    if playlist_id is not None and not _LIST_ID.match(playlist_id):
        playlist_id = None
    # Listy „Mix”/„Radio” (RD…) są nieskończone i tworzone dla każdego inaczej.
    if playlist_id and playlist_id.startswith("RD"):
        playlist_id = None

    if video_id is None and playlist_id is None:
        return None
    link = Link(url="", video_id=video_id, playlist_id=playlist_id)
    return Link(url=link.with_playlist(video_id is None), video_id=video_id, playlist_id=playlist_id)
