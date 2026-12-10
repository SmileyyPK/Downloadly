"""Gdzie są ffmpeg (konwersja) i deno (silnik JavaScript, którego yt-dlp potrzebuje do YouTube).

W wersji do pobrania oba programy leżą w paczce, w folderze `tools/` (dodaje je packaging/build.py).
Przy uruchomieniu ze źródeł pochodzą z pakietów pip `imageio-ffmpeg` i `deno`,
a gdy ich brak, z PATH.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

EXE = ".exe" if sys.platform == "win32" else ""


def bundled_dir() -> Optional[Path]:
    base = getattr(sys, "_MEIPASS", None)
    return Path(base) / "tools" if base else None


def _bundled(name: str) -> Optional[str]:
    folder = bundled_dir()
    if folder and (folder / f"{name}{EXE}").is_file():
        return str(folder / f"{name}{EXE}")
    return None


def ffmpeg_path() -> Optional[str]:
    found = _bundled("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def deno_path() -> Optional[str]:
    found = _bundled("deno")
    if found:
        return found
    try:
        import deno

        path = deno.find_deno_bin()
        if path and Path(path).is_file():
            return str(path)
    except Exception:
        pass
    return shutil.which("deno")


def version(path: Optional[str]) -> Optional[str]:
    """Pierwsza linia `--version`/`-version` albo None, gdy program nie działa."""
    if not path:
        return None
    flag = "-version" if Path(path).name.lower().startswith("ffmpeg") else "--version"
    kwargs = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    try:
        out = subprocess.run([path, flag], capture_output=True, text=True, timeout=30, **kwargs)
    except (OSError, subprocess.SubprocessError):
        return None
    line = (out.stdout or out.stderr).strip().splitlines()
    return line[0] if out.returncode == 0 and line else None


def ydl_tool_options() -> dict:
    """Część opcji yt-dlp, która wskazuje ffmpeg i deno."""
    options: dict = {}
    ffmpeg = ffmpeg_path()
    if ffmpeg:
        options["ffmpeg_location"] = ffmpeg
    deno = deno_path()
    options["js_runtimes"] = {"deno": {"path": deno} if deno else {}}
    return options
