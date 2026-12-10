"""Czcionki strony smileyy. (Space Grotesk + JetBrains Mono) dla okien Tk/customtkinter.

Pliki .ttf leżą w FONT_DIR i są rejestrowane TYLKO dla bieżącego procesu
(nic nie instalujemy w systemie):
  - macOS:   CoreText  CTFontManagerRegisterFontsForURL(..., kCTFontManagerScopeProcess)
  - Windows: GDI       AddFontResourceExW(..., FR_PRIVATE)
Wywołaj load_fonts() PRZED utworzeniem okna (tk.Tk() / ctk.CTk()).
Gdy rejestracja się nie uda, sans()/mono() zwracają czcionki systemowe.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import sys
from pathlib import Path

# Czcionki leżą w downloadly/assets/fonts (PyInstaller dołącza je przez --add-data).
FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

SANS = "Space Grotesk"
MONO = "JetBrains Mono"
_SANS_FALLBACK = {"darwin": "Helvetica Neue", "win32": "Segoe UI"}
_MONO_FALLBACK = {"darwin": "Menlo", "win32": "Consolas"}

_loaded: bool | None = None


def _register_mac(path: Path) -> bool:
    cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation")
                                 or "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    ct = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreText")
                                 or "/System/Library/Frameworks/CoreText.framework/CoreText")
    cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
    cf.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_bool]
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    ct.CTFontManagerRegisterFontsForURL.restype = ctypes.c_bool
    ct.CTFontManagerRegisterFontsForURL.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    raw = str(path).encode("utf-8")
    url = cf.CFURLCreateFromFileSystemRepresentation(None, raw, len(raw), False)
    if not url:
        return False
    try:
        return bool(ct.CTFontManagerRegisterFontsForURL(url, 1, None))  # 1 = kCTFontManagerScopeProcess
    finally:
        cf.CFRelease(url)


def _register_win(path: Path) -> bool:
    FR_PRIVATE = 0x10
    return ctypes.windll.gdi32.AddFontResourceExW(str(path), FR_PRIVATE, 0) > 0  # type: ignore[attr-defined]


def load_fonts(font_dir: Path = FONT_DIR) -> bool:
    """Rejestruje czcionki (raz na proces). Zwraca True, gdy się udało."""
    global _loaded
    if _loaded is not None:
        return _loaded
    files = sorted(Path(font_dir).glob("*.ttf"))
    ok = bool(files)
    try:
        for f in files:
            if sys.platform == "darwin":
                ok = _register_mac(f) and ok
            elif sys.platform == "win32":
                ok = _register_win(f) and ok
            else:
                ok = False
    except Exception:  # brak CoreText/GDI – zostajemy przy czcionkach systemowych
        ok = False
    _loaded = ok
    return ok


def sans() -> str:
    return SANS if _loaded else _SANS_FALLBACK.get(sys.platform, "TkDefaultFont")


def mono() -> str:
    return MONO if _loaded else _MONO_FALLBACK.get(sys.platform, "TkFixedFont")
