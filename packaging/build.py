"""Buduje wersję do pobrania: macOS (.app w .zip) albo Windows (.exe).

Użycie (z katalogu głównego repozytorium):
    pip install -r requirements.txt pyinstaller pillow
    python packaging/build.py                # platforma wykrywana automatycznie
    python packaging/build.py macOS-Intel    # własna nazwa platformy w nazwie pliku

Wynik trafia do dist/upload/, np. Downloadly-macOS-AppleSilicon.zip albo Downloadly-Windows.exe.
ffmpeg (z pakietu imageio-ffmpeg) i deno (z pakietu deno) trafiają do paczki jako tools/ffmpeg i tools/deno,
w wersji dla procesora, na którym budujesz.
Na GitHubie robi to automatycznie workflow .github/workflows/release.yml
po wypchnięciu tagu wersji, np. `git tag v1.0.1 && git push --tags`.
"""
from __future__ import annotations

import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

# --- ustawienia tej aplikacji ------------------------------------------------
APP_NAME = "Downloadly"
ENTRY = "packaging/entry.py"
BUNDLE_ID = "pl.smileyy.downloadly"
WINDOWED = True
MENU_BAR_APP = False
# Czcionki, ikony i motyw customtkintera muszą trafić do paczki (ścieżki bezwzględne, bo --specpath build).
_ASSETS = Path(__file__).resolve().parent.parent / "downloadly" / "assets"
_TOOLS = Path(__file__).resolve().parent.parent / "build" / "tools"
EXTRA_ARGS = ['--collect-data', 'customtkinter', '--collect-data', 'yt_dlp_ejs',
              '--add-data', f'{_ASSETS}{os.pathsep}downloadly/assets',
              '--add-binary', f'{_TOOLS}{os.pathsep}tools',
              # ffmpeg i deno dodajemy sami (wyżej), więc bez pakietów, które je przynoszą drugi raz
              '--exclude-module', 'imageio_ffmpeg', '--exclude-module', 'deno']
MAC_ARGS: list = []
WIN_ARGS: list = []
MAC_PLIST = {
    "NSDownloadsFolderUsageDescription": "Downloadly zapisuje pobrane pliki w folderze Pobrane.",
    "NSDesktopFolderUsageDescription": "Downloadly zapisuje pobrane pliki w wybranym folderze.",
    "NSDocumentsFolderUsageDescription": "Downloadly zapisuje pobrane pliki w wybranym folderze.",
}
# -----------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
UPLOAD = DIST / "upload"
IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"


def version() -> str:
    ref = os.environ.get("GITHUB_REF_NAME", "")
    if ref.startswith("v"):
        return ref[1:]
    match = re.search(r'__version__ = "([^"]+)"', (ROOT / "downloadly" / "__init__.py").read_text("utf-8"))
    return match.group(1) if match else "1.0.0"


def default_platform() -> str:
    if IS_WIN:
        return "Windows"
    if IS_MAC:
        return "macOS-AppleSilicon" if platform.machine() == "arm64" else "macOS-Intel"
    return "Linux"


def run(cmd, **kwargs) -> None:
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT, **kwargs)


def bundle_tools() -> None:
    """Kopiuje ffmpeg i deno do build/tools (stąd --add-binary bierze je do paczki)."""
    import deno
    import imageio_ffmpeg

    _TOOLS.mkdir(parents=True, exist_ok=True)
    exe = ".exe" if IS_WIN else ""
    for name, source in (("ffmpeg", imageio_ffmpeg.get_ffmpeg_exe()), ("deno", deno.find_deno_bin())):
        target = _TOOLS / f"{name}{exe}"
        shutil.copy2(source, target)
        target.chmod(0o755)
        print(f"{name}: {source} ({target.stat().st_size / 1e6:.0f} MB)", flush=True)


def smoke_test(binary: Path) -> None:
    """Uruchamia spakowaną aplikację w trybie testu: sprawdza, czy ma wszystkie moduły."""
    env = dict(os.environ, SMOKE_TEST="1")
    run([binary], env=env, timeout=180)
    print("Test spakowanej aplikacji: OK", flush=True)


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else default_platform()
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.rmtree(ROOT / "build", ignore_errors=True)
    UPLOAD.mkdir(parents=True)
    # wersja z tagu trafia do aplikacji (okno i sprawdzanie aktualizacji)
    (ROOT / "downloadly" / "_build_version.py").write_text(f'VERSION = "{version()}"\n', encoding="utf-8")
    bundle_tools()

    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--name", APP_NAME, "--icon", ROOT / "packaging" / "icon.png",
            "--specpath", ROOT / "build", *EXTRA_ARGS,
            "--windowed" if WINDOWED else "--console"]
    if IS_MAC:
        args += ["--osx-bundle-identifier", BUNDLE_ID, *MAC_ARGS]
        if not WINDOWED:
            args.append("--onefile")
    else:
        args += ["--onefile", *WIN_ARGS]
    run(args + [ROOT / ENTRY])

    if IS_MAC and WINDOWED:
        app = DIST / f"{APP_NAME}.app"
        smoke_test(app / "Contents" / "MacOS" / APP_NAME)
        plist_path = app / "Contents" / "Info.plist"
        info = plistlib.loads(plist_path.read_bytes())
        info.update({"CFBundleShortVersionString": version(), "CFBundleVersion": version(),
                     "NSHighResolutionCapable": True, **MAC_PLIST})
        if MENU_BAR_APP:
            info["LSUIElement"] = True
        plist_path.write_bytes(plistlib.dumps(info))
        # Po zmianie Info.plist trzeba podpisać ponownie (podpis lokalny, ad-hoc).
        run(["xattr", "-cr", app])
        run(["codesign", "--force", "--deep", "--sign", "-", app])
        out = UPLOAD / f"{APP_NAME}-{target}.zip"
        run(["ditto", "-c", "-k", "--norsrc", "--keepParent", app, out])
    elif IS_MAC:
        binary = DIST / APP_NAME
        smoke_test(binary)
        run(["codesign", "--force", "--sign", "-", binary])
        out = UPLOAD / f"{APP_NAME}-{target}.zip"
        run(["ditto", "-c", "-k", "--norsrc", binary, out])
    else:
        exe = DIST / f"{APP_NAME}.exe"
        smoke_test(exe)
        out = UPLOAD / f"{APP_NAME}-{target}.exe"
        shutil.copy2(exe, out)
    print(f"\nGotowe: {out}  ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
