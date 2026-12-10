"""Okno Downloadly: link, podgląd, format i jakość, folder, kolejka pobierania.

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
from typing import Optional

import customtkinter as ctk

from .. import APP_NAME, REPO, __version__, updates
from ..downloader import (CANCELLED, CONVERTING, DONE, DOWNLOADING, ERROR, FINISHED_STATES, QUEUED,
                          Downloader, Job, VideoInfo, fetch_info)
from ..formats import FORMAT_KEYS, FORMATS
from ..links import Link, parse
from ..settings import Settings
from ..texts import display_path, films, human_size, human_speed, human_time, shorten
from . import style as st
from .tk_fonts import load_fonts

IS_MAC = sys.platform == "darwin"
MOD_KEY = "Command" if IS_MAC else "Control"
MOD_LABEL = "⌘" if IS_MAC else "Ctrl+"
THUMB = (160, 90)
UPDATE_EVERY_MS = 24 * 60 * 60 * 1000  # przy otwartym oknie sprawdzamy raz na dobę
STEPS = {"ExtractAudio": "Konwersja do {fmt}…", "Merger": "Łączenie obrazu i dźwięku…",
         "VideoRemuxer": "Zapisywanie jako MP4…", "Metadata": "Dopisywanie tagów…",
         "EmbedThumbnail": "Dodawanie okładki…"}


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
        st.ghost_button(buttons, "Anuluj", lambda: self._close(False), width=100, height=40,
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
        self.status = st.label(inner, "W kolejce", 11, st.DIM, st.PANEL, mono_font=True, anchor="w")
        self.status.grid(row=1, column=1, sticky="ew", padx=(14, 10), pady=(3, 0))
        self.button = st.ghost_button(inner, "Anuluj", self._action, width=86, height=30, size=12, bg=st.PANEL)
        self.button.grid(row=0, column=2, rowspan=2, sticky="e")
        self.bar = ctk.CTkProgressBar(self, height=4, corner_radius=2, fg_color=st.LINE, progress_color=st.RED)
        self.bar.set(0)
        self.bar.pack(fill="x", padx=16, pady=(0, 12))
        self.set_title(job.title or job.url)

    def set_title(self, title: str) -> None:
        quality = self.job.quality and dict((q.key, q.label) for q in FORMATS[self.job.fmt].qualities).get(
            self.job.quality, "")
        suffix = f"  ·  {quality}{' kb/s' if FORMATS[self.job.fmt].audio else ''}" if quality else ""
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
                parts.append(f"film {change['item']}/{change['count']}")
            if change.get("speed"):
                parts.append(human_speed(change["speed"]))
            if change.get("eta") is not None:
                parts.append(f"zostało {human_time(change['eta'])}")
            self._status("  ·  ".join(parts) + self.quality_text, st.MUTED)
        elif state == CONVERTING:
            step = STEPS.get(change.get("step", ""), "Konwersja…").format(fmt=FORMATS[self.job.fmt].label)
            self._status(step, st.MUTED)
        elif state == DONE:
            files = [f for f in change.get("files", self.job.files) if f.exists()]
            size = sum(f.stat().st_size for f in files)
            what = films(len(files)) if self.job.playlist else human_size(size)
            note = "  ·  część filmów się nie pobrała" if change.get("partial") else ""
            self._status(f"Gotowe  ·  {what}{note}", st.ERROR if note else st.OK)
            self.bar.configure(progress_color=st.OK)
            self.bar.set(1)
            self.button.configure(text="Pokaż")
        elif state == ERROR:
            self._status(change.get("error") or self.job.error, st.ERROR)
            self.bar.set(0)
            self.button.configure(text="Ponów")
        elif state == CANCELLED:
            self._status("Anulowano", st.DIM)
            self.bar.set(0)
            self.button.configure(text="Ponów")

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
                self._status("Anulowanie…", st.DIM)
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
        self._update_release: Optional[updates.Release] = None
        self._update_skipped = ""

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
        self.tagline = st.label(head, "MP3 · MP4 · OGG · WAV z YouTube", 11, st.DIM, mono_font=True)
        self.tagline.pack(side="right")
        # pigułka „nowa wersja” w miejscu podpisu: pokazywana dopiero, gdy GitHub ma nowsze wydanie
        self.update_bar = ctk.CTkFrame(head, fg_color=st.RED_SOFT, border_width=1, border_color=st.RED_LINE,
                                       corner_radius=15, bg_color=st.BG)
        self.update_text = ctk.CTkLabel(self.update_bar, text="", font=st.ctk_font(11, mono_font=True),
                                        text_color=st.TEXT, height=22)
        self.update_text.pack(side="left", padx=(14, 8), pady=4)
        ctk.CTkButton(self.update_bar, text="Pobierz", command=self._download_update, width=64, height=22,
                      corner_radius=11, fg_color=st.RED, hover_color=st.RED_HOVER, text_color=st.INK,
                      font=st.ctk_font(11, bold=True)).pack(side="left", pady=4)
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
        self.tools_label = st.label(inner, "sprawdzam yt-dlp, ffmpeg i deno…", 11, st.DIM, st.BG2, mono_font=True)
        self.tools_label.pack(side="left", padx=(8, 0))
        st.label(inner, f"↵ pobierz  ·  {MOD_LABEL}1–4 format  ·  {MOD_LABEL}O folder", 11, st.DIM, st.BG2,
                 mono_font=True).pack(side="right")

        body = tk.Frame(self, bg=st.BG)
        body.pack(fill="both", expand=True, padx=30, pady=(18, 16))
        self._build_link(body)
        self._build_format(body)
        self._build_folder(body)
        self._build_queue(body)

    # ---------- aktualizacje ----------

    def _check_updates(self, manual: bool = False) -> None:
        """Pyta GitHuba w tle; wynik odbiera pętla okna (tkinter nie lubi innych wątków)."""
        if manual:
            self.version_label.configure(text="sprawdzam…")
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
                note = "jest nowa wersja" if found else (error or "masz najnowszą wersję")
                self.version_label.configure(text=f"v{__version__} · {note}")
                self.after(5000, lambda: self.version_label.configure(text=f"v{__version__}"))
            else:
                self.after(UPDATE_EVERY_MS, self._check_updates)

        self.after(300, poll)

    def _show_update(self, release: updates.Release) -> None:
        self._update_release = release
        self.update_text.configure(text=f"Nowa wersja {release.version}")
        self.tagline.pack_forget()
        self.update_bar.pack(side="right")

    def _hide_update(self) -> None:
        self.update_bar.pack_forget()
        self.tagline.pack(side="right")

    def _download_update(self) -> None:
        if self._update_release:
            webbrowser.open(self._update_release.download_url)
        self._hide_update()

    def _skip_update(self) -> None:
        if self._update_release:
            self._update_skipped = self._update_release.version
        self._hide_update()

    def _build_link(self, body: tk.Frame) -> None:
        frame, _ = st.section_label(body, "01", "LINK Z YOUTUBE")
        frame.pack(fill="x")
        row = tk.Frame(body, bg=st.BG)
        row.pack(fill="x", pady=(10, 0))
        self.entry = ctk.CTkEntry(row, textvariable=self.url_var, height=46, corner_radius=23, border_width=1,
                                  fg_color=st.PANEL, border_color=st.LINE2, text_color=st.TEXT,
                                  placeholder_text="Wklej link do filmu albo playlisty…",
                                  placeholder_text_color=st.DIM, font=st.ctk_font(14))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _e: self.download())
        self.entry.bind("<Escape>", lambda _e: self.url_var.set(""))
        self.entry.bind("<FocusIn>", lambda _e: self.entry.configure(border_color=st.RED), add="+")
        self.entry.bind("<FocusOut>", lambda _e: self.entry.configure(border_color=st.LINE2), add="+")
        st.ghost_button(row, "Wklej", self.paste, width=92, height=46, size=14).pack(side="left", padx=(10, 0))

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
        self.whole_switch = st.switch(text, "Cała playlista", self.whole_var, self._whole_changed, bg=st.PANEL)
        self._preview_empty()

    def _build_format(self, body: tk.Frame) -> None:
        frame, _ = st.section_label(body, "02", "FORMAT I JAKOŚĆ")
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
        self.tags_switch = st.switch(options, "Okładka i tagi", self.tags_var, self._options_changed)
        self.compat_switch = st.switch(options, "Zgodne MP4 (H.264 + AAC)", self.compat_var, self._options_changed)

    def _build_folder(self, body: tk.Frame) -> None:
        frame, _ = st.section_label(body, "03", "ZAPISZ W")
        frame.pack(fill="x", pady=(22, 0))
        row = tk.Frame(body, bg=st.BG)
        row.pack(fill="x", pady=(10, 0))
        self.folder_label = st.label(row, "", 13, st.TEXT, mono_font=True, anchor="w")
        self.folder_label.pack(side="left", fill="x", expand=True)
        self.download_button = st.primary_button(row, "Pobierz", self.download, width=150, height=44)
        self.download_button.pack(side="right")
        st.ghost_button(row, "Otwórz", lambda: reveal(self.settings.folder_path()), width=84,
                        height=34).pack(side="right", padx=(0, 16))
        st.ghost_button(row, "Zmień…", self.choose_folder, width=84, height=34).pack(side="right", padx=(0, 8))
        self._show_folder()

    def _build_queue(self, body: tk.Frame) -> None:
        frame, _ = st.section_label(body, "04", "POBIERANE")
        frame.pack(fill="x", pady=(22, 0))
        self.clear_button = st.ghost_button(frame.row, "Wyczyść gotowe", self.clear_finished, width=124,
                                            height=26, size=11)
        self.clear_button.pack(side="right")
        self.list = ctk.CTkScrollableFrame(body, fg_color=st.BG, corner_radius=0,
                                           scrollbar_button_color=st.LINE2, scrollbar_button_hover_color=st.DIM)
        self.list.pack(fill="both", expand=True, pady=(10, 0))
        self.empty = tk.Frame(self.list, bg=st.BG)
        st.sparkle(self.empty, 48, bg=st.BG).pack(pady=(18, 8))
        st.label(self.empty, "Tu pojawią się pobierane pliki.", 13, st.DIM).pack()
        st.label(self.empty, "Możesz dodać kilka linków, pobiorą się po kolei.", 12, st.DIM).pack(pady=(2, 0))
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
        if not text:
            self.link = None
            self._preview_empty()
            return
        link = parse(text)
        if link != self.link:
            self.whole_var.set(bool(link and link.is_playlist_only))
        self.link = link
        if not link:
            self._preview_message("To nie wygląda na link do YouTube.",
                                  "Skopiuj adres filmu z paska przeglądarki albo przycisku Udostępnij.", error=True)
            return
        self._preview_message("Sprawdzam link…", link.url)
        self._fetch_job = self.after(350, self._fetch)

    def _whole_changed(self) -> None:
        self.info = None
        self.info_request += 1
        self._preview_message("Sprawdzam link…", self.link.with_playlist(self.whole_var.get()) if self.link else "")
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
            meta.insert(0, f"Playlista · {films(info.count)}")
        elif info.duration:
            meta.append(human_time(info.duration))
        self.preview_title.configure(text=shorten(info.title, 110), fg=st.TEXT)
        self.preview_meta.configure(text="  ·  ".join(meta), fg=st.DIM)
        image = None
        if info.thumbnail:
            try:
                from PIL import Image, ImageOps

                picture = ImageOps.fit(Image.open(io.BytesIO(info.thumbnail)).convert("RGB"),
                                       (THUMB[0] * 2, THUMB[1] * 2))
                image = ctk.CTkImage(picture, size=THUMB)
            except Exception:
                image = None
        self._set_thumb(image)
        self._update_whole_switch()

    def _preview_empty(self) -> None:
        self._preview_message("Wklej link, a tu pojawi się podgląd.",
                              "youtube.com/watch?v=…  ·  youtu.be/…  ·  shorts  ·  playlisty")

    def _preview_message(self, title: str, meta: str, error: bool = False) -> None:
        self.preview_title.configure(text=title, fg=st.ERROR if error else st.MUTED)
        self.preview_meta.configure(text=shorten(meta, 90), fg=st.DIM)
        self._set_thumb(None)
        self._update_whole_switch()

    def _set_thumb(self, image: Optional[ctk.CTkImage]) -> None:
        self._thumb_image = image  # referencja, żeby obrazek nie zniknął
        self.thumb.configure(image=image)  # type: ignore[arg-type]
        if image is None:
            self.thumb.configure(text="▶", text_color=st.LINE2, font=st.ctk_font(26))
        else:
            self.thumb.configure(text="")

    def _update_whole_switch(self) -> None:
        if self.link and self.link.playlist_id and not self.link.is_playlist_only:
            self.whole_switch.pack(anchor="w", pady=(10, 0))
        else:
            self.whole_switch.pack_forget()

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
        self.hint.configure(text=spec.hint)
        self.tags_switch.pack_forget()
        self.compat_switch.pack_forget()
        if spec.tags:
            self.tags_switch.pack(side="left")
        if key == "mp4":
            self.compat_switch.pack(side="left", padx=(22, 0))

    def _pick_quality(self, quality: str) -> None:
        self.settings.qualities[self.settings.format] = quality
        self.settings.save()

    def _options_changed(self) -> None:
        self.settings.compatible = bool(self.compat_var.get())
        self.settings.tags = bool(self.tags_var.get())
        self.settings.save()

    def choose_folder(self) -> None:
        chosen = filedialog.askdirectory(parent=self, initialdir=str(self.settings.folder_path()),
                                         title="Gdzie zapisywać pobrane pliki?")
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
            self._preview_message("Najpierw wklej link do filmu z YouTube.",
                                  "Skopiuj adres z przeglądarki i kliknij Wklej.", error=True)
            self._focus_entry()
            return
        whole = bool(self.whole_var.get() and link.playlist_id)
        fmt = self.settings.format
        title = self.info.title if self.info else ""
        job = Job(url=link.with_playlist(whole), fmt=fmt, quality=self.settings.quality(fmt) or None,
                  folder=self.settings.folder_path(), playlist=whole, compatible=self.settings.compatible,
                  tags=self.settings.tags, title=title)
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
                  compatible=old.compatible, tags=old.tags, title=old.title)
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
        parts = [f"yt-dlp {ytdlp}" if ytdlp else "yt-dlp ✗", "ffmpeg ✓" if ffmpeg else "ffmpeg ✗ (brak konwersji)",
                 "deno ✓" if deno else "deno ✗ (mniej formatów)"]
        self.events.put(("tools", 0, (bool(ytdlp and ffmpeg and deno), "  ·  ".join(parts))))

    def close(self) -> None:
        active = [r for r in self.rows.values() if not r.finished()]
        if active and not ConfirmDialog.ask(
                self, "Przerwać pobieranie?",
                f"W kolejce i w trakcie: {films(len(active))}. Niedokończone pliki zostaną usunięte.",
                "Przerwij i zamknij"):
            return
        for row in active:
            row.job.cancel.set()
        self.downloader.stop()
        self.downloader.join(10)
        self.settings.save()
        self.destroy()


def run() -> None:
    load_fonts()
    st.apply_theme()
    app = App()
    app.mainloop()
