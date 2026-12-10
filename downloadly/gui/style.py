"""Wygląd okna zgodny ze stroną smileyy. — czarne tło, czerwony akcent, Space Grotesk + JetBrains Mono.

Tylko ciemny motyw. Kolory dokładnie jak na stronie (wspólny DESIGN.md wszystkich aplikacji).
"""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from typing import Callable, Optional, Sequence

import customtkinter as ctk

from .tk_fonts import mono, sans

ASSETS = Path(__file__).resolve().parent.parent / "assets"
IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"

# --- kolory ------------------------------------------------------------------
BG = "#070708"         # tło okna
BG2 = "#0c0c0e"        # stopka
PANEL = "#101012"      # karty, lista
PANEL2 = "#151518"     # hover
LINE = "#1c1c1f"       # cienkie obramowania
LINE2 = "#2e2e31"      # mocniejsze obramowania, obrys przycisku „ghost”
TEXT = "#f5f5f6"
MUTED = "#a1a1aa"
DIM = "#63636c"
RED = "#ff2a3d"
RED_HOVER = "#ff4757"
RED2 = "#d10022"
RED_SOFT = "#26090c"
RED_LINE = "#7a1520"
OK = "#22c55e"         # wyłącznie mała kropka statusu
ERROR = "#fca5ad"      # treść błędu / rzeczy do usunięcia
INK = "#0a0a0a"        # tekst na czerwonym i białym tle
ICON_BG = "#1a1a1d"    # kwadracik z ikoną w wierszu listy

_scale = 1.0


def apply_theme() -> None:
    """Ciemny motyw i nasze kolory zamiast domyślnego niebieskiego customtkintera.

    Wywołaj przed utworzeniem okna — wtedy nawet widżet bez podanych kolorów nie będzie niebieski.
    """
    ctk.set_appearance_mode("dark")
    theme = ctk.ThemeManager.theme

    def both(color: str) -> list[str]:
        return [color, color]

    theme["CTk"]["fg_color"] = both(BG)
    theme["CTkToplevel"]["fg_color"] = both(BG)
    theme["CTkFrame"].update(fg_color=both(PANEL), top_fg_color=both(PANEL), border_color=both(LINE))
    theme["CTkButton"].update(fg_color=both(RED), hover_color=both(RED_HOVER), border_color=both(LINE2),
                              text_color=both(INK), text_color_disabled=both(DIM))
    theme["CTkLabel"].update(text_color=both(TEXT))
    theme["CTkSwitch"].update(fg_color=both(LINE2), progress_color=both(RED), button_color=both(TEXT),
                              button_hover_color=both("#ffffff"), text_color=both(TEXT),
                              text_color_disabled=both(DIM))
    theme["CTkScrollbar"].update(button_color=both(LINE2), button_hover_color=both(DIM))
    theme["CTkScrollableFrame"].update(label_fg_color=both(PANEL))
    for name in ("CTkCheckBox", "CTkRadioButton", "CTkProgressBar", "CTkSlider", "CTkSegmentedButton",
                 "CTkOptionMenu"):
        for key in ("fg_color", "progress_color", "button_color", "selected_color", "hover_color"):
            if key in theme[name] and "#" in str(theme[name][key]):
                theme[name][key] = both(RED)
    # Po wczytaniu motywu customtkinter zostawia tu już tylko ustawienia bieżącego systemu.
    fonts = theme["CTkFont"]
    for entry in ([fonts[key] for key in ("macOS", "Windows", "Linux") if key in fonts] or [fonts]):
        entry["family"] = sans()


def init_scaling(window: ctk.CTk) -> None:
    """Zapamiętuje skalowanie customtkintera (Windows: DPI), żeby zwykłe etykiety Tk pasowały."""
    global _scale
    _scale = ctk.ScalingTracker.get_widget_scaling(window)


def font(size: int, bold: bool = False, mono_font: bool = False) -> tuple:
    """Czcionka dla zwykłych widżetów Tk (rozmiar w pikselach, jak w customtkinterze)."""
    family = mono() if mono_font else sans()
    return (family, -round(size * _scale), "bold" if bold else "normal")


def ctk_font(size: int, bold: bool = False, mono_font: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=mono() if mono_font else sans(), size=size, weight="bold" if bold else "normal")


def icon_image(size: int = 32) -> tk.PhotoImage:
    """Ikona aplikacji z gotowych PNG (bez Pillow) — największa pasująca do skalowania."""
    wanted = size * _scale
    for candidate in (32, 48, 64):
        if candidate >= wanted - 2:
            break
    return tk.PhotoImage(file=str(ASSETS / f"icon-{candidate}.png"))


def prepare_window(window: tk.Misc) -> None:
    """Ciemny pasek tytułu na macOS i nasza ikona na Windows (zamiast niebieskiej z customtkintera)."""
    if IS_MAC:
        try:
            window.tk.call("::tk::unsupported::MacWindowStyle", "appearance", window._w, "darkaqua")
        except tk.TclError:
            pass
    elif IS_WIN:
        try:
            window.iconbitmap(str(ASSETS / "icon.ico"))
        except tk.TclError:
            pass


def label(master: tk.Misc, text: str = "", size: int = 13, color: str = TEXT, bg: str = BG,
          bold: bool = False, mono_font: bool = False, **kwargs) -> tk.Label:
    return tk.Label(master, text=text, fg=color, bg=bg, font=font(size, bold, mono_font),
                    bd=0, padx=0, pady=0, highlightthickness=0, **kwargs)


def card(master: tk.Misc, **kwargs) -> ctk.CTkFrame:
    return ctk.CTkFrame(master, fg_color=PANEL, border_width=1, border_color=LINE, corner_radius=14, **kwargs)


def section_label(master: tk.Misc, number: str, text: str) -> tuple[tk.Frame, tk.Label]:
    """Etykieta sekcji jak na stronie: krótka czerwona kreska, numer na czerwono, nazwa w `dim`."""
    frame = tk.Frame(master, bg=BG)
    tk.Frame(frame, bg=RED, width=28, height=2).pack(anchor="w", pady=(0, 9))
    row = tk.Frame(frame, bg=BG)
    row.pack(fill="x")
    label(row, number, 11, RED, mono_font=True).pack(side="left")
    title = label(row, text, 11, DIM, mono_font=True)
    title.pack(side="left", padx=(10, 0))
    frame.row = row  # type: ignore[attr-defined]  # miejsce na przyciski po prawej
    return frame, title


def primary_button(master: tk.Misc, text: str, command: Callable, width: int = 168,
                   height: int = 44) -> ctk.CTkButton:
    return ctk.CTkButton(master, text=text, command=command, width=width, height=height,
                         corner_radius=height // 2, fg_color=RED, hover_color=RED_HOVER,
                         text_color=INK, text_color_disabled=DIM, font=ctk_font(15, bold=True))


def set_primary_enabled(button: ctk.CTkButton, enabled: bool) -> None:
    button.configure(state="normal" if enabled else "disabled", fg_color=RED if enabled else LINE)


def ghost_button(master: tk.Misc, text: str, command: Callable, width: int = 96, height: int = 34,
                 size: int = 13, bg: str = BG) -> ctk.CTkButton:
    """Przycisk drugorzędny: przezroczysty, obrys `line-2`, po najechaniu obrys biały."""
    button = ctk.CTkButton(master, text=text, command=command, width=width, height=height,
                           corner_radius=height // 2, fg_color=bg, hover_color=PANEL2, bg_color=bg,
                           border_width=1, border_color=LINE2, text_color=TEXT, text_color_disabled=DIM,
                           font=ctk_font(size, bold=True))

    def hover(on: bool) -> None:
        if button.cget("state") != "disabled":
            button.configure(border_color=TEXT if on else LINE2)

    button.bind("<Enter>", lambda _e: hover(True), add="+")
    button.bind("<Leave>", lambda _e: hover(False), add="+")
    return button


def chip(master: tk.Misc, text: str, number: Optional[int] = None, red: bool = False,
         bg: str = BG) -> ctk.CTkFrame:
    """Pigułka mono 11 px; czerwona wersja dla rzeczy do usunięcia."""
    fill = RED_SOFT if red else bg
    frame = ctk.CTkFrame(master, fg_color=fill, bg_color=bg, border_width=1,
                         border_color=RED_LINE if red else LINE2, corner_radius=13)
    inner = tk.Frame(frame, bg=fill)
    inner.pack(padx=12, pady=5)
    label(inner, text, 11, RED if red else MUTED, fill, mono_font=True).pack(side="left")
    if number is not None:
        label(inner, str(number), 11, RED if red else TEXT, fill, bold=True, mono_font=True).pack(
            side="left", padx=(8, 0))
    return frame


class Flow(tk.Frame):
    """Układa elementy (np. chipy) w wierszach i zawija je do szerokości okna."""

    def __init__(self, master: tk.Misc, bg: str = BG, gap: int = 8) -> None:
        super().__init__(master, bg=bg, height=1)
        self.gap = gap
        self.items: list[tk.Widget] = []
        self.bind("<Configure>", lambda _e: self._layout())

    def add(self, widget: tk.Widget) -> None:
        self.items.append(widget)
        self.after_idle(self._layout)

    def clear(self) -> None:
        for widget in self.items:
            widget.destroy()
        self.items.clear()
        self.configure(height=1)

    def _layout(self) -> None:
        width = self.winfo_width()
        if width <= 1 or not self.items:
            return
        x = y = row_height = 0
        for widget in self.items:
            if not widget.winfo_exists():
                continue
            w, h = widget.winfo_reqwidth(), widget.winfo_reqheight()
            if x and x + w > width:
                x, y, row_height = 0, y + row_height + self.gap, 0
            widget.place(x=x, y=y)
            x += w + self.gap
            row_height = max(row_height, h)
        if self.winfo_height() != y + row_height:
            self.configure(height=y + row_height)


def switch(master: tk.Misc, text: str, variable: tk.Variable, command: Callable, bg: str = BG) -> ctk.CTkSwitch:
    return ctk.CTkSwitch(master, text=text, variable=variable, command=command, onvalue=True, offvalue=False,
                         switch_width=40, switch_height=22, bg_color=bg, fg_color=LINE2, progress_color=RED,
                         button_color=TEXT, button_hover_color="#ffffff", text_color=TEXT,
                         text_color_disabled=DIM, font=ctk_font(14, bold=True))


class Segmented(ctk.CTkFrame):
    """Przełącznik w pigułce (jak wybór systemu na stronie): aktywny segment biały z czarnym tekstem.

    `values` to pary (klucz, etykieta); `command` dostaje klucz wybranego segmentu.
    """

    def __init__(self, master: tk.Misc, values: Sequence[tuple[str, str]], value: str,
                 command: Callable[[str], None], bg: str = BG, mono_font: bool = False) -> None:
        super().__init__(master, fg_color=BG, bg_color=bg, border_width=1, border_color=LINE2, corner_radius=19)
        self._value = value
        self._command = command
        self._enabled = True
        self._buttons: dict[str, ctk.CTkButton] = {}
        for index, (key, text) in enumerate(values):
            button = ctk.CTkButton(self, text=text, width=max(48, 10 * len(text) + 22), height=30,
                                   corner_radius=15, border_width=0, bg_color=BG,
                                   font=ctk_font(13, bold=True, mono_font=mono_font),
                                   command=lambda key=key: self._select(key))
            first, last = index == 0, index == len(values) - 1
            button.pack(side="left", padx=(4 if first else 1, 4 if last else 1), pady=4)
            self._buttons[key] = button
        self._paint()

    def get(self) -> str:
        return self._value

    def set(self, key: str) -> None:
        if key in self._buttons:
            self._value = key
            self._paint()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._paint()

    def _select(self, key: str) -> None:
        if not self._enabled or key == self._value:
            return
        self._value = key
        self._paint()
        self._command(key)

    def _paint(self) -> None:
        for key, button in self._buttons.items():
            if key == self._value:
                fill = TEXT if self._enabled else LINE2
                button.configure(fg_color=fill, hover_color=fill, text_color=INK, text_color_disabled=MUTED)
            else:
                button.configure(fg_color=BG, hover_color=PANEL2 if self._enabled else BG,
                                 text_color=MUTED, text_color_disabled=DIM)
            button.configure(state="normal" if self._enabled else "disabled")


def sparkle(master: tk.Misc, size: int = 64, bg: str = PANEL) -> tk.Canvas:
    """Dwie „iskierki” jak w ikonie aplikacji — ozdoba pustego stanu."""
    pixels = round(size * _scale)
    canvas = tk.Canvas(master, width=pixels, height=pixels, bg=bg, highlightthickness=0, bd=0)

    def star(cx: float, cy: float, radius: float, color: str) -> None:
        tips = [(cx + radius, cy), (cx, cy + radius), (cx - radius, cy), (cx, cy - radius)]
        bend = radius * 0.12  # punkt kontrolny blisko środka = wklęsłe boki
        controls = [(cx + bend, cy + bend), (cx - bend, cy + bend), (cx - bend, cy - bend), (cx + bend, cy - bend)]
        points: list[float] = []
        for i in range(4):
            (x0, y0), (x1, y1), (qx, qy) = tips[i], tips[(i + 1) % 4], controls[i]
            for step in range(12):
                t = step / 12
                points += [(1 - t) ** 2 * x0 + 2 * (1 - t) * t * qx + t * t * x1,
                           (1 - t) ** 2 * y0 + 2 * (1 - t) * t * qy + t * t * y1]
        canvas.create_polygon(points, fill=color, outline="")

    star(pixels * 0.42, pixels * 0.56, pixels * 0.40, RED_LINE)
    star(pixels * 0.82, pixels * 0.20, pixels * 0.16, LINE2)
    return canvas
