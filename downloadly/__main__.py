"""Uruchomienie ze źródeł: python -m downloadly"""

import sys

from . import __version__


def main() -> None:
    if "--version" in sys.argv[1:]:
        print(f"Downloadly {__version__}")
        return
    from .gui import run

    run()


if __name__ == "__main__":
    main()
