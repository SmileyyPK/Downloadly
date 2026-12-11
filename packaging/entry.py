"""Punkt startowy wersji do pobrania (PyInstaller).

Dwuklik otwiera okno aplikacji. Z ustawioną zmienną SMOKE_TEST=1 program zamiast okna
sprawdza paczkę: moduły, czcionki, ikony, ffmpeg, deno i prawdziwą konwersję klipu bez internetu.
Z SMOKE_TEST_URL=<link do YouTube> dodatkowo pobiera ten film jako MP3 (test z internetem, ręczny).
"""
import os
import sys
import tempfile
import traceback
from pathlib import Path


def ensure_console() -> None:
    """Okienkowy .exe na Windowsie nie ma konsoli: podłącza tę, z której go uruchomiono."""
    if sys.platform != "win32" or sys.stdout is not None:
        return
    import ctypes

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    if not kernel32.AttachConsole(-1):  # -1 = ATTACH_PARENT_PROCESS
        kernel32.AllocConsole()
    sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
    sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)


def smoke_test() -> None:
    ensure_console()
    try:
        import tkinter

        import customtkinter
        import yt_dlp_ejs
        from yt_dlp.version import __version__ as ytdlp

        import certifi

        import downloadly.gui.app  # noqa: F401
        import downloadly.updates  # noqa: F401
        from downloadly import __version__, selftest, tools
        from downloadly.gui.style import ASSETS
        from downloadly.gui.tk_fonts import FONT_DIR, load_fonts

        if not Path(certifi.where()).is_file():
            raise SystemExit("Brak certyfikatów certifi (sprawdzanie aktualizacji)")
        fonts = sorted(FONT_DIR.glob("*.ttf"))
        missing = [name for name in ("icon-32.png", "icon-64.png", "icon.ico") if not (ASSETS / name).is_file()]
        if len(fonts) < 4 or missing:
            raise SystemExit(f"Brak plików w paczce: czcionki={len(fonts)}, ikony={missing}")
        ejs = Path(yt_dlp_ejs.__file__).parent
        if not any(ejs.rglob("*.js")):
            raise SystemExit(f"Brak skryptów yt-dlp-ejs w {ejs}")

        ffmpeg, deno = tools.ffmpeg_path(), tools.deno_path()
        bundled = tools.bundled_dir()
        for name, path in (("ffmpeg", ffmpeg), ("deno", deno)):
            if not path or not bundled or Path(path).parent != bundled:
                raise SystemExit(f"{name} nie pochodzi z paczki: {path}")
        print(f"Downloadly {__version__} · yt-dlp {ytdlp} · customtkinter {customtkinter.__version__}")
        print("Tcl/Tk", tkinter.Tcl().eval("info patchlevel"))
        print("ffmpeg:", tools.version(ffmpeg))
        print("deno:", tools.version(deno))
        print("czcionki:", ", ".join(f.name for f in fonts), "· zarejestrowane:", load_fonts())
        if not tools.version(ffmpeg) or not tools.version(deno):
            raise SystemExit("ffmpeg albo deno się nie uruchamia")

        with tempfile.TemporaryDirectory() as tmp:
            for fmt in ("mp3", "mp4"):
                result = selftest.run(Path(tmp) / fmt, fmt)
                print(f"konwersja {fmt}: {result.name} ({result.stat().st_size} B)")
            clip = selftest.run(Path(tmp) / "clip", "mp3", clip=(1, 3), loudnorm=True)
            length = selftest.duration(clip)
            if not 1.5 < length < 2.6:
                raise SystemExit(f"fragment ma {length:.2f} s zamiast 2 s")
            print(f"fragment + loudnorm: {clip.name} ({length:.2f} s)")
            url = os.environ.get("SMOKE_TEST_URL")
            if url:
                from downloadly.downloader import DONE, Downloader, Job

                downloader = Downloader(lambda *_: None)
                job = Job(url=url, fmt="mp3", quality="128", folder=Path(tmp))
                downloader.run(job)
                downloader.stop()
                if job.state != DONE:
                    raise SystemExit(f"YouTube: {job.state} {job.error}")
                print(f"YouTube: {job.files[0].name} ({job.files[0].stat().st_size} B)")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    sys.exit(0)


if os.environ.get("SMOKE_TEST"):
    smoke_test()

if "--version" in sys.argv[1:]:
    ensure_console()
    from downloadly import __version__

    print(f"Downloadly {__version__}")
    sys.exit(0)

from downloadly.__main__ import main  # noqa: E402  (--settings / --language od SmileyyHub)

main()
