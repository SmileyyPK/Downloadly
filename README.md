<p align="center">
  <img src="assets/icon.svg" width="128" height="128" alt="Ikona Downloadly">
</p>

<h1 align="center">Downloadly</h1>

<p align="center">
  <b>Filmy i muzyka z YouTube jako MP3, MP4, OGG albo WAV, na macOS i Windows.</b><br>
  Wklejasz link albo wpisujesz, czego szukasz, wybierasz format i jakość, klikasz Pobierz.<br>
  Całość albo tylko fragment, z napisami .srt i wyrównaną głośnością. Konwersja dzieje się na Twoim komputerze.
</p>

<p align="center">
  <a href="https://github.com/SmileyyPK/Downloadly/releases/latest"><img src="https://img.shields.io/github/v/release/SmileyyPK/Downloadly?label=wydanie&color=ff2a3d" alt="Najnowsze wydanie"></a>
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%2B%20Intel-111?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Windows 10 i 11">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/yt--dlp-%2B%20ffmpeg-ff2a3d" alt="yt-dlp i ffmpeg">
  <img src="https://img.shields.io/badge/customtkinter-5.2-333" alt="customtkinter">
  <a href="https://github.com/SmileyyPK/Downloadly/actions/workflows/tests.yml"><img src="https://github.com/SmileyyPK/Downloadly/actions/workflows/tests.yml/badge.svg" alt="Testy"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencja-MIT-blue" alt="Licencja MIT"></a>
</p>

<p align="center">
  <a href="https://smileyypk.github.io/"><b>smileyypk.github.io</b></a> · wszystkie moje aplikacje w jednym miejscu
</p>

---

## W skrócie

| Format | Co dostajesz | Jakość do wyboru |
|:---:|---|---|
| **MP3** | muzykę, która zagra wszędzie (telefon, samochód, stary odtwarzacz) | 320 · 256 · **192** · 128 kb/s |
| **MP4** | film z dźwiękiem, domyślnie H.264 + AAC, więc otworzy go każdy odtwarzacz | Max · **1080p** · 720p · 480p · 360p |
| **OGG** | dźwięk w otwartym formacie Vorbis (gry, Linux, Firefox) | 256 · **192** · 128 kb/s |
| **WAV** | dźwięk bez kompresji do montażu i programów muzycznych | bez strat (ok. 10 MB na minutę) |

| Dodatek | Jak włączyć | Dla |
|---|---|:---:|
| 🔎 **Wyszukiwanie bez linku** | wpisz np. `lofi hip hop` i naciśnij ↵ → wybierz film z listy | wszystkie |
| ✂️ **Tylko fragment** (od–do) | przełącznik pod podglądem, np. od `1:05` do `1:45` | wszystkie |
| 💬 **Napisy .srt obok filmu** | przełącznik **Napisy .srt (PL, EN)** | MP4 |
| 🔊 **Wyrównanie głośności** | przełącznik **Wyrównaj głośność** (-14 LUFS) | MP3 · OGG · WAV |

Wszystko w jednym pliku do pobrania: ffmpeg (konwersja) i deno (potrzebne do YouTube) są już w środku,
niczego nie trzeba instalować. Linki dodajesz jeden za drugim, a pobierają się po kolei.

## Spis treści

- [✨ Co potrafi](#-co-potrafi)
- [📥 Pobierz](#-pobierz)
- [Pierwsze uruchomienie](#pierwsze-uruchomienie)
- [Jak używać](#jak-używać)
- [Skróty klawiszowe](#skróty-klawiszowe)
- [Ustawienia](#ustawienia)
- [Prywatność i bezpieczeństwo](#prywatność-i-bezpieczeństwo)
- [Rozwiązywanie problemów](#rozwiązywanie-problemów)
- [Budowanie ze źródeł](#budowanie-ze-źródeł)
- [Jak to działa (architektura)](#jak-to-działa-architektura)
- [Wydawanie nowej wersji](#wydawanie-nowej-wersji)
- [Odinstalowanie](#odinstalowanie)
- [Licencja](#licencja)

## ✨ Co potrafi

| | Funkcja | Opis |
|:---:|---|---|
| 🎵 | **4 formaty** | MP3, MP4, OGG i WAV, każdy z wyborem jakości |
| 🔎 | **Wyszukiwanie bez linku** | wpisz, czego szukasz (np. „lofi hip hop”), a pojawi się lista 12 wyników z miniaturą, kanałem, długością i liczbą wyświetleń |
| ✂️ | **Fragment od–do** | tylko refren albo jedna scena zamiast całego filmu; pobiera się tylko ten kawałek, cięty co do klatki |
| 💬 | **Napisy .srt** | przy MP4 zapisuje obok filmu napisy `Tytuł.pl.srt` / `Tytuł.en.srt` (najpierw od autora, potem automatyczne) |
| 🔊 | **Wyrównanie głośności** | MP3, OGG i WAV z filtrem ffmpeg `loudnorm` do -14 LUFS, więc utwory z różnych kanałów grają równo głośno |
| 👀 | **Podgląd przed pobraniem** | miniatura, tytuł, kanał i długość filmu od razu po wklejeniu linku |
| 📋 | **Link sam się wkleja** | wracasz do okna z linkiem z YouTube w schowku, a pole jest puste? Link jest już wpisany |
| 🔗 | **Każdy rodzaj linku** | `youtube.com/watch`, `youtu.be`, Shorts, YouTube Music, transmisje po zakończeniu, playlisty |
| 📚 | **Całe playlisty** | przełącznik „Cała playlista”, pliki trafiają do folderu z nazwą playlisty i są ponumerowane |
| ⏱️ | **Kolejka** | kilka linków naraz, pobierają się po kolei; postęp, prędkość i pozostały czas |
| ✋ | **Anulowanie** | przerwane pobieranie sprząta po sobie niedokończone pliki |
| 🖼️ | **Okładka i tagi** | w MP3, MP4 i OGG zapisuje miniaturę jako okładkę, tytuł, wykonawcę i rozdziały |
| 🎬 | **Zgodne MP4** | domyślnie H.264 + AAC zamiast AV1/VP9, więc film otworzy się w QuickTime, Windows Media i na telewizorze |
| 🇵🇱 | **Błędy po polsku** | „To film prywatny”, „Film z ograniczeniem wiekowym”, „Brak połączenia z internetem”… |
| 🔔 | **Powiadomienie o aktualizacji** | Przy starcie sprawdza na GitHubie, czy jest nowa wersja (a z nią nowy yt-dlp). Gdy jest, w nagłówku pojawia się przycisk **Pobierz**. Kliknij numer wersji, by sprawdzić od razu. |
| 🌑 | **Czarno-czerwony wygląd** | jak na stronie [smileyypk.github.io](https://smileyypk.github.io) |

## 📥 Pobierz

Gotowa aplikacja jest w [Releases](https://github.com/SmileyyPK/Downloadly/releases/latest)
i na stronie [smileyypk.github.io](https://smileyypk.github.io):

| System | Plik |
|---|---|
| macOS – Apple Silicon (M1 i nowsze) | [Downloadly-macOS-AppleSilicon.zip](https://github.com/SmileyyPK/Downloadly/releases/latest/download/Downloadly-macOS-AppleSilicon.zip) |
| macOS – Intel | [Downloadly-macOS-Intel.zip](https://github.com/SmileyyPK/Downloadly/releases/latest/download/Downloadly-macOS-Intel.zip) |
| Windows 10 i 11 (64-bit) | [Downloadly-Windows.exe](https://github.com/SmileyyPK/Downloadly/releases/latest/download/Downloadly-Windows.exe) |

Nie wiesz, jaki masz procesor na Macu? Menu  → **Ten Mac**: „Apple M…” to Apple Silicon, „Intel” to Intel.

**macOS:** rozpakuj zip i przeciągnij `Downloadly.app` do folderu **Aplikacje**.
**Windows:** pobierz `Downloadly-Windows.exe` i uruchom. To jeden plik, bez instalatora.

## Pierwsze uruchomienie

**macOS.** Aplikacja nie jest podpisana płatnym certyfikatem Apple, więc za pierwszym razem macOS jej
nie otworzy. Wejdź w **Ustawienia systemowe → Prywatność i ochrona**, przewiń w dół i kliknij
**Otwórz mimo to**. Gdy zapiszesz pliki w Pobranych, macOS raz zapyta o dostęp do tego folderu.

**Windows.** Może pojawić się niebieskie okno **„System Windows ochronił ten komputer”**. Kliknij
**Więcej informacji → Uruchom mimo to**. Pierwsze uruchomienie trwa kilka sekund dłużej, bo program
rozpakowuje ffmpeg i deno do folderu tymczasowego.

W stopce okna zobaczysz zieloną kropkę i `yt-dlp … · ffmpeg ✓ · deno ✓`, gdy wszystko jest gotowe.

## Jak używać

1. Skopiuj link do filmu (pasek adresu w przeglądarce albo **Udostępnij → Kopiuj link** w aplikacji YouTube).
   Nie masz linku? Wpisz w pole, czego szukasz, i przejdź do [wyszukiwania](#wyszukiwanie-bez-linku).
2. Wróć do Downloadly. Link wklei się sam; jeśli nie, kliknij **Wklej** albo naciśnij ⌘V / Ctrl+V.
3. Po chwili pojawi się podgląd: miniatura, tytuł, kanał i długość.
4. Wybierz **format** i **jakość** (zostają zapamiętane na następny raz).
5. Kliknij **Pobierz** albo naciśnij Enter. Plik pojawi się na liście **Pobierane**.

Na liście każdy plik ma przycisk:

| Stan | Przycisk | Co robi |
|---|---|---|
| w kolejce / pobieranie | **Anuluj** | przerywa i usuwa niedokończone pliki |
| gotowe | **Pokaż** | otwiera Findera / Eksplorator z zaznaczonym plikiem |
| błąd / anulowane | **Ponów** | dodaje to samo pobieranie jeszcze raz |

**Wyczyść gotowe** usuwa z listy zakończone pozycje (pliki zostają na dysku).

**Playlisty.** Link do samej playlisty (`youtube.com/playlist?list=…`) pobiera ją całą. Gdy link
wskazuje film z playlisty (`watch?v=…&list=…`), pod podglądem pojawi się przełącznik **Cała playlista**:
wyłączony pobiera tylko ten film. Pliki z playlisty trafiają do folderu z jej nazwą, np.
`Pobrane/Moja playlista/01. Tytuł.mp3`. Filmy, których nie da się pobrać (prywatne, usunięte),
są pomijane, a na liście pojawi się „część filmów się nie pobrała”. Listy „Mix” (`list=RD…`)
są traktowane jak zwykły film, bo YouTube tworzy je bez końca.

Plik, który już jest w folderze, nie jest pobierany drugi raz.

### Wyszukiwanie bez linku

Wpisz w pole tekst zamiast linku, np. `lofi hip hop`, i naciśnij **↵** (albo **Pobierz**). Otworzy się
okno z 12 pierwszymi wynikami z YouTube: miniatura, tytuł, kanał, długość i liczba wyświetleń.
Kliknij film (albo wybierz go **↑ ↓** i **↵**), a jego link trafi do pola i pojawi się zwykły podgląd.
Transmisje na żywo są pomijane. **Esc** zamyka okno wyników.

### Tylko fragment

Pod podglądem pojedynczego filmu włącz **Tylko fragment** i wpisz początek i koniec, np. od `1:05`
do `1:45`. Czas wpisujesz jako `m:ss`, `h:mm:ss` albo w sekundach (`90`); puste „do” oznacza koniec
filmu. Pobiera się tylko ten kawałek (yt-dlp `--download-sections`), a ffmpeg tnie go dokładnie
w podanym miejscu, nie od najbliższej klatki kluczowej. Plik dostaje dopisek z czasem, np.
`Tytuł (1.05-1.45).mp3`, więc nie nadpisze całego utworu. Fragment działa ze wszystkimi formatami,
ale nie z całą playlistą. Zły czas (koniec przed początkiem, poza długością filmu) jest pokazany
pod polami, zanim cokolwiek się pobierze.

### Napisy .srt (MP4)

Przy MP4 włącz **Napisy .srt (PL, EN)**. Obok filmu pojawią się pliki `Tytuł.pl.srt` i `Tytuł.en.srt`,
które otworzy VLC, IINA, telewizor i każdy program do montażu. Pierwszeństwo mają
napisy dodane przez autora; gdy ich nie ma, Downloadly bierze automatyczne napisy YouTube w tym języku.
Automatycznych tłumaczeń (np. polski z angielskiego) nie pobiera, bo są słabe, a YouTube szybko je
blokuje. Na liście zobaczysz `Gotowe · 12,3 MB · napisy EN, PL`, a gdy filmu nie ma w tych językach:
`brak napisów PL/EN`. Inne języki ustawisz w pliku ustawień (`"sub_langs": ["pl", "en", "de"]`).

### Wyrównanie głośności (MP3, OGG, WAV)

**Wyrównaj głośność** przepuszcza dźwięk przez filtr ffmpeg
`loudnorm=I=-14:TP=-1.5:LRA=11`: średnia głośność -14 LUFS (jak w serwisach streamingowych),
szczyty najwyżej -1,5 dBTP. Cichy wywiad i głośny teledysk zagrają potem na tym samym poziomie,
bez kręcenia gałką między utworami. Filtr działa w tym samym przebiegu co konwersja, więc nie wydłuża
pobierania i nie dodaje kolejnej straty jakości.

## Skróty klawiszowe

| Akcja | macOS | Windows |
|---|:---:|:---:|
| Pobierz (albo szukaj, gdy w polu jest tekst) | **↵** lub **⌘↵** | **Enter** lub **Ctrl+Enter** |
| Wyniki wyszukiwania: wybór / otwórz / zamknij | **↑ ↓** · **↵** · **Esc** | **↑ ↓** · **Enter** · **Esc** |
| Format MP3 / MP4 / OGG / WAV | **⌘1** – **⌘4** | **Ctrl+1** – **Ctrl+4** |
| Zmień folder | **⌘O** | **Ctrl+O** |
| Przejdź do pola z linkiem | **⌘L** | **Ctrl+L** |
| Wyczyść pole z linkiem | **Esc** | **Esc** |

## Ustawienia

Wszystko ustawiasz w oknie, a Downloadly zapamiętuje to od razu:

| Ustawienie | Domyślnie | Opis |
|---|:---:|---|
| Format | MP3 | ostatnio wybrany |
| Jakość | MP3/OGG 192 kb/s, MP4 1080p | osobno dla każdego formatu |
| Okładka i tagi | włączone | miniatura jako okładka, tytuł, wykonawca, rozdziały (nie dotyczy WAV) |
| Zgodne MP4 (H.264 + AAC) | włączone | wyłącz, gdy chcesz 1440p/4K: YouTube daje je tylko w VP9/AV1 |
| Napisy .srt (MP4) | wyłączone | napisy obok filmu; języki z `sub_langs` w pliku ustawień (domyślnie `["pl", "en"]`) |
| Wyrównaj głośność (MP3/OGG/WAV) | wyłączone | `loudnorm` do -14 LUFS przy konwersji |
| Folder | Pobrane | **Zmień…** wybiera inny, **Otwórz** pokazuje go w Finderze/Eksploratorze |

Fragment od–do nie jest zapamiętywany: dotyczy jednego filmu i znika po kliknięciu **Pobierz**.

Plik ustawień: macOS `~/Library/Application Support/Downloadly/settings.json`,
Windows `%APPDATA%\Downloadly\settings.json`.

**Jakość MP4 to górna granica.** Gdy filmu nie ma w 1080p, pobierze się najwyższa niższa jakość.
„Max” bierze najlepszą dostępną (przy włączonym „Zgodne MP4” najlepszą w H.264, zwykle 1080p).

## Prywatność i bezpieczeństwo

- 🌐 **Łączy się z YouTube** po informacje o filmie, miniaturę i sam plik, a z `api.github.com` tylko po to,
  by sprawdzić, czy jest nowa wersja aplikacji (bez żadnych Twoich danych). Żadnych kont, statystyk ani
  własnych serwerów. Automatyczne sprawdzanie aktualizacji wyłączysz zmienną `SMILEYY_NO_UPDATE_CHECK=1`.
- 🔐 **Bez logowania.** Aplikacja nie prosi o hasło ani ciasteczka z przeglądarki. Filmów prywatnych,
  dla członków kanału i z ograniczeniem wiekowym nie pobierze.
- 💻 **Konwersja lokalnie.** ffmpeg działa na Twoim komputerze, pliki nigdzie nie są wysyłane.
- 🧩 **deno** uruchamia tylko skrypt yt-dlp, który odczytuje adresy plików z YouTube, bez dostępu do sieci i dysku.
- ⚖️ **Pobieraj tylko to, do czego masz prawo**: własne filmy, treści na wolnej licencji (np. Creative Commons)
  albo do użytku dozwolonego prawem. Regulamin YouTube ogranicza pobieranie; odpowiedzialność za
  sposób użycia jest po stronie użytkownika.

## Rozwiązywanie problemów

<details>
<summary><b>„YouTube chwilowo blokuje pobieranie z tej sieci”</b></summary>

YouTube czasem prosi o potwierdzenie, że nie jesteś botem, zwykle po wielu pobraniach w krótkim
czasie albo w sieciach firmowych i VPN. Odczekaj kilka minut albo spróbuj z innej sieci.
</details>

<details>
<summary><b>Pobieranie nagle przestało działać dla wszystkich filmów</b></summary>

YouTube co jakiś czas zmienia stronę, a yt-dlp musi się do tego dostosować. Pobierz najnowszą wersję
Downloadly: każde wydanie ma najnowszy yt-dlp. Gdy jest nowsza, w nagłówku okna pojawia się przycisk
**Pobierz** (kliknięcie numeru wersji sprawdza od razu). Wersję yt-dlp widać w stopce okna.
</details>

<details>
<summary><b>„napisy niedostępne” albo „brak napisów PL/EN”</b></summary>

**brak napisów PL/EN**: film nie ma napisów (ani automatycznych) w tych językach. **napisy niedostępne**:
YouTube odmówił samych napisów (zwykle „HTTP 429: Too Many Requests” po wielu pobraniach). Film i tak
się pobiera, tylko bez `.srt`. Za kilka minut wklej ten sam link jeszcze raz: gotowy film zostanie
pominięty, a dociągną się same napisy.
</details>

<details>
<summary><b>Fragment trwa dłużej, niż wpisałem</b></summary>

Sprawdź, czy koniec nie wychodzi poza długość filmu (wtedy pole pokaże błąd). Przy bardzo długich
transmisjach po zakończeniu YouTube czasem podaje długość w przybliżeniu; pobrany kawałek może się
różnić o sekundę.
</details>

<details>
<summary><b>„Ten film nie ma formatu, o który prosisz”</b></summary>

Wybierz inną jakość albo **Max**. Przy bardzo starych filmach pomaga też wyłączenie „Zgodne MP4”.
</details>

<details>
<summary><b>Film MP4 nie ma 4K, choć na YouTube jest</b></summary>

Wyłącz **Zgodne MP4 (H.264 + AAC)** i wybierz **Max**. YouTube udostępnia 1440p i 4K tylko w VP9/AV1;
nowe systemy i VLC je odtworzą, starsze odtwarzacze mogą nie.
</details>

<details>
<summary><b>W stopce jest czerwona kropka i „ffmpeg ✗” albo „deno ✗”</b></summary>

W wersji do pobrania oba programy są w środku, więc to znaczy, że paczka jest uszkodzona albo antywirus
je zablokował. Pobierz aplikację jeszcze raz. Przy uruchamianiu ze źródeł zainstaluj zależności:
`pip install -r requirements.txt`.
</details>

<details>
<summary><b>Aplikacja nie otwiera się po pobraniu na Macu</b></summary>

Wejdź w **Ustawienia systemowe → Prywatność i ochrona** i kliknij **Otwórz mimo to**. Jeśli to
nie pomaga, w Terminalu usuń znacznik kwarantanny:

```bash
xattr -dr com.apple.quarantine /Applications/Downloadly.app
```
</details>

## Budowanie ze źródeł

**Wymagania:** Python 3.12 (macOS albo Windows).

```bash
git clone https://github.com/SmileyyPK/Downloadly.git
cd Downloadly
python3.12 -m venv ~/venvs/downloadly        # na Macu środowisko poza Biurkiem
source ~/venvs/downloadly/bin/activate         # Windows: %USERPROFILE%\venvs\downloadly\Scripts\activate
pip install -r requirements.txt
python -m downloadly                           # uruchomienie
python -m unittest -v                          # testy
```

`requirements.txt` instaluje też ffmpeg (`imageio-ffmpeg`) i deno (`deno`) dla Twojego systemu.

**Testy (70)** nie potrzebują internetu:

- **linki:** wszystkie rodzaje adresów YouTube, tekst dookoła linku, playlisty, listy „Mix”,
  odrzucanie podróbek (`evil-youtube.com`, `youtube.com.evil.pl`);
- **formaty:** opcje dla yt-dlp porównane z tymi, które yt-dlp sam buduje z poleceń w terminalu
  (także `--download-sections`, `--write-subs --convert-subs srt`, `--postprocessor-args` z `loudnorm`);
  wybór języków napisów sprawdzony funkcją yt-dlp, bez tłumaczeń `pl-en`;
- **pobieranie:** postęp (także dla obrazu i dźwięku osobno), błędy po polsku, anulowanie ze sprzątaniem
  plików (również napisów), kolejka, napisy obok filmu, ponowienie bez napisów po HTTP 429, wyszukiwanie;
- **prawdziwa konwersja:** ffmpeg robi klip, lokalny serwer HTTP go udostępnia, a yt-dlp pobiera go
  i zapisuje jako MP3, MP4, OGG i WAV; fragment 0:01–0:03 ma mieć 2 s, także z `loudnorm`;
- **okno:** podgląd, wybór formatu i jakości, kolejka, ponawianie, anulowanie, playlisty, zamykanie,
  wyszukiwanie z wyborem wyniku, fragment od–do z błędami w polach, przełączniki napisów i głośności;
- **ustawienia i teksty:** zapis i odczyt, uszkodzony plik, rozmiary, czasy, odczyt `m:ss`,
  odmiana „film/filmy/filmów” i „wyświetlenia/wyświetleń”.

**Wersja do pobrania:**

```bash
pip install "pyinstaller>=6.10" pillow
python packaging/build.py          # dist/upload/Downloadly-macOS-AppleSilicon.zip albo Downloadly-Windows.exe
```

Budowanie kończy się testem spakowanej aplikacji: sprawdza czcionki, ikony, ffmpeg i deno w paczce
oraz konwertuje klip do MP3 i MP4, a potem tnie z niego 2-sekundowy fragment z `loudnorm`. Test z prawdziwym YouTube:

```bash
SMOKE_TEST=1 SMOKE_TEST_URL="https://www.youtube.com/watch?v=jNQXAC9IVRw" \
  dist/Downloadly.app/Contents/MacOS/Downloadly
```

**Ikona** powstaje skryptem: `python scripts/make_icon.py` (SVG, PNG i ICO z jednej geometrii).

## Jak to działa (architektura)

```
downloadly/
├── links.py        // rozpoznaje linki YouTube (film, Shorts, playlista) i odrzuca podróbki
├── formats.py      // MP3/MP4/OGG/WAV + jakość, fragment, napisy, loudnorm → opcje yt-dlp
├── downloader.py   // kolejka w wątku w tle, postęp, anulowanie ze sprzątaniem, podgląd, wyszukiwanie
├── tools.py        // gdzie są ffmpeg i deno (w paczce albo z pakietów pip)
├── selftest.py     // klip z ffmpeg + lokalny serwer: test pobierania bez internetu
├── settings.py     // ustawienia w JSON
├── texts.py        // rozmiary, czasy (także odczyt m:ss), odmiana, błędy yt-dlp po polsku
├── updates.py      // sprawdzanie aktualizacji (GitHub Releases)
├── gui/
│   ├── app.py      // okno: link/wyszukiwanie, podgląd z fragmentem, format, folder, lista; okno wyników
│   ├── style.py    // kolory, przyciski, przełączniki w stylu strony
│   └── tk_fonts.py // Space Grotesk i JetBrains Mono tylko dla tego procesu
└── assets/         // ikony i czcionki
packaging/          // PyInstaller: build.py (+ ffmpeg i deno w paczce), entry.py (test paczki)
scripts/make_icon.py
tests/
```

**Pobieranie.** [yt-dlp](https://github.com/yt-dlp/yt-dlp) odczytuje listę dostępnych plików
i pobiera najlepszy pasujący. Dla dźwięku bierze najlepszą ścieżkę audio, a ffmpeg zamienia ją na
MP3, Vorbis (OGG) albo WAV. Dla MP4 pobiera osobno obraz i dźwięk, a ffmpeg skleja je w jeden plik;
„Zgodne MP4” ustawia kolejność wyboru `vcodec:h264, res:1080, acodec:aac`. Opcje są takie same jak
z poleceń `yt-dlp -x --audio-format mp3 --embed-metadata --embed-thumbnail …`, co sprawdzają testy.

**Fragment.** Pole „od–do” zamienia się na `download_ranges` yt-dlp. Pobieranie idzie wtedy przez
ffmpeg (`-ss`/`-t`), który czyta z YouTube tylko potrzebny kawałek. `force_keyframes_at_cuts` tnie
dokładnie: bez tego ścieżka dźwiękowa WebM zaczynała się od 0:00, bo ffmpeg cofał się do początku
klastra. Plik pośredni dźwięku jest kodowany w 320 kb/s, żeby późniejsza konwersja nie traciła jakości.

**Wyszukiwanie.** `ytsearch12:<tekst>` z `extract_flat` zwraca listę filmów bez wchodzenia na każdy
z nich (jedno zapytanie). Miniatury dociągają się po kolei w tle, gdy okno wyników jest już otwarte.

**Napisy i głośność.** Napisy to `writesubtitles` + `writeautomaticsub` z językami jako wzorami
(`en`, `en-US`, ale nie `en-orig` ani tłumaczenia `pl-en`) i konwersja do SRT przez ffmpeg. Gdy YouTube
odmówi napisów, pobieranie rusza od nowa bez nich (napisy idą przed filmem, więc nic nie pobiera się dwa razy). Głośność to argumenty
`-af loudnorm=… -ar 48000` dla postprocesora `ExtractAudio` (jednoprzebiegowy loudnorm oddaje 192 kHz,
więc wracamy do 48 kHz).

**Dlaczego deno.** YouTube zabezpiecza adresy plików zagadkami w JavaScripcie. yt-dlp rozwiązuje je
skryptem [yt-dlp-ejs](https://github.com/yt-dlp/ejs), który uruchamia w [deno](https://deno.com) bez
dostępu do sieci i dysku. Bez deno zostają tylko nieliczne formaty.

**Wątki.** Okno (Tk) działa w jednym wątku. Pobieranie idzie w osobnym wątku, który zgłasza postęp
przez kolejkę, a okno odczytuje ją co 80 ms. Anulowanie ustawia flagę, a najbliższy sygnał postępu
z yt-dlp przerywa pobieranie i usuwa pliki `.part` oraz pobraną miniaturę.

**Aktualizacje.** `updates.py` w osobnym wątku pobiera `releases/latest` z API GitHuba, porównuje numer wersji
z tagiem, z którego zbudowano aplikację, i wybiera plik dla Twojego systemu. Uruchomione ze źródeł Downloadly
sprawdza aktualizacje tylko po kliknięciu numeru wersji.

## Wydawanie nowej wersji

Workflow [`release.yml`](.github/workflows/release.yml) po wypchnięciu tagu buduje wersje na macOS
(Apple Silicon i Intel) oraz Windows, testuje każdą paczkę i publikuje je w Releases:

```bash
git tag v1.0.1
git push origin v1.0.1
```

Numer wersji jest brany z tagu. Wersję na Apple Silicon można zbudować lokalnie z tego samego tagu
(`git worktree add --detach <folder> v1.0.1`, potem `GITHUB_REF_NAME=v1.0.1 python packaging/build.py macOS-AppleSilicon`)
i dołączyć przez `gh release upload`. Nowe wydanie warto robić także wtedy, gdy wyjdzie nowy yt-dlp
z poprawkami dla YouTube.

## Odinstalowanie

**macOS:** usuń `Downloadly.app` z **Aplikacji** i folder `~/Library/Application Support/Downloadly`.

**Windows:** usuń `Downloadly-Windows.exe` i folder `%APPDATA%\Downloadly` (wpisz to w pasek adresu Eksploratora).

Pobrane pliki zostają w wybranym folderze.

## Licencja

[MIT](LICENSE): możesz używać, zmieniać i rozpowszechniać ten kod, jeśli zostawisz informację o autorze.

Wersja do pobrania zawiera programy innych autorów na ich licencjach:
[yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense), [FFmpeg](https://ffmpeg.org) (GPL, kompilacja z
[imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)), [deno](https://github.com/denoland/deno) (MIT)
i [customtkinter](https://github.com/TomSchimansky/CustomTkinter) (MIT).
Czcionki [Space Grotesk](https://github.com/floriankarsten/space-grotesk) i
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) są na licencji SIL Open Font License
(pliki licencji w `downloadly/assets/fonts`).

---

<p align="center">Zrobione przez <a href="https://smileyypk.github.io">Smileyy</a> · więcej aplikacji na <a href="https://smileyypk.github.io">smileyypk.github.io</a></p>
