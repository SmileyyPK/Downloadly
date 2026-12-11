"""Uruchomienie ze źródeł: python -m downloadly"""

import sys

from . import __version__


def main() -> None:
    if "--version" in sys.argv[1:]:
        print(f"Downloadly {__version__}")
        return
    from .hub import parse

    hub = parse(sys.argv[1:])  # SmileyyHub: --settings, --language en|pl
    if hub.language:
        from .settings import Settings

        settings = Settings.load()
        settings.language = hub.language
        settings.save()
    from .gui import run

    run(open_settings=hub.settings)


if __name__ == "__main__":
    main()
