"""Sprawdzanie aktualizacji: pyta GitHuba o najnowsze wydanie i porównuje je z wersją aplikacji.

Wysyła jedno zapytanie do api.github.com (bez żadnych danych o użytkowniku). Gdy nie ma
internetu albo GitHub nie odpowiada, aplikacja działa dalej, jakby nic się nie stało.
Automatyczne sprawdzanie przy starcie wyłącza zmienna środowiskowa SMILEYY_NO_UPDATE_CHECK=1.
"""

from __future__ import annotations

import json
import os
import platform
import re
import ssl
import sys
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Optional

OWNER = "SmileyyPK"
API = "https://api.github.com/repos/{owner}/{repo}/releases/latest"
DISABLE_ENV = "SMILEYY_NO_UPDATE_CHECK"


class UpdateError(Exception):
    """Błąd z czytelnym opisem po polsku."""


@dataclass(frozen=True)
class Release:
    version: str        # np. "1.2.0"
    page_url: str       # strona wydania na GitHubie
    download_url: str   # plik dla tego systemu albo strona wydania, gdy go brak
    notes: str = ""


def parse_version(text: str) -> tuple[int, ...]:
    """'v1.2.10' -> (1, 2, 10). Tekst bez liczb daje pustą krotkę."""
    match = re.match(r"\s*v?(\d+(?:\.\d+)*)", text or "")
    return tuple(int(part) for part in match.group(1).split(".")) if match else ()


def is_newer(latest: str, current: str) -> bool:
    new, old = parse_version(latest), parse_version(current)
    if not new or not old:
        return False
    width = max(len(new), len(old))
    return new + (0,) * (width - len(new)) > old + (0,) * (width - len(old))


def asset_name(app: str, system: Optional[str] = None, machine: Optional[str] = None) -> str:
    """Nazwa pliku w Releases dla tego komputera, np. 'Schowek-macOS-AppleSilicon.zip'."""
    system = system or sys.platform
    if system.startswith("win"):
        return f"{app}-Windows.exe"
    machine = (machine or platform.machine()).lower()
    if system == "darwin" and machine in ("x86_64", "amd64") and _translated():
        machine = "arm64"  # wersja Intel pod Rosettą: proponujemy natywną
    arch = "AppleSilicon" if machine in ("arm64", "aarch64") else "Intel"
    return f"{app}-macOS-{arch}.zip"


def _translated() -> bool:
    """Czy proces x86_64 działa pod Rosettą na Macu z Apple Silicon."""
    try:
        import subprocess
        out = subprocess.run(["sysctl", "-n", "sysctl.proc_translated"], capture_output=True,
                             text=True, timeout=2).stdout.strip()
        return out == "1"
    except Exception:
        return False


def _ssl_context() -> ssl.SSLContext:
    try:  # spakowana aplikacja nie zawsze widzi systemowe certyfikaty
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _open(request, timeout):
    return urllib.request.urlopen(request, timeout=timeout, context=_ssl_context())


def fetch_latest(repo: str, app: str, opener: Callable = _open, timeout: float = 8) -> Release:
    """Najnowsze wydanie repozytorium SmileyyPK/<repo>."""
    request = urllib.request.Request(API.format(owner=OWNER, repo=repo), headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{app}-update-check",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    try:
        with opener(request, timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise UpdateError("Na GitHubie nie ma jeszcze żadnego wydania.") from error
        if error.code in (403, 429):
            raise UpdateError("GitHub chwilowo ograniczył liczbę zapytań. Spróbuj później.") from error
        raise UpdateError(f"GitHub odpowiedział błędem {error.code}.") from error
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        raise UpdateError("Brak połączenia z GitHubem. Sprawdź internet.") from error

    tag = str(data.get("tag_name") or "")
    if not parse_version(tag):
        raise UpdateError("GitHub zwrócił wydanie bez numeru wersji.")
    page = str(data.get("html_url") or f"https://github.com/{OWNER}/{repo}/releases/latest")
    wanted = asset_name(app)
    download = next((str(a.get("browser_download_url")) for a in data.get("assets") or []
                     if a.get("name") == wanted and a.get("browser_download_url")), page)
    return Release(version=tag.lstrip("vV"), page_url=page, download_url=download,
                   notes=str(data.get("body") or "").strip())


def check(repo: str, app: str, current: str, opener: Callable = _open) -> Optional[Release]:
    """Nowsze wydanie albo None, gdy masz najnowszą wersję. Błędy sieci rzuca jako UpdateError."""
    release = fetch_latest(repo, app, opener=opener)
    return release if is_newer(release.version, current) else None


def auto_check_allowed() -> bool:
    """Automatycznie sprawdzamy tylko w spakowanej aplikacji (nie w testach i przy pracy nad kodem)."""
    if os.environ.get(DISABLE_ENV, "").strip() not in ("", "0"):
        return False
    return bool(getattr(sys, "frozen", False))


def check_in_background(repo: str, app: str, current: str,
                        on_result: Callable[[Optional[Release], Optional[str]], None],
                        delay: float = 0.0, opener: Callable = _open) -> threading.Thread:
    """Sprawdza w osobnym wątku i woła on_result(wydanie_albo_None, błąd_albo_None).

    on_result działa w wątku roboczym: interfejs musi sam przenieść wynik do głównego wątku.
    """
    def work() -> None:
        if delay:
            threading.Event().wait(delay)
        try:
            result, error = check(repo, app, current, opener=opener), None
        except UpdateError as exc:
            result, error = None, str(exc)
        except Exception as exc:  # aktualizacje nie mogą nigdy wyłożyć aplikacji
            result, error = None, f"Nie udało się sprawdzić aktualizacji ({exc.__class__.__name__})."
        try:
            on_result(result, error)
        except Exception:
            pass

    thread = threading.Thread(target=work, name="update-check", daemon=True)
    thread.start()
    return thread
