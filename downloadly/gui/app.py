"""Okno Downloadly: link albo wyszukiwanie, podgląd z fragmentem, format i jakość, folder, kolejka.

yt-dlp działa w wątkach w tle (`Downloader`, `fetch_info`). Wyniki trafiają do okna przez
kolejkę `self.events`, którą co chwilę opróżnia `_poll` (Tk działa tylko w jednym wątku).
"""

from __future__ import annotations

import io
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog
from typing import Callable, Optional

import customtkinter as ctk

from .. import APP_NAME, REPO, __version__, selfupdate, updates
from ..downloader import (CANCELLED, CONVERTING, DONE, DOWNLOADING, ERROR, FINISHED_STATES, QUEUED,
                          Downloader, Job, SearchResult, VideoInfo, fetch_info, fetch_thumbnails, search)
from ..formats import FORMAT_KEYS, FORMATS
from ..links import Link, parse
from ..settings import Settings
from ..texts import (LANGUAGES, check_clip, display_path, films, get_language, human_size, human_speed, human_time,
                     human_views, set_language, shorten, subtitle_langs, t, translate)
from . import style as st
from .tk_fonts import load_fonts

IS_MAC = sys.platform == "darwin"
MOD_KEY = "Command" if IS_MAC else "Control"
MOD_LABEL = "⌘" if IS_MAC else "Ctrl+"
THUMB = (160, 90)
SEARCH_THUMB = (128, 72)
UPDATE_EVERY_MS = 24 * 60 * 60 * 1000  # przy otwartym oknie sprawdzamy raz na dobę
# kroki konwersji yt-dlp, dla których mamy opis (klucz tłumaczenia „step_<krok>”)
STEPS = ("ExtractAudio", "Merger", "VideoRemuxer", "Metadata", "EmbedThumbnail", "Loudnorm", "SubtitlesConvertor")


def looks_like_url(text: str) -> bool:
    """Czy tekst to adres (wtedy nie szukamy go jak frazy)."""
    first = (text or "").strip().split(" ")[0].lower()
    return "://" in first or first.startswith("www.") or (
        "." in first and "/" in first and " " not in text.strip())


def thumbnail_image(data: Optional[bytes], size: tuple[int, int]) -> Optional[ctk.CTkImage]:
    if not data:
        return None
    try:
        from PIL import Image, ImageOps

        picture = ImageOps.fit(Image.open(io.BytesIO(data)).convert("RGB"), (size[0] * 2, size[1] * 2))
        return ctk.CTkImage(picture, size=size)
    except Exception:
        return None


def reveal(path: Path) -> None:
    """Pokazuje plik w Finderze / Eksploratorze (folder, gdy pliku już nie ma)."""
    target = path if path.exists() else path.parent
    if sys.platform == "win32":
        if target.is_file():
            subprocess.Popen(["explorer", "/select,", str(target)])
        else:
            os.startfile(str(target))  # type: ignore[attr-defined]
    elif IS_MAC:
        subprocess.Popen(["open", "-R", str(target)] if target.is_file() else ["open", str(target)])
    else:
        subprocess.Popen(["xdg-open", str(target if target.is_dir() else target.parent)])


class ConfirmDialog(ctk.CTkToplevel):
    """Pytanie w stylu aplikacji; ask() zwraca True po kliknięciu przycisku zgody."""

    def __init__(self, parent: ctk.CTk, title: str, text: str, confirm: str) -> None:
        super().__init__(parent, fg_color=st.BG)
        self.result = False
        self.withdraw()
        self.title(APP_NAME)
        self.resizable(False, False)
        self.transient(parent)
        st.prepare_window(self)
        body = tk.Frame(self, bg=st.BG)
        body.pack(fill="both", expand=True, padx=30, pady=(26, 24))
        tk.Frame(body, bg=st.RED, width=28, height=2).pack(anchor="w", pady=(0, 14))
        st.label(body, title, 22, st.TEXT, bold=True).pack(anchor="w")
        st.label(body, text, 13, st.MUTED, wraplength=380, justify="left").pack(anchor="w", pady=(10, 0))
        buttons = tk.Frame(body, bg=st.BG)
        buttons.pack(fill="x", pady=(24, 0))
        st.primary_button(buttons, confirm, lambda: self._close(True), width=170, height=40).pack(side="right")
        st.ghost_button(buttons, t("cancel"), lambda: self._close(False), width=100, height=40,
                        size=14).pack(side="right", padx=(0, 10))
        self.bind("<Escape>", lambda _e: self._close(False))
        self.protocol("WM_DELETE_WINDOW", lambda: self._close(False))
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + max(60, (parent.winfo_height() - height) // 3)
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.lift()
        self.focus_force()
        self.after(30, self._grab)

    def _grab(self) -> None:
        try:
            self.grab_set()
        except tk.TclError:
            self.after(30, self._grab)

    def _close(self, result: bool) -> None:
        self.result = result
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    @classmethod
    def ask(cls, parent: ctk.CTk, title: str, text: str, confirm: str) -> bool:
        dialog = cls(parent, title, text, confirm)
        parent.wait_window(dialog)
        return dialog.result


class SearchDialog(ctk.CTkToplevel):
    """Wyniki wyszukiwania: klik (albo ↑↓ i ↵) wybiera film, Esc zamyka."""

    def __init__(self, parent: "App", query: str, results: list[SearchResult],
                 on_pick: Callable[[SearchResult], None]) -> None:
        super().__init__(parent, fg_color=st.BG)
        self.withdraw()
        self.title(t("search_title", app=APP_NAME))
        self.transient(parent)
        st.prepare_window(self)
        self.results = results
        self.on_pick = on_pick
        self.selected = 0
        self.rows: list[ctk.CTkFrame] = []
        self.thumbs: list[ctk.CTkLabel] = []
        self._images: dict[int, ctk.CTkImage] = {}
        self._thumb_queue: queue.Queue = queue.Queue()
        self._stop = threading.Event()

        head = tk.Frame(self, bg=st.BG)
        head.pack(fill="x", padx=26, pady=(22, 12))
        tk.Frame(head, bg=st.RED, width=28, height=2).pack(anchor="w", pady=(0, 12))
        st.label(head, t("search_results", query=shorten(query, 48)), 19, st.TEXT, bold=True, anchor="w").pack(fill="x")
        st.label(head, t("search_help"), 11, st.DIM,
                 mono_font=True, anchor="w").pack(fill="x", pady=(6, 0))
        self.list = ctk.CTkScrollableFrame(self, fg_color=st.BG, corner_radius=0, scrollbar_button_color=st.LINE2,
                                           scrollbar_button_hover_color=st.DIM)
        self.list.pack(fill="both", expand=True, padx=(20, 8), pady=(0, 18))
        for index, result in enumerate(results):
            self._add_row(index, result)
        self._paint()

        self.bind("<Escape>", lambda _e: self.close())
        self.bind("<Return>", lambda _e: self.pick(self.selected))
        self.bind("<Down>", lambda _e: self._move(1))
        self.bind("<Up>", lambda _e: self._move(-1))
        self.protocol("WM_DELETE_WINDOW", self.close)
        width, height = 660, min(620, parent.winfo_height() - 40 if parent.winfo_height() > 200 else 620)
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + 40
        self.geometry(f"{width}x{max(360, height)}+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.lift()
        self.focus_force()
        threading.Thread(target=fetch_thumbnails, args=([r.thumbnail for r in results],
                         lambda i, data: self._thumb_queue.put((i, data)), self._stop), daemon=True).start()
        self.after(100, self._poll_thumbs)

    def _add_row(self, index: int, result: SearchResult) -> None:
        row = ctk.CTkFrame(self.list, fg_color=st.PANEL, border_width=1, border_color=st.LINE, corner_radius=12,
                           cursor="hand2")
        row.pack(fill="x", pady=(0, 8), padx=(0, 6))
        inner = tk.Frame(row, bg=st.PANEL, cursor="hand2")
        inner.pack(fill="x", padx=10, pady=10)
        thumb = ctk.CTkLabel(inner, text="▶", width=SEARCH_THUMB[0], height=SEARCH_THUMB[1], corner_radius=8,
                             fg_color=st.ICON_BG, text_color=st.LINE2, font=st.ctk_font(20))
        thumb.pack(side="left")
        text = tk.Frame(inner, bg=st.PANEL, cursor="hand2")
        text.pack(side="left", fill="both", expand=True, padx=(14, 4))
        title = st.label(text, shorten(result.title, 90), 14, st.TEXT, st.PANEL, bold=True, anchor="w",
                         justify="left", wraplength=430, cursor="hand2")
        title.pack(fill="x")
        meta = [m for m in (result.channel, human_time(result.duration), human_views(result.views)) if m]
        info = st.label(text, "  ·  ".join(meta), 11, st.DIM, st.PANEL, mono_font=True, anchor="w", cursor="hand2")
        info.pack(fill="x", pady=(6, 0))
        for widget in (row, inner, thumb, text, title, info):
            widget.bind("<Button-1>", lambda _e, i=index: self.pick(i), add="+")
            widget.bind("<Enter>", lambda _e, i=index: self._hover(i), add="+")
        self.rows.append(row)
        self.thumbs.append(thumb)

    def _hover(self, index: int) -> None:
        self.selected = index
        self._paint()

    def _move(self, step: int) -> None:
        if self.rows:
            self.selected = (self.selected + step) % len(self.rows)
            self._paint()

    def _paint(self) -> None:
        for index, row in enumerate(self.rows):
            row.configure(border_color=st.RED if index == self.selected else st.LINE)

    def _poll_thumbs(self) -> None:
        if not self.winfo_exists():
            return
        try:
            while True:
                index, data = self._thumb_queue.get_nowait()
                image = thumbnail_image(data, SEARCH_THUMB)
                if image is not None and index < len(self.thumbs):
                    self._images[index] = image  # referencja, żeby obrazek nie zniknął
                    self.thumbs[index].configure(image=image, text="")
        except queue.Empty:
            pass
        if not self._stop.is_set():
            self.after(120, self._poll_thumbs)

    def pick(self, index: int) -> None:
        if 0 <= index < len(self.results):
            result = self.results[index]
            self.close()
            self.on_pick(result)

    def close(self) -> None:
        self._stop.set()
        if self.winfo_exists():
            self.destroy()


class JobRow(ctk.CTkFrame):
    """Jeden wiersz kolejki: format, tytuł, stan, pasek postępu, przycisk."""

    def __init__(self, master: tk.Misc, app: "App", job: Job) -> None:
        super().__init__(master, fg_color=st.PANEL, border_width=1, border_color=st.LINE, corner_radius=14)
        self.app = app
        self.job = job
        self.state = QUEUED
        inner = tk.Frame(self, bg=st.PANEL)
        inner.pack(fill="x", padx=16, pady=12)
        inner.columnconfigure(1, weight=1)

        ctk.CTkLabel(inner, text=FORMATS[job.fmt].label, width=52, height=28, corner_radius=9,
                     fg_color=st.RED_SOFT, text_color=st.RED,
                     font=st.ctk_font(12, bold=True, mono_font=True)).grid(row=0, column=0, rowspan=2, sticky="w")
        self.title = st.label(inner, "", 14, st.TEXT, st.PANEL, bold=True, anchor="w")
        self.title.grid(row=0, column=1, sticky="ew", padx=(14, 10))
        self.status = st.label(inner, t("job_queued"), 11, st.DIM, st.PANEL, mono_font=True, anchor="w")
        self.status.grid(row=1, column=1, sticky="ew", padx=(14, 10), pady=(3, 0))
        self.button = st.ghost_button(inner, t("cancel"), self._action, width=86, height=30, size=12, bg=st.PANEL)
        self.button.grid(row=0, column=2, rowspan=2, sticky="e")
        self.bar = ctk.CTkProgressBar(self, height=4, corner_radius=2, fg_color=st.LINE, progress_color=st.RED)
        self.bar.set(0)
        self.bar.pack(fill="x", padx=16, pady=(0, 12))
        self.set_title(job.title or job.url)

    def set_title(self, title: str) -> None:
        quality = self.job.quality and dict((q.key, q.label) for q in FORMATS[self.job.fmt].qualities).get(
            self.job.quality, "")
        suffix = f"  ·  {quality}{' kb/s' if FORMATS[self.job.fmt].audio else ''}" if quality else ""
        if self.job.clip:
            start, end = self.job.clip
            end_text = human_time(end) if end is not None else t("clip_end_word")
            suffix += "  ·  " + t("job_clip", start=human_time(start), end=end_text)
        self.title.configure(text=shorten(title, 64))
        self.quality_text = suffix

    def update_job(self, change: dict) -> None:
        if change.get("title") and not self.job.playlist:
            self.set_title(change["title"])
        state = change.get("state", self.state)
        if self.state in FINISHED_STATES or (self.job.cancel.is_set() and state not in FINISHED_STATES):
            return
        self.state = state
        if state in FINISHED_STATES:
            self.button.configure(state="normal")
        if "progress" in change:
            self.bar.set(change["progress"])

        if state == DOWNLOADING:
            parts = [f"{round(change.get('progress', 0) * 100)}%"]
            if change.get("count"):
                parts.append(t("job_item", item=change["item"], count=change["count"]))
            if change.get("speed"):
                parts.append(human_speed(change["speed"]))
            if change.get("eta") is not None:
                parts.append(t("job_eta", time=human_time(change["eta"])))
            self._status("  ·  ".join(parts) + self.quality_text, st.MUTED)
        elif state == CONVERTING:
            step = change.get("step", "")
            step = t(f"step_{step}", fmt=FORMATS[self.job.fmt].label) if step in STEPS else t("job_converting")
            self._status(step, st.MUTED)
        elif state == DONE:
            files = [f for f in change.get("files", self.job.files) if f.exists()]
            size = sum(f.stat().st_size for f in files)
            what = films(len(files)) if self.job.playlist else human_size(size)
            note = "  ·  " + t("job_partial") if change.get("partial") else ""
            extra = ""
            langs = subtitle_langs(change.get("subtitles") or [])
            if langs:
                extra += "  ·  " + t("job_subtitles", langs=", ".join(langs))
            for text in change.get("notes") or []:
                extra += f"  ·  {text}"
            self._status(f"{t('job_done')}  ·  {what}{extra}{note}", st.ERROR if note else st.OK)
            self.bar.configure(progress_color=st.OK)
            self.bar.set(1)
            self.button.configure(text=t("show"))
        elif state == ERROR:
            self._status(change.get("error") or self.job.error, st.ERROR)
            self.bar.set(0)
            self.button.configure(text=t("retry"))
        elif state == CANCELLED:
            self._status(t("job_cancelled"), st.DIM)
            self.bar.set(0)
            self.button.configure(text=t("retry"))

    def _status(self, text: str, color: str) -> None:
        self.status.configure(text=shorten(text, 96), fg=color)

    def _action(self) -> None:
        if self.state == DONE:
            files = self.job.files
            reveal(files[0] if len(files) == 1 else (files[0].parent if files else self.job.folder))
        elif self.state in (ERROR, CANCELLED):
            self.app.retry(self)
        else:
            self.job.cancel.set()
            if self.state == QUEUED:  # jeszcze nie ruszyło: od razu anulowane
                self.update_job({"state": CANCELLED})
            else:  # wątek pobierania zgłosi CANCELLED, gdy posprząta pliki
                self._status(t("job_cancelling"), st.DIM)
                self.button.configure(state="disabled")

    def finished(self) -> bool:
        return self.state in FINISHED_STATES


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__(fg_color=st.BG)
        st.init_scaling(self)
        st.prepare_window(self)
        self.title(APP_NAME)
        height = min(880, self.winfo_screenheight() - 80)
        self.geometry(f"820x{height}")
        self.minsize(720, 720)
        if not getattr(sys, "frozen", False) and IS_MAC:
            self._dock_icon = tk.PhotoImage(file=str(st.ASSETS / "icon-256.png"))
            self.iconphoto(True, self._dock_icon)

        self.settings = Settings.load()
        set_language(self.settings.language)  # przed budową okna: wszystkie napisy w wybranym języku
        selfupdate.language = get_language
        self.events: queue.Queue = queue.Queue()
        self.downloader = Downloader(lambda job_id, change: self.events.put(("job", job_id, change)))
        self.rows: dict[int, JobRow] = {}
        self.link: Optional[Link] = None
        self.info: Optional[VideoInfo] = None
        self.info_request = 0
        self._fetch_job: Optional[str] = None
        self._last_clipboard = ""
        self.url_var = tk.StringVar()
        self.whole_var = tk.BooleanVar(value=False)
        self.compat_var = tk.BooleanVar(value=self.settings.compatible)
        self.tags_var = tk.BooleanVar(value=self.settings.tags)
        self.subs_var = tk.BooleanVar(value=self.settings.subtitles)
        self.loud_var = tk.BooleanVar(value=self.settings.loudnorm)
        self.clip_var = tk.BooleanVar(value=False)
        self.clip_start = tk.StringVar()
        self.clip_end = tk.StringVar()
        self.query = ""
        self.search_request = 0
        self.search_dialog: Optional[SearchDialog] = None
        self._update_release: Optional[updates.Release] = None
        self._update_skipped = ""
        self.settings_titles: list[tk.Label] = []  # sekcje z ustawieniami: format i folder

        self._build()
        self._show_format(self.settings.format)
        self.url_var.trace_add("write", lambda *_: self._link_changed())
        self.after(80, self._poll)
        threading.Thread(target=self._check_tools, daemon=True).start()

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind(f"<{MOD_KEY}-Return>", lambda _e: self.download())
        self.bind(f"<{MOD_KEY}-o>", lambda _e: self.choose_folder())
        self.bind(f"<{MOD_KEY}-l>", lambda _e: self._focus_entry())
        for index, key in enumerate(FORMAT_KEYS, start=1):
            self.bind(f"<{MOD_KEY}-Key-{index}>", lambda _e, key=key: self._pick_format(key))
        self.bind("<FocusIn>", self._on_focus, add="+")
        if IS_MAC:
            self.createcommand("tk::mac::Quit", self.close)
        self.after(200, self._focus_entry)
        if updates.auto_check_allowed():
            self.after(3000, self._check_updates)

    # ---------- budowa okna ----------

    def _build(self) -> None:
        head = tk.Frame(self, bg=st.BG)
        head.pack(fill="x", padx=30, pady=(16, 14))
        self._logo = st.icon_image(32)
        tk.Label(head, image=self._logo, bg=st.BG, bd=0).pack(side="left")
        st.label(head, APP_NAME, 20, st.TEXT, bold=True).pack(side="left", padx=(12, 0))
        # numer wersji: kliknięcie sprawdza aktualizacje
        self.version_label = st.label(head, f"v{__version__}", 11, st.DIM, mono_font=True, cursor="hand2")
        self.version_label.pack(side="left", padx=(10, 0), pady=(5, 0))
        self.version_label.bind("<Button-1>", lambda _e: self._check_updates(manual=True))
        self.version_label.bind("<Enter>", lambda _e: self.version_label.configure(fg=st.RED))
        self.version_label.bind("<Leave>", lambda _e: self.version_label.configure(fg=st.DIM))
        # język okna: English / Polski (zapisywany w ustawieniach, działa po ponownym uruchomieniu)
        self.language_switch = st.Segmented(head, [(code, name) for code, name in LANGUAGES.items()],
                                            self.settings.language, self._pick_language)
        self.language_switch.pack(side="right")
        self.tagline = st.label(head, t("tagline"), 11, st.DIM, mono_font=True)
        self.tagline.pack(side="right", padx=(0, 14))
        # pigułka „nowa wersja” w miejscu podpisu: pokazywana dopiero, gdy GitHub ma nowsze wydanie
        self.update_bar = ctk.CTkFrame(head, fg_color=st.RED_SOFT, border_width=1, border_color=st.RED_LINE,
                                       corner_radius=15, bg_color=st.BG)
        self.update_text = ctk.CTkLabel(self.update_bar, text="", font=st.ctk_font(11, mono_font=True),
                                        text_color=st.TEXT, height=22)
        self.update_text.pack(side="left", padx=(14, 8), pady=4)
        self.update_button = ctk.CTkButton(self.update_bar, text=selfupdate.t("install"), command=self._download_update,
                                           width=120, height=22, corner_radius=11, fg_color=st.RED,
                                           hover_color=st.RED_HOVER, text_color=st.INK, font=st.ctk_font(11, bold=True))
        self.update_button.pack(side="left", pady=4)
        ctk.CTkButton(self.update_bar, text="×", command=self._skip_update, width=22, height=22, corner_radius=11,
                      fg_color="transparent", hover_color=st.PANEL2, text_color=st.MUTED,
                      font=st.ctk_font(13, bold=True)).pack(side="left", padx=(4, 6), pady=4)
        tk.Frame(self, bg=st.LINE, height=1).pack(fill="x")

        footer = tk.Frame(self, bg=st.BG2)
        footer.pack(side="bottom", fill="x")
        tk.Frame(self, bg=st.LINE, height=1).pack(side="bottom", fill="x")
        inner = tk.Frame(footer, bg=st.BG2)
        inner.pack(fill="x", padx=30, pady=9)
        self.tools_dot = st.label(inner, "●", 10, st.DIM, st.BG2)
        self.tools_dot.pack(side="left")
        self.tools_label = st.label(inner, t("tools_checking"), 11, st.DIM, st.BG2, mono_font=True)
        self.tools_label.pack(side="left", padx=(8, 0))
        st.label(inner, t("shortcuts", mod=MOD_LABEL), 11, st.DIM, st.BG2,
                 mono_font=True).pack(side="right")

        body = tk.Frame(self, bg=st.BG)
        body.pack(fill="both", expand=True, padx=30, pady=(18, 16))
        self._build_link(body)
        self._build_format(body)
        self._build_folder(body)
        self._build_queue(body)

    # ---------- SmileyyHub: --settings ----------

    def show_settings(self) -> None:
        """Ustawienia są w oknie (format, opcje, folder): pokazujemy okno i na chwilę podświetlamy te sekcje."""
        self.deiconify()
        self.lift()
        self.focus_force()
        self._blink_settings(6)

    def _blink_settings(self, left: int) -> None:
        color = st.RED if left % 2 == 0 and left > 0 else st.DIM
        for title in self.settings_titles:
            if title.winfo_exists():
                title.configure(fg=color)
        if left > 0:
            self.after(260, lambda: self._blink_settings(left - 1))

    # ---------- aktualizacje ----------

    def _check_updates(self, manual: bool = False) -> None:
        """Pyta GitHuba w tle; wynik odbiera pętla okna (tkinter nie lubi innych wątków)."""
        if manual:
            self.version_label.configure(text=t("update_checking"))
        box: list = []
        updates.check_in_background(REPO, APP_NAME, __version__, lambda found, error: box.append((found, error)))

        def poll() -> None:
            if not box:
                self.after(300, poll)
                return
            found, error = box[0]
            if found and (manual or found.version != self._update_skipped):
                self._show_update(found)
            if manual:
                note = t("update_available") if found else (error or t("update_latest"))
                self.version_label.configure(text=f"v{__version__} · {note}")
                self.after(5000, lambda: self.version_label.configure(text=f"v{__version__}"))
            else:
                self.after(UPDATE_EVERY_MS, self._check_updates)

        self.after(300, poll)

    def _show_update(self, release: updates.Release) -> None:
        self._update_release = release
        self.update_text.configure(text=t("update_new", version=release.version))
        self.tagline.pack_forget()
        self.update_bar.pack(side="right", padx=(0, 14))

    def _hide_update(self) -> None:
        self.update_bar.pack_forget()
        self.tagline.pack(side="right", padx=(0, 14))

    # ---------- język ----------

    def _pick_language(self, code: str) -> None:
        """Zapisuje wybrany język. Okno zmienia się po ponownym uruchomieniu, więc pokazujemy o tym notkę."""
        self.settings.language = code
        self.settings.save()
        if code == get_language():
            self.tagline.configure(text=t("tagline"), fg=st.DIM)
        else:
            self.tagline.configure(text=translate(code, "restart_to_apply"), fg=st.RED)

    def _download_update(self) -> None:
        """Pobiera nową wersję, podmienia aplikację i uruchamia ją ponownie (bez możliwości: przeglądarka)."""
        release = self._update_release
        if not release:
            return
        events: list = []  # wyniki z wątku aktualizacji odbiera pętla okna
        started = selfupdate.update_or_open(release, webbrowser.open, lambda text: events.append(("status", text)),
                                            lambda: events.append(("quit", "")),
                                            on_failed=lambda text: events.append(("failed", text)))
        if not started:
            self._hide_update()
            return
        self.update_button.pack_forget()

        def poll() -> None:
            while events:
                kind, text = events.pop(0)
                if kind == "quit":
                    self.close()
                    return
                self.update_text.configure(text=text)
                if kind == "failed":
                    self.update_button.pack(side="left", pady=4, after=self.update_text)
                    return
            self.after(200, poll)

        poll()

    def _skip_update(self) -> None:
        if self._update_release:
            self._update_skipped = self._update_release.version
        self._hide_update()

    def _build_link(self, body: tk.Frame) -> None:
        frame, _ = st.section_label(body, "01", t("section_link"))
        frame.pack(fill="x")
        row = tk.Frame(body, bg=st.BG)
        row.pack(fill="x", pady=(10, 0))
        self.entry = ctk.CTkEntry(row, textvariable=self.url_var, height=46, corner_radius=23, border_width=1,
                                  fg_color=st.PANEL, border_color=st.LINE2, text_color=st.TEXT,
                                  placeholder_text=t("entry_placeholder"),
                                  placeholder_text_color=st.DIM, font=st.ctk_font(14))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _e: self.download())
        self.entry.bind("<Escape>", lambda _e: self.url_var.set(""))
        self.entry.bind("<FocusIn>", lambda _e: self.entry.configure(border_color=st.RED), add="+")
        self.entry.bind("<FocusOut>", lambda _e: self.entry.configure(border_color=st.LINE2), add="+")
        st.ghost_button(row, t("paste"), self.paste, width=92, height=46, size=14).pack(side="left", padx=(10, 0))

        self.preview = st.card(body)
        self.preview.pack(fill="x", pady=(12, 0))
        inner = tk.Frame(self.preview, bg=st.PANEL)
        inner.pack(fill="x", padx=14, pady=14)
        self.thumb = ctk.CTkLabel(inner, text="", width=THUMB[0], height=THUMB[1], corner_radius=10,
                                  fg_color=st.ICON_BG)
        self.thumb.pack(side="left")
        text = tk.Frame(inner, bg=st.PANEL)
        text.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.preview_title = st.label(text, "", 15, st.TEXT, st.PANEL, bold=True, anchor="w", justify="left",
                                      wraplength=480)
        self.preview_title.pack(fill="x")
        self.preview_meta = st.label(text, "", 11, st.DIM, st.PANEL, mono_font=True, anchor="w")
        self.preview_meta.pack(fill="x", pady=(6, 0))
        self.whole_switch = st.switch(text, t("whole_playlist"), self.whole_var, self._whole_changed, bg=st.PANEL)
        self._build_clip(text)
        self._preview_empty()

    def _build_clip(self, parent: tk.Frame) -> None:
        """„Tylko fragment”: od–do w m:ss, widoczne przy pojedynczym filmie."""
        self.clip_row = tk.Frame(parent, bg=st.PANEL)
        self.clip_switch = st.switch(self.clip_row, t("clip_only"), self.clip_var, self._clip_toggled, bg=st.PANEL)
        self.clip_switch.pack(side="left")
        self.clip_fields = tk.Frame(self.clip_row, bg=st.PANEL)
        self.clip_entries = []
        for caption, variable, placeholder in ((t("clip_from"), self.clip_start, "0:00"),
                                               (t("clip_to"), self.clip_end, t("clip_end_word"))):
            st.label(self.clip_fields, caption, 11, st.DIM, st.PANEL, mono_font=True).pack(side="left", padx=(12, 6))
            entry = ctk.CTkEntry(self.clip_fields, textvariable=variable, width=78, height=30, corner_radius=15,
                                 border_width=1, fg_color=st.BG, border_color=st.LINE2, text_color=st.TEXT,
                                 placeholder_text=placeholder,
                                 placeholder_text_color=st.DIM, font=st.ctk_font(12, mono_font=True),
                                 justify="center")
            entry.pack(side="left")
            entry.bind("<Return>", lambda _e: self.download())
            entry.bind("<FocusIn>", lambda _e, e=entry: e.configure(border_color=st.RED), add="+")
            entry.bind("<FocusOut>", lambda _e, e=entry: e.configure(border_color=st.LINE2), add="+")
            variable.trace_add("write", lambda *_: self.clip_error.configure(text=""))
            self.clip_entries.append(entry)
        self.clip_error = st.label(parent, "", 11, st.ERROR, st.PANEL, anchor="w")

    def _build_format(self, body: tk.Frame) -> None:
        frame, title = st.section_label(body, "02", t("section_format"))
        self.settings_titles.append(title)
        frame.pack(fill="x", pady=(22, 0))
        row = tk.Frame(body, bg=st.BG)
        row.pack(fill="x", pady=(10, 0))
        self.format_switch = st.Segmented(row, [(k, f.label) for k, f in FORMATS.items()], self.settings.format,
                                          self._pick_format)
        self.format_switch.pack(side="left")
        self.quality_holder = tk.Frame(row, bg=st.BG)
        self.quality_holder.pack(side="left", padx=(14, 0))
        self.quality_switch: Optional[st.Segmented] = None
        self.quality_unit = st.label(row, "", 11, st.DIM, mono_font=True)
        self.quality_unit.pack(side="left", padx=(8, 0))

        self.hint = st.label(body, "", 12, st.MUTED, anchor="w", justify="left", wraplength=700)
        self.hint.pack(fill="x", pady=(10, 0))
        options = tk.Frame(body, bg=st.BG)
        options.pack(fill="x", pady=(10, 0))
        tk.Frame(options, bg=st.BG, height=26, width=1).pack(side="left")  # stała wysokość wiersza
        self.tags_switch = st.switch(options, t("opt_tags"), self.tags_var, self._options_changed)
        self.compat_switch = st.switch(options, t("opt_compat"), self.compat_var, self._options_changed)
        langs = ", ".join(lang.upper() for lang in self.settings.sub_langs)
        self.subs_switch = st.switch(options, t("opt_subs", langs=langs), self.subs_var, self._options_changed)
        self.loud_switch = st.switch(options, t("opt_loud"), self.loud_var, self._options_changed)

    def _build_folder(self, body: tk.Frame) -> None:
        frame, title = st.section_label(body, "03", t("section_folder"))
        self.settings_titles.append(title)
        frame.pack(fill="x", pady=(22, 0))
        row = tk.Frame(body, bg=st.BG)
        row.pack(fill="x", pady=(10, 0))
        self.folder_label = st.label(row, "", 13, st.TEXT, mono_font=True, anchor="w")
        self.folder_label.pack(side="left", fill="x", expand=True)
        self.download_button = st.primary_button(row, t("download"), self.download, width=150, height=44)
        self.download_button.pack(side="right")
        st.ghost_button(row, t("open"), lambda: reveal(self.settings.folder_path()), width=84,
                        height=34).pack(side="right", padx=(0, 16))
        st.ghost_button(row, t("change"), self.choose_folder, width=84, height=34).pack(side="right", padx=(0, 8))
        self._show_folder()

    def _build_queue(self, body: tk.Frame) -> None:
        frame, _ = st.section_label(body, "04", t("section_queue"))
        frame.pack(fill="x", pady=(22, 0))
        self.clear_button = st.ghost_button(frame.row, t("clear_finished"), self.clear_finished, width=124,
                                            height=26, size=11)
        self.clear_button.pack(side="right")
        self.list = ctk.CTkScrollableFrame(body, fg_color=st.BG, corner_radius=0,
                                           scrollbar_button_color=st.LINE2, scrollbar_button_hover_color=st.DIM)
        self.list.pack(fill="both", expand=True, pady=(10, 0))
        self.empty = tk.Frame(self.list, bg=st.BG)
        st.sparkle(self.empty, 48, bg=st.BG).pack(pady=(18, 8))
        st.label(self.empty, t("empty_queue"), 13, st.DIM).pack()
        st.label(self.empty, t("empty_queue_hint"), 12, st.DIM).pack(pady=(2, 0))
        self.empty.pack(fill="x")

    # ---------- link i podgląd ----------

    def paste(self) -> None:
        try:
            text = self.clipboard_get()
        except tk.TclError:
            text = ""
        self.url_var.set(text.strip())
        self.entry.icursor("end")
        self._focus_entry()

    def _focus_entry(self) -> None:
        self.entry.focus_set()

    def _on_focus(self, event: tk.Event) -> None:
        """Gdy wracasz do okna z linkiem z YouTube w schowku, a pole jest puste, wkleja go samo."""
        if event.widget is not self or self.url_var.get().strip():
            return
        try:
            text = self.clipboard_get().strip()
        except tk.TclError:
            return
        if text != self._last_clipboard and parse(text):
            self._last_clipboard = text
            self.url_var.set(text)

    def _link_changed(self) -> None:
        if self._fetch_job:
            self.after_cancel(self._fetch_job)
        text = self.url_var.get().strip()
        self.info = None
        self.info_request += 1
        self.search_request += 1
        self.query = ""
        if not text:
            self.link = None
            self._reset_clip()
            self._preview_empty()
            return
        link = parse(text)
        if link != self.link:
            self.whole_var.set(bool(link and link.is_playlist_only))
            self._reset_clip()
        self.link = link
        if not link:
            if looks_like_url(text):
                self._preview_message(t("not_youtube"), t("not_youtube_hint"), error=True)
            else:
                self.query = " ".join(text.split())
                self._preview_message(t("search_prompt", query=shorten(self.query, 60)), t("search_prompt_hint"))
            return
        self._preview_message(t("checking_link"), link.url)
        self._fetch_job = self.after(350, self._fetch)

    def _whole_changed(self) -> None:
        self._reset_clip()
        self.info = None
        self.info_request += 1
        self._preview_message(t("checking_link"), self.link.with_playlist(self.whole_var.get()) if self.link else "")
        self._fetch()

    def _fetch(self) -> None:
        self._fetch_job = None
        link = self.link
        if not link:
            return
        request = self.info_request
        whole = self.whole_var.get() and link.playlist_id is not None
        url = link.with_playlist(whole)
        thumb = None if whole else link.thumbnail

        def work() -> None:
            try:
                result: object = fetch_info(url, whole, thumb)
            except RuntimeError as exc:
                result = str(exc)
            self.events.put(("info", request, result))

        threading.Thread(target=work, daemon=True).start()

    def _show_info(self, info: VideoInfo) -> None:
        self.info = info
        meta = [info.channel] if info.channel else []
        if info.is_playlist:
            meta.insert(0, t("playlist_meta", count=films(info.count)))
        elif info.duration:
            meta.append(human_time(info.duration))
        self.preview_title.configure(text=shorten(info.title, 110), fg=st.TEXT)
        self.preview_meta.configure(text="  ·  ".join(meta), fg=st.DIM)
        self._set_thumb(thumbnail_image(info.thumbnail, THUMB))
        self._update_whole_switch()
        if self.clip_var.get() and not self.clip_end.get() and info.duration and not info.is_playlist:
            self.clip_end.set(human_time(info.duration))

    def _preview_empty(self) -> None:
        self._preview_message(t("preview_empty"), t("preview_empty_hint"))

    def _preview_message(self, title: str, meta: str, error: bool = False) -> None:
        self.preview_title.configure(text=title, fg=st.ERROR if error else st.MUTED)
        self.preview_meta.configure(text=shorten(meta, 90), fg=st.DIM)
        self._set_thumb(None)
        self._update_whole_switch()

    def _set_thumb(self, image: Optional[ctk.CTkImage]) -> None:
        self.thumb.configure(image=image)  # type: ignore[arg-type]
        if image is None:
            # CTkLabel przy image=None zostawia stary obrazek w Tk, a ten za chwilę znika z pamięci
            # („image pyimage… does not exist”), więc czyścimy go sami, zanim puścimy referencję.
            self.thumb._label.configure(image="")
            self.thumb.configure(text="▶", text_color=st.LINE2, font=st.ctk_font(26))
        else:
            self.thumb.configure(text="")
        self._thumb_image = image  # referencja, żeby obrazek nie zniknął

    def _update_whole_switch(self) -> None:
        self.clip_row.pack_forget()  # kolejność: najpierw „Cała playlista”, pod nią fragment
        self.clip_error.pack_forget()
        if self.link and self.link.playlist_id and not self.link.is_playlist_only:
            self.whole_switch.pack(anchor="w", pady=(10, 0))
        else:
            self.whole_switch.pack_forget()
        self._update_clip_row()

    # ---------- fragment ----------

    def _clip_allowed(self) -> bool:
        return bool(self.link and self.link.video_id and not self.whole_var.get())

    def _update_clip_row(self) -> None:
        if self._clip_allowed():
            self.clip_row.pack(anchor="w", pady=(10, 0))
        else:
            self.clip_row.pack_forget()
            self.clip_error.pack_forget()

    def _clip_toggled(self) -> None:
        if self.clip_var.get():
            self.clip_fields.pack(side="left")
            if not self.clip_start.get():
                self.clip_start.set("0:00")
            if not self.clip_end.get() and self.info and self.info.duration:
                self.clip_end.set(human_time(self.info.duration))
            self.clip_entries[0].focus_set()
        else:
            self.clip_fields.pack_forget()
            self.clip_error.pack_forget()

    def _reset_clip(self) -> None:
        self.clip_var.set(False)
        self.clip_start.set("")
        self.clip_end.set("")
        self._clip_toggled()

    def _clip_value(self) -> tuple[bool, Optional[tuple]]:
        """(czy można pobierać, fragment albo None). Przy błędzie pokazuje go pod polami."""
        if not (self.clip_var.get() and self._clip_allowed()):
            return True, None
        duration = self.info.duration if self.info else None
        clip, error = check_clip(self.clip_start.get(), self.clip_end.get(), duration)
        if error:
            self.clip_error.configure(text=error)
            self.clip_error.pack(anchor="w", pady=(6, 0))
            return False, None
        return True, clip

    # ---------- wyszukiwanie ----------

    def search(self) -> None:
        query = self.query
        if not query:
            return
        self.search_request += 1
        request = self.search_request
        self._preview_message(t("searching", query=shorten(query, 60)), t("searching_hint"))

        def work() -> None:
            try:
                result: object = search(query)
            except RuntimeError as exc:
                result = str(exc)
            self.events.put(("search", request, (query, result)))

        threading.Thread(target=work, daemon=True).start()

    def _show_results(self, query: str, results: object) -> None:
        if isinstance(results, str):
            self._preview_message(results, t("searched_for", query=shorten(query, 60)), error=True)
            return
        if not results:
            self._preview_message(t("no_results"), t("no_results_hint", query=shorten(query, 60)), error=True)
            return
        self._preview_message(t("results_elsewhere", query=shorten(query, 60)), t("results_elsewhere_hint"))
        if self.search_dialog is not None and self.search_dialog.winfo_exists():
            self.search_dialog.close()
        self.search_dialog = SearchDialog(self, query, results, self._pick_result)  # type: ignore[arg-type]

    def _pick_result(self, result: SearchResult) -> None:
        self.url_var.set(result.url)
        self._focus_entry()

    # ---------- format, jakość, folder ----------

    def _pick_format(self, key: str) -> None:
        self.format_switch.set(key)
        self.settings.format = key
        self._show_format(key)
        self.settings.save()

    def _show_format(self, key: str) -> None:
        spec = FORMATS[key]
        if self.quality_switch:
            self.quality_switch.destroy()
            self.quality_switch = None
        if spec.qualities:
            self.quality_switch = st.Segmented(self.quality_holder, [(q.key, q.label) for q in spec.qualities],
                                               self.settings.quality(key), self._pick_quality, mono_font=True)
            self.quality_switch.pack()
        self.quality_unit.configure(text="kb/s" if spec.audio and spec.qualities else "")
        self.hint.configure(text=t(spec.hint))
        switches = [self.tags_switch, self.compat_switch, self.subs_switch, self.loud_switch]
        for widget in switches:
            widget.pack_forget()
        shown = [self.tags_switch] if spec.tags else []
        shown += [self.compat_switch, self.subs_switch] if key == "mp4" else []
        shown += [self.loud_switch] if spec.audio else []
        for index, widget in enumerate(shown):
            widget.pack(side="left", padx=(0 if index == 0 else 22, 0))

    def _pick_quality(self, quality: str) -> None:
        self.settings.qualities[self.settings.format] = quality
        self.settings.save()

    def _options_changed(self) -> None:
        self.settings.compatible = bool(self.compat_var.get())
        self.settings.tags = bool(self.tags_var.get())
        self.settings.subtitles = bool(self.subs_var.get())
        self.settings.loudnorm = bool(self.loud_var.get())
        self.settings.save()

    def choose_folder(self) -> None:
        chosen = filedialog.askdirectory(parent=self, initialdir=str(self.settings.folder_path()),
                                         title=t("choose_folder"))
        if chosen:
            self.settings.folder = chosen
            self.settings.save()
            self._show_folder()

    def _show_folder(self) -> None:
        self.folder_label.configure(text=shorten(display_path(self.settings.folder_path()), 46))

    # ---------- pobieranie ----------

    def download(self) -> None:
        link = parse(self.url_var.get())
        if not link:
            if self.query:
                self.search()
                return
            self._preview_message(t("need_link"), t("need_link_hint"), error=True)
            self._focus_entry()
            return
        whole = bool(self.whole_var.get() and link.playlist_id)
        ok, clip = self._clip_value()
        if not ok:
            return
        fmt = self.settings.format
        title = self.info.title if self.info else ""
        job = Job(url=link.with_playlist(whole), fmt=fmt, quality=self.settings.quality(fmt) or None,
                  folder=self.settings.folder_path(), playlist=whole, compatible=self.settings.compatible,
                  tags=self.settings.tags, clip=clip, subtitles=self.settings.subtitles and fmt == "mp4",
                  sub_langs=tuple(self.settings.sub_langs), loudnorm=self.settings.loudnorm and FORMATS[fmt].audio,
                  title=title)
        self._add_job(job)
        self._last_clipboard = self.url_var.get().strip()
        self.url_var.set("")

    def _add_job(self, job: Job) -> None:
        self.empty.pack_forget()
        row = JobRow(self.list, self, job)
        newest = [r for r in self.rows.values() if r.winfo_exists()]
        if newest:
            row.pack(fill="x", pady=(0, 8), before=newest[-1])  # najnowsze na górze
        else:
            row.pack(fill="x", pady=(0, 8))
        self.rows[job.id] = row
        self.downloader.add(job)

    def retry(self, row: JobRow) -> None:
        old = row.job
        job = Job(url=old.url, fmt=old.fmt, quality=old.quality, folder=old.folder, playlist=old.playlist,
                  compatible=old.compatible, tags=old.tags, clip=old.clip, subtitles=old.subtitles,
                  sub_langs=old.sub_langs, loudnorm=old.loudnorm, title=old.title)
        self._remove_row(row)
        self._add_job(job)

    def clear_finished(self) -> None:
        for row in list(self.rows.values()):
            if row.finished():
                self._remove_row(row)

    def _remove_row(self, row: JobRow) -> None:
        self.rows.pop(row.job.id, None)
        row.destroy()
        if not self.rows:
            self.empty.pack(fill="x")

    def _poll(self) -> None:
        try:
            while True:
                kind, key, payload = self.events.get_nowait()
                if kind == "job" and key in self.rows:
                    self.rows[key].update_job(payload)
                elif kind == "info" and key == self.info_request:
                    if isinstance(payload, VideoInfo):
                        self._show_info(payload)
                    else:
                        self._preview_message(str(payload), self.link.url if self.link else "", error=True)
                elif kind == "search" and key == self.search_request:
                    self._show_results(*payload)
                elif kind == "tools":
                    ok, text = payload
                    self.tools_dot.configure(fg=st.OK if ok else st.RED)
                    self.tools_label.configure(text=text, fg=st.DIM if ok else st.ERROR)
        except queue.Empty:
            pass
        self.after(80, self._poll)

    def _check_tools(self) -> None:
        from .. import tools

        try:
            from yt_dlp.version import __version__ as ytdlp
        except Exception:
            ytdlp = None
        ffmpeg = tools.version(tools.ffmpeg_path())
        deno = tools.version(tools.deno_path())
        parts = [f"yt-dlp {ytdlp}" if ytdlp else "yt-dlp ✗", "ffmpeg ✓" if ffmpeg else t("tools_no_ffmpeg"),
                 "deno ✓" if deno else t("tools_no_deno")]
        self.events.put(("tools", 0, (bool(ytdlp and ffmpeg and deno), "  ·  ".join(parts))))

    def close(self) -> None:
        active = [r for r in self.rows.values() if not r.finished()]
        if active and not ConfirmDialog.ask(
                self, t("quit_title"), t("quit_text", count=films(len(active))), t("quit_confirm")):
            return
        for row in active:
            row.job.cancel.set()
        self.downloader.stop()
        self.downloader.join(10)
        self.settings.save()
        self.destroy()


def run(open_settings: bool = False) -> None:
    load_fonts()
    st.apply_theme()
    app = App()
    if open_settings:
        app.after(400, app.show_settings)
    app.mainloop()
