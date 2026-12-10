"""Okno aplikacji Downloadly (customtkinter).

customtkinter wczytujemy dopiero w run(), żeby sam import pakietu był lekki.
"""

from __future__ import annotations


def run() -> None:
    from .app import run as run_app

    run_app()
