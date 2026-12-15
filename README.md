<p align="center">
  <img src="assets/icon.svg" width="128" height="128" alt="Downloadly icon">
</p>

<h1 align="center">Downloadly</h1>

<p align="center">
  <b>Videos and music from YouTube as MP3, MP4, OGG or WAV, on macOS and Windows.</b><br>
  Paste a link or type what you're looking for, pick a format and quality, click Download.<br>
  The whole thing or just a clip, with .srt subtitles and normalized volume. Conversion happens on your computer.
</p>

<p align="center">
  <a href="https://github.com/SmileyyPK/Downloadly/releases/latest"><img src="https://img.shields.io/github/v/release/SmileyyPK/Downloadly?label=release&color=ff2a3d" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%2B%20Intel-111?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/yt--dlp-%2B%20ffmpeg-ff2a3d" alt="yt-dlp and ffmpeg">
  <img src="https://img.shields.io/badge/customtkinter-5.2-333" alt="customtkinter">
  <a href="https://github.com/SmileyyPK/Downloadly/actions/workflows/tests.yml"><img src="https://github.com/SmileyyPK/Downloadly/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://smileyypk.github.io/"><b>smileyypk.github.io</b></a> · all my apps in one place
</p>

---

## At a glance

| Format | What you get | Quality options |
|:---:|---|---|
| **MP3** | music that plays everywhere (phone, car, old player) | 320 · 256 · **192** · 128 kb/s |
| **MP4** | video with sound, H.264 + AAC by default, so any player opens it | Max · **1080p** · 720p · 480p · 360p |
| **OGG** | audio in the open Vorbis format (games, Linux, Firefox) | 256 · **192** · 128 kb/s |
| **WAV** | uncompressed audio for editing and music software | lossless (about 10 MB per minute) |

| Extra | How to turn it on | For |
|---|---|:---:|
| 🔎 **Search without a link** | type e.g. `lofi hip hop` and press ↵ → pick a video from the list | all |
| ✂️ **Only a clip** (from–to) | switch under the preview, e.g. from `1:05` to `1:45` | all |
| 💬 **.srt subtitles next to the video** | switch **Subtitles .srt (PL, EN)** | MP4 |
| 🔊 **Volume normalization** | switch **Normalize volume** (-14 LUFS) | MP3 · OGG · WAV |
| 🌐 **Language** | **English / Polski** switch in the window header | – |

Everything comes in one download: ffmpeg (conversion) and deno (needed for YouTube) are already inside,
nothing else to install. Add links one after another and they download in order.

## Contents

- [✨ Features](#-features)
- [📥 Download](#-download)
- [First launch](#first-launch)
- [How to use](#how-to-use)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Settings](#settings)
- [Privacy and security](#privacy-and-security)
- [Troubleshooting](#troubleshooting)
- [Build from source](#build-from-source)
- [Architecture](#architecture)
- [Releasing a new version](#releasing-a-new-version)
- [Uninstall](#uninstall)
- [License](#license)

## ✨ Features

| | Feature | Description |
|:---:|---|---|
| 🎵 | **4 formats** | MP3, MP4, OGG and WAV, each with a choice of quality |
| 🔎 | **Search without a link** | type what you're looking for (e.g. “lofi hip hop”) and get 12 results with thumbnail, channel, length and view count |
| ✂️ | **From–to clip** | just the chorus or one scene instead of the whole video; only that piece is downloaded, cut frame-accurately |
| 💬 | **.srt subtitles** | with MP4, saves `Title.pl.srt` / `Title.en.srt` next to the video (uploader's subtitles first, then automatic ones) |
| 🔊 | **Volume normalization** | MP3, OGG and WAV through the ffmpeg `loudnorm` filter at -14 LUFS, so tracks from different channels play equally loud |
| 👀 | **Preview before downloading** | thumbnail, title, channel and length right after pasting a link |
| 📋 | **Link pastes itself** | come back to the window with a YouTube link on the clipboard and an empty field? The link is already there |
| 🔗 | **Any kind of link** | `youtube.com/watch`, `youtu.be`, Shorts, YouTube Music, finished live streams, playlists |
| 📚 | **Whole playlists** | “Whole playlist” switch; files go to a folder named after the playlist and are numbered |
| ⏱️ | **Queue** | several links at once, downloaded one by one; progress, speed and time left |
| ✋ | **Cancel** | a cancelled download cleans up its unfinished files |
| 🖼️ | **Cover art and tags** | in MP3, MP4 and OGG, saves the thumbnail as cover art plus title, artist and chapters |
| 🎬 | **Compatible MP4** | H.264 + AAC instead of AV1/VP9 by default, so the video opens in QuickTime, Windows Media and on a TV |
| 💡 | **Clear error messages** | “This is a private video”, “Age-restricted video”, “No internet connection”… |
| 🌐 | **English or Polish** | English by default; switch to **Polski** in the window header (applies after a restart) |
| 🔔 | **Update notice** | On start it checks GitHub for a new version (and with it a new yt-dlp). If there is one, **Update now** appears in the header: the app downloads it, checks it, replaces itself and opens again. Click the version number to check right away. |
| 🌑 | **Black-and-red look** | like the [smileyypk.github.io](https://smileyypk.github.io) site |

## 📥 Download

The ready-made app is in [Releases](https://github.com/SmileyyPK/Downloadly/releases/latest)
and on [smileyypk.github.io](https://smileyypk.github.io):

| System | File |
|---|---|
| macOS – Apple Silicon (M1 and newer) | [Downloadly-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/Downloadly/releases/latest/download/Downloadly-macOS-AppleSilicon.zip) |
| macOS – Intel | [Downloadly-macOS-Intel.zip](https://github.com/SmileyyPK/Downloadly/releases/latest/download/Downloadly-macOS-Intel.zip) |
| Windows 10 and 11 (64-bit) | [Downloadly-Windows.exe](https://github.com/SmileyyPK/Downloadly/releases/latest/download/Downloadly-Windows.exe) |

Not sure which processor your Mac has?  menu → **About This Mac**: “Apple M…” is Apple Silicon, “Intel” is Intel.

**macOS:** unzip and drag `Downloadly.app` to the **Applications** folder.
**Windows:** download `Downloadly-Windows.exe` and run it. It's a single file, no installer.

## First launch

**macOS.** The app isn't signed with a paid Apple certificate, so macOS won't open it the first time.
Go to **System Settings → Privacy & Security**, scroll down and click **Open Anyway**. When you save
files to Downloads, macOS asks once for access to that folder.

**Windows.** A blue **“Windows protected your PC”** window may appear. Click
**More info → Run anyway**. The first launch takes a few seconds longer because the program
unpacks ffmpeg and deno to a temporary folder.

When everything is ready, the window footer shows a green dot and `yt-dlp … · ffmpeg ✓ · deno ✓`.

## How to use

1. Copy the video link (browser address bar or **Share → Copy link** in the YouTube app).
   No link? Type what you're looking for into the field and go to [search](#search-without-a-link).
2. Go back to Downloadly. The link pastes itself; if not, click **Paste** or press ⌘V / Ctrl+V.
3. A moment later the preview appears: thumbnail, title, channel and length.
4. Choose the **format** and **quality** (remembered for next time).
5. Click **Download** or press Enter. The file appears in the **Downloads** list.

Each file in the list has a button:

| State | Button | What it does |
|---|---|---|
| queued / downloading | **Cancel** | stops and deletes unfinished files |
| done | **Show** | opens Finder / Explorer with the file selected |
| error / cancelled | **Retry** | adds the same download again |

**Clear finished** removes completed entries from the list (the files stay on disk).

**Playlists.** A link to a playlist itself (`youtube.com/playlist?list=…`) downloads all of it. When the
link points to a video in a playlist (`watch?v=…&list=…`), a **Whole playlist** switch appears under the
preview: off downloads just that video. Playlist files go to a folder named after it, e.g.
`Downloads/My playlist/01. Title.mp3`. Videos that can't be downloaded (private, removed) are skipped,
and the list shows “some videos failed to download”. “Mix” lists (`list=RD…`) are treated as a single
video, because YouTube generates them endlessly.

A file that's already in the folder isn't downloaded a second time.

### Search without a link

Type text instead of a link, e.g. `lofi hip hop`, and press **↵** (or **Download**). A window opens
with the top 12 YouTube results: thumbnail, title, channel, length and view count.
Click a video (or pick it with **↑ ↓** and **↵**) and its link goes into the field with the usual preview.
Live streams are skipped. **Esc** closes the results window.

### Only a clip

Under the preview of a single video, turn on **Only a clip** and enter the start and end, e.g. from `1:05`
to `1:45`. Enter times as `m:ss`, `h:mm:ss` or in seconds (`90`); an empty “to” means the end of the
video. Only that piece is downloaded (yt-dlp `--download-sections`), and ffmpeg cuts it exactly at the
given point, not at the nearest keyframe. The file name gets the times appended, e.g.
`Title (1.05-1.45).mp3`, so it won't overwrite the full track. Clips work with all formats,
but not with a whole playlist. A wrong time (end before start, beyond the video length) is shown
under the fields before anything is downloaded.

### .srt subtitles (MP4)

With MP4, turn on **Subtitles .srt (PL, EN)**. Next to the video you'll get `Title.pl.srt` and `Title.en.srt`,
which VLC, IINA, TVs and any editing program can open. Subtitles added by the uploader come first;
if there are none, Downloadly takes YouTube's automatic subtitles in that language.
It doesn't download automatic translations (e.g. Polish from English), because they're poor and YouTube
blocks them quickly. The list shows `Done · 12.3 MB · subtitles EN, PL`, and when the video has no
subtitles in those languages: `no PL/EN subtitles`. Set other languages in the settings file (`"sub_langs": ["pl", "en", "de"]`).

### Volume normalization (MP3, OGG, WAV)

**Normalize volume** runs the audio through the ffmpeg filter
`loudnorm=I=-14:TP=-1.5:LRA=11`: average loudness -14 LUFS (like streaming services),
peaks at most -1.5 dBTP. A quiet interview and a loud music video then play at the same level,
without reaching for the volume knob between tracks. The filter runs in the same pass as the conversion,
so it doesn't slow down the download or add another quality loss.

## Keyboard shortcuts

| Action | macOS | Windows |
|---|:---:|:---:|
| Download (or search when the field holds text) | **↵** or **⌘↵** | **Enter** or **Ctrl+Enter** |
| Search results: select / open / close | **↑ ↓** · **↵** · **Esc** | **↑ ↓** · **Enter** · **Esc** |
| Format MP3 / MP4 / OGG / WAV | **⌘1** – **⌘4** | **Ctrl+1** – **Ctrl+4** |
| Change folder | **⌘O** | **Ctrl+O** |
| Go to the link field | **⌘L** | **Ctrl+L** |
| Clear the link field | **Esc** | **Esc** |

## Settings

You set everything in the window, and Downloadly remembers it right away:

| Setting | Default | Description |
|---|:---:|---|
| Language | English | **English / Polski** switch in the window header; the window changes language after a restart |
| Format | MP3 | the last one chosen |
| Quality | MP3/OGG 192 kb/s, MP4 1080p | separately for each format |
| Cover art and tags | on | thumbnail as cover art, title, artist, chapters (not for WAV) |
| Compatible MP4 (H.264 + AAC) | on | turn off if you want 1440p/4K: YouTube only offers them in VP9/AV1 |
| Subtitles .srt (MP4) | off | subtitles next to the video; languages from `sub_langs` in the settings file (default `["pl", "en"]`) |
| Normalize volume (MP3/OGG/WAV) | off | `loudnorm` to -14 LUFS during conversion |
| Folder | Downloads | **Change…** picks another one, **Open** shows it in Finder/Explorer |

The from–to clip isn't remembered: it applies to one video and is cleared after clicking **Download**.

Settings file: macOS `~/Library/Application Support/Downloadly/settings.json`,
Windows `%APPDATA%\Downloadly\settings.json`. The language is stored as `"language": "en"` or `"pl"`;
a settings file without it means English.

**Started from [SmileyyHub](https://github.com/SmileyyPK/SmileyyHub).** The hub passes `--language en|pl`
(saved like the switch in the header) and, for **Open full settings**, `--settings`: the window comes to the
front and the **Format** and **Folder** sections flash red. Both arguments also work from a terminal.

**MP4 quality is an upper limit.** If the video isn't available in 1080p, the next lower quality is downloaded.
“Max” takes the best available (with “Compatible MP4” on, the best in H.264, usually 1080p).

## Privacy and security

- 🌐 **Connects to YouTube** for video information, the thumbnail and the file itself, and to `api.github.com` only
  to check whether there's a new version of the app (without any of your data). No accounts, analytics or
  servers of its own. Turn off automatic update checks with the variable `SMILEYY_NO_UPDATE_CHECK=1`.
- 🔐 **No sign-in.** The app never asks for a password or browser cookies. It won't download private,
  members-only or age-restricted videos.
- 💻 **Local conversion.** ffmpeg runs on your computer, files are never uploaded anywhere.
- 🧩 **deno** only runs the yt-dlp script that reads file addresses from YouTube, without network or disk access.
- ⚖️ **Only download what you have the right to**: your own videos, freely licensed content (e.g. Creative Commons)
  or content for legally permitted use. YouTube's Terms of Service restrict downloading; responsibility for
  how it's used lies with the user.

## Troubleshooting

<details>
<summary><b>“YouTube is temporarily blocking downloads from this network”</b></summary>

YouTube sometimes asks you to confirm you're not a bot, usually after many downloads in a short
time or on company networks and VPNs. Wait a few minutes or try from another network.
</details>

<details>
<summary><b>Downloading suddenly stopped working for all videos</b></summary>

YouTube changes its site every now and then, and yt-dlp has to adapt. Download the latest version of
Downloadly: each release has the newest yt-dlp. When a newer one exists, a **Download** button appears
in the window header (clicking the version number checks right away). The yt-dlp version is shown in the window footer.
</details>

<details>
<summary><b>“subtitles unavailable” or “no PL/EN subtitles”</b></summary>

**no PL/EN subtitles**: the video has no subtitles (not even automatic ones) in those languages. **subtitles unavailable**:
YouTube refused the subtitles themselves (usually “HTTP 429: Too Many Requests” after many downloads). The video
still downloads, just without `.srt`. Paste the same link again in a few minutes: the finished video will be
skipped and only the subtitles will be fetched.
</details>

<details>
<summary><b>The clip is longer than I entered</b></summary>

Check that the end isn't beyond the video length (the field would show an error). For very long
finished live streams, YouTube sometimes reports an approximate length; the downloaded piece may
differ by a second.
</details>

<details>
<summary><b>“This video doesn't have the format you asked for”</b></summary>

Choose another quality or **Max**. For very old videos, turning off “Compatible MP4” also helps.
</details>

<details>
<summary><b>The MP4 isn't 4K even though it is on YouTube</b></summary>

Turn off **Compatible MP4 (H.264 + AAC)** and choose **Max**. YouTube offers 1440p and 4K only in VP9/AV1;
new systems and VLC play them, older players may not.
</details>

<details>
<summary><b>The footer shows a red dot and “ffmpeg ✗” or “deno ✗”</b></summary>

In the downloadable version both programs are inside, so this means the package is damaged or an antivirus
blocked them. Download the app again. When running from source, install the dependencies:
`pip install -r requirements.txt`.
</details>

<details>
<summary><b>The app won't open after downloading on a Mac</b></summary>

Go to **System Settings → Privacy & Security** and click **Open Anyway**. If that
doesn't help, remove the quarantine flag in Terminal:

```bash
xattr -dr com.apple.quarantine /Applications/Downloadly.app
```
</details>

<details>
<summary><b>The window is still in English after choosing Polski</b></summary>

The language applies on the next launch: the header shows “Uruchom ponownie, aby zastosować”.
Quit Downloadly and open it again.
</details>

## Build from source

**Requirements:** Python 3.12 (macOS or Windows).

```bash
git clone https://github.com/SmileyyPK/Downloadly.git
cd Downloadly
python3.12 -m venv ~/venvs/downloadly        # on a Mac, keep the environment outside the Desktop
source ~/venvs/downloadly/bin/activate         # Windows: %USERPROFILE%\venvs\downloadly\Scripts\activate
pip install -r requirements.txt
python -m downloadly                           # run
python -m unittest -v                          # tests
```

`requirements.txt` also installs ffmpeg (`imageio-ffmpeg`) and deno (`deno`) for your system.

**Tests (81)** don't need the internet:

- **links:** all kinds of YouTube addresses, text around the link, playlists, “Mix” lists,
  rejecting fakes (`evil-youtube.com`, `youtube.com.evil.pl`);
- **formats:** yt-dlp options compared with the ones yt-dlp itself builds from command-line flags
  (including `--download-sections`, `--write-subs --convert-subs srt`, `--postprocessor-args` with `loudnorm`);
  subtitle language selection checked with yt-dlp's own function, without `pl-en` translations;
- **downloading:** progress (also for separate video and audio), readable errors, cancelling with file
  cleanup (subtitles too), the queue, subtitles next to the video, retry without subtitles after HTTP 429, search;
- **real conversion:** ffmpeg makes a clip, a local HTTP server serves it, and yt-dlp downloads it
  and saves it as MP3, MP4, OGG and WAV; the 0:01–0:03 clip must be 2 s long, also with `loudnorm`;
- **window:** preview, format and quality choice, queue, retry, cancel, playlists, closing,
  search with picking a result, from–to clip with field errors, subtitle and volume switches, language switch;
- **settings and texts:** saving and loading, a broken file, sizes, times, parsing `m:ss`,
  English and Polish wording (including “film/filmy/filmów” forms), English as the default, the language
  setting surviving a restart, every text present in both languages with matching placeholders.

**Downloadable version:**

```bash
pip install "pyinstaller>=6.10" pillow
python packaging/build.py          # dist/upload/Downloadly-macOS-AppleSilicon.zip or Downloadly-Windows.exe
```

The build ends with a test of the packaged app: it checks fonts, icons, ffmpeg and deno in the package
and converts a clip to MP3 and MP4, then cuts a 2-second piece from it with `loudnorm`. A test with real YouTube:

```bash
SMOKE_TEST=1 SMOKE_TEST_URL="https://www.youtube.com/watch?v=jNQXAC9IVRw" \
  dist/Downloadly.app/Contents/MacOS/Downloadly
```

**The icon** is made by a script: `python scripts/make_icon.py` (SVG, PNG and ICO from one geometry).

## Architecture

```
downloadly/
├── links.py        // recognizes YouTube links (video, Shorts, playlist) and rejects fakes
├── formats.py      // MP3/MP4/OGG/WAV + quality, clip, subtitles, loudnorm → yt-dlp options
├── downloader.py   // background-thread queue, progress, cancel with cleanup, preview, search
├── tools.py        // where ffmpeg and deno are (in the package or from pip packages)
├── selftest.py     // ffmpeg clip + local server: download test without the internet
├── settings.py     // settings in JSON (including the window language)
├── texts.py        // English/Polish texts (t()), sizes, times (including m:ss parsing), readable yt-dlp errors
├── updates.py      // update check (GitHub Releases)
├── selfupdate.py   // one-click update: verified download, swap after quitting, restart
├── gui/
│   ├── app.py      // window: link/search, preview with clip, format, folder, list, language; results window
│   ├── style.py    // colors, buttons, switches in the site's style
│   └── tk_fonts.py // Space Grotesk and JetBrains Mono for this process only
└── assets/         // icons and fonts
packaging/          // PyInstaller: build.py (+ ffmpeg and deno in the package), entry.py (package test)
scripts/make_icon.py
tests/
```

**Downloading.** [yt-dlp](https://github.com/yt-dlp/yt-dlp) reads the list of available files
and downloads the best match. For audio it takes the best audio track, and ffmpeg converts it to
MP3, Vorbis (OGG) or WAV. For MP4 it downloads video and audio separately, and ffmpeg joins them into one file;
“Compatible MP4” sets the selection order `vcodec:h264, res:1080, acodec:aac`. The options are the same as
from `yt-dlp -x --audio-format mp3 --embed-metadata --embed-thumbnail …`, which the tests verify.

**Clip.** The “from–to” fields become yt-dlp `download_ranges`. The download then goes through
ffmpeg (`-ss`/`-t`), which reads only the needed piece from YouTube. `force_keyframes_at_cuts` cuts
precisely: without it the WebM audio track started at 0:00, because ffmpeg jumped back to the start of the
cluster. The intermediate audio file is encoded at 320 kb/s so the later conversion doesn't lose quality.

**Search.** `ytsearch12:<text>` with `extract_flat` returns a list of videos without opening each
of them (one request). Thumbnails load one by one in the background while the results window is already open.

**Subtitles and volume.** Subtitles are `writesubtitles` + `writeautomaticsub` with languages as patterns
(`en`, `en-US`, but not `en-orig` or `pl-en` translations) and conversion to SRT by ffmpeg. If YouTube
refuses the subtitles, the download starts again without them (subtitles come before the video, so nothing downloads twice). Volume is the
`-af loudnorm=… -ar 48000` arguments for the `ExtractAudio` postprocessor (single-pass loudnorm outputs 192 kHz,
so we go back to 48 kHz).

**Why deno.** YouTube protects file addresses with JavaScript puzzles. yt-dlp solves them
with the [yt-dlp-ejs](https://github.com/yt-dlp/ejs) script, which it runs in [deno](https://deno.com) without
network or disk access. Without deno only a few formats remain.

**Threads.** The window (Tk) runs in one thread. Downloading runs in a separate thread that reports progress
through a queue, and the window reads it every 80 ms. Cancelling sets a flag, and the next progress signal
from yt-dlp stops the download and deletes the `.part` files and the downloaded thumbnail.

**Language.** All window texts live in `texts.STRINGS` (`en` and `pl`) and are read with `t("key")`.
The language is read from the settings before the window is built; English is the default.

**Updates.** `updates.py` fetches `releases/latest` from the GitHub API in a separate thread, compares the version number
with the tag the app was built from, and picks the file for your system. When run from source, Downloadly
only checks for updates when you click the version number.

## Releasing a new version

The [`release.yml`](.github/workflows/release.yml) workflow builds the macOS (Apple Silicon and Intel)
and Windows versions after a tag is pushed, tests each package and publishes them in Releases:

```bash
git tag v1.0.1
git push origin v1.0.1
```

The version number comes from the tag. The Apple Silicon version can be built locally from the same tag
(`git worktree add --detach <folder> v1.0.1`, then `GITHUB_REF_NAME=v1.0.1 python packaging/build.py macOS-AppleSilicon`)
and attached with `gh release upload`. It's also worth making a new release when a new yt-dlp comes out
with YouTube fixes.

## Uninstall

**macOS:** delete `Downloadly.app` from **Applications** and the folder `~/Library/Application Support/Downloadly`.

**Windows:** delete `Downloadly-Windows.exe` and the folder `%APPDATA%\Downloadly` (type it into Explorer's address bar).

Downloaded files stay in the folder you chose.

## License

[MIT](LICENSE): you may use, change and distribute this code as long as you keep the author notice.

The downloadable version includes programs by other authors under their licenses:
[yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense), [FFmpeg](https://ffmpeg.org) (GPL, build from
[imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)), [deno](https://github.com/denoland/deno) (MIT)
and [customtkinter](https://github.com/TomSchimansky/CustomTkinter) (MIT).
The [Space Grotesk](https://github.com/floriankarsten/space-grotesk) and
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) fonts are under the SIL Open Font License
(license files in `downloadly/assets/fonts`).

---

<p align="center">Made by <a href="https://smileyypk.github.io">Smileyy</a> · more apps at <a href="https://smileyypk.github.io">smileyypk.github.io</a></p>
