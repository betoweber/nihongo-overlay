<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/hero-dark.webp"><img src="docs/pictures/hero-light.webp" alt="Ukiwa: play, read and watch in Japanese. A strip over a game gives the reading and the sound of each word of the line." width="860"></picture>
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#install">Install</a> ·
  <a href="#use">Use</a> ·
  <a href="#your-data">Your data</a> ·
  <a href="#limits">Limits</a> ·
  <a href="#for-developers">For developers</a> ·
  <a href="#licence-and-credits">Credits</a>
</p>

Learn Japanese with what you already enjoy: games first, and also sites, manga and videos. From your first kana to fluency. An *ukiwa*
(浮き輪) is a swim ring: it holds you up in Japanese that is still too deep for you. It is two programs that work alone and better together,
on Linux, Windows and macOS:

- **Ukiwa**, the overlay. A shortcut reads the screen and explains the line in a strip over whatever is on it.
- **Ukiwa Study**, the study app. It keeps your words and helps you remember them.

Until version 0.2.3 it was called Yomibento. It updates itself as before and keeps your words and settings.

## Screenshots

<table>
  <tr>
    <td align="center" colspan="2"><img src="docs/pictures/game.webp" alt="The strip over a game: a line with its readings and the translation, and the card of the word 救ってくれない" width="100%"><br><sub><b>画面 In the game</b> · click a word for its meaning, and for the steps from its form to the dictionary's</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/practice-dark.webp"><img src="docs/pictures/practice-light.webp" alt="A word to remember, with the line where it was met, beside the numbers of the day" width="100%"></picture><br><sub><b>練習 Practice</b> · your words come back just before you forget them</sub></td>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/lines-dark.webp"><img src="docs/pictures/lines-light.webp" alt="The Lines page, with the meaning of a word open under the line" width="100%"></picture><br><sub><b>台詞 Lines</b> · what you read, every word a click away</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/words-dark.webp"><img src="docs/pictures/words-light.webp" alt="The list of words beside the page of one word" width="100%"></picture><br><sub><b>言葉 Words</b> · each with the line where you met it</sub></td>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/kana-dark.webp"><img src="docs/pictures/kana-light.webp" alt="The letter あ shown with its sound, before it is asked for" width="100%"></picture><br><sub><b>かな Kana</b> · each letter and its sound first, then the question</sub></td>
  </tr>
</table>

<sub>The game in the pictures does not exist: its art was generated for this page. The strip over them is the real one.</sub>

## Features

### While you play, read or watch

- **Any window.** A game, a site, a manga page with vertical text, a video with subtitles, a program. Nothing to set up for each one.
- **Every word explained.** Reading, meaning, grammar notes and kanji. 救ってくれない finds 救う and shows
  each step between the two, with what it means and how it sounds.
- **As much text as you want.** Long texts come a few lines at a time: **−** and **+** take a line away or add the next one.
- **As much help as you want.** Romaji, only kana, only on words you don't know yet, or none. The translation can wait until you ask.
- **Hear it.** A natural Japanese voice says the word, without internet.
- **One click saves a word**, together with the line it came from.
- **With the mouse or the keyboard.** On Linux also in games that keep the mouse for themselves: it is the strip's while you use it, and goes back to the game.
- **Light.** It weighs almost nothing until you press the shortcut. It can also pause an offline game while you read, if you say yes in that game.

### When you study

- **Spaced review** of the words you saved, shown in the lines where you met them.
- **Kana from the first letter.** Each one comes with its recorded sound before it is asked for, a row at a time, then in short words.
- **The lines you read**, with the translation hidden until you want it.
- **A Japanese keyboard** that turns kana into kanji like a phone's, and romaji typing.
- **On your phone too**, with an online copy that only you can open.

### Make it yours

- **Five themes**, four of colours and a plain one, light, dark or like your system.
- **English or Brazilian Portuguese**, always with the Japanese name first. Dictionary meanings and translations are in English.

## Install

No administrator needed, and nothing else to install first. Both programs come together, and the first time they download what they read
and translate with.

| System | Install | Then open it from |
| --- | --- | --- |
| Windows 10 or 11, 64-bit | download [**Ukiwa-Setup-x86_64.exe**](https://github.com/betoweber/ukiwa/releases/latest/download/Ukiwa-Setup-x86_64.exe) and open it | the Start menu |
| 64-bit Linux: X11, KDE, GNOME, Sway and others with Wayland | download [**Ukiwa-x86_64.AppImage**](https://github.com/betoweber/ukiwa/releases/latest/download/Ukiwa-x86_64.AppImage), allow it to run (Properties → Permissions) and open it, or `curl -fsSL https://ukiwa.app/install.sh \| sh` in a terminal | the application menu |
| macOS 15 or newer on Apple silicon (M1 and later) | with [Homebrew](https://brew.sh), the two lines below in Terminal | the Applications folder in your home folder |

```sh
brew tap betoweber/ukiwa https://github.com/betoweber/ukiwa
brew install --cask ukiwa
```

Study looks for a new version once a day and can install it for you, right away or whenever you close it: **Settings → 更新 New versions**,
where you can also turn that off. To remove Ukiwa, use Windows' Settings, open the AppImage again or
run `brew uninstall --cask ukiwa`. Your words stay on the computer.

Linux has to be recent: Ubuntu 24.04, Debian 13, Fedora 39, current SteamOS or newer.

The first time, some systems ask for something:

- **macOS**: permission to record the screen. Allow it in System Settings and open the Overlay again. macOS asks again after each update.
- **GNOME**: permission to take screenshots. It appears as soon as the Overlay opens; choose **Allow**.
- **Sway, Hyprland and similar**: install `grim`, and add the shortcut to their configuration. For Sway:
  `bindsym Shift+F8 exec yomibento toggle`.
- **Windows**: the installer is not signed, so a blue warning may appear: **More info → Run anyway**.

<details>
<summary>Install from the source instead</summary>

With [Python](https://www.python.org/downloads/) 3.11 or newer, download this project (**Code → Download ZIP**), open the folder and run
`./install.sh`, or `install.bat` on Windows. Options: `--study` (only Study), `--no-translation` (without automatic translation, 270 MB
less) and `--remove` (removes the programs and keeps your data). On an Intel Mac this installs only Study.

</details>

## Use

1. Open **Ukiwa Study**. The first time it asks how much help you want and has you save a first word, with the overlay open beside it.
2. With Japanese on the screen, press **Shift + F8**. Press it again for the next line; if the text is still the same, the strip closes. On a Mac,
   and on some laptops, that is **Fn + Shift + F8**. Games have to be in a window or a borderless full screen.
3. Save the words you want to keep. Ukiwa Study brings them back just before you forget them. It opens from the menu of your system or with the
   book on the strip.

Next time, **Ukiwa** in the menu is the overlay alone. It stays in the background and weighs almost nothing. Another shortcut is one click away
in its settings; if you had Yomibento, yours stays as it was.

In the strip, click a word for its meaning, a loudspeaker to hear the line or the word, the two sheets to copy the line and **保存 Save** to keep it. **あ→A** shows
and hides the translation. Drag the strip anywhere, also to another monitor: the next line opens by its text again. To have it always open in one
place, choose **⋯ → ここに固定 Always open here**.

Study keeps the text that was open when you closed the strip, and every other one in which you clicked a word, listened or opened the translation.
Texts you only step past are not kept.

The Overlay's settings are in the **⋯** menu of the strip. You can also open **Ukiwa** again while it runs: it shows buttons for
its settings, for Study and for closing it. The shortcut and what starts with the computer are in Study's settings too.

For each game or program you can choose whether the strip opens there and whether the game is paused meanwhile, on the page
**アプリ別 By program** of the strip's settings, also before you use it there for the first time.

Ukiwa does not change the game or read its memory. Even so, an anti-cheat can wrongly flag programs that sit over a game: **in online games,
use it at your own risk**. No game is paused unless you turned that on for it.

## Your data

You choose:

- **Only on your computer** (the default). Everything is in one local file. There is no account and nothing about you is sent anywhere. Backup and
  export to Anki are in the settings. Once a day Study asks GitHub for the number of the newest version; you can turn that off.
- **Also on your own server**, to practise on your phone. You need Docker and an address with HTTPS:

  ```sh
  git clone https://github.com/betoweber/ukiwa && cd ukiwa
  echo "YOMIBENTO_PASSWORD=a-password-of-12-letters-or-more" > deploy/.env && chmod 600 deploy/.env
  docker compose -f deploy/compose.yml up -d --build
  ```

  The service opens only on `127.0.0.1:8777`. Put a proxy with HTTPS in front of it (with Caddy: `reverse_proxy 127.0.0.1:8777`) and enter
  its address and the password in Study's settings. Each server keeps the data of one person. No domain? Cloudflare gives an address
  for free: [deploy/cloudflare](deploy/cloudflare/README.md).

  When you update Ukiwa, the server gets the same version from GitHub by itself. It says so in the settings when a new version needs more than that:
  then run `git pull` and the last line above again. To update it only by hand, add `YOMIBENTO_PROGRAM: ""` under `environment` in `deploy/compose.yml`.

Reading and translating happen on your computer, and no picture of your screen stays on disk or leaves it by itself. The one exception is yours to make: when you report a problem with 報告, what that page shows is sent to a private place that only the makers see, once you press Send.

## Limits

- Reading the screen, the kana readings and the automatic translation are sometimes wrong. Very decorated letters are the hardest.
- On a manga page a comma or a full stop may be missing, and a last column with a single letter may be left out.
- On Windows, the strip may not appear over games in exclusive full screen. Use a borderless window.
- On Wayland, the strip needs XWayland, which almost every system already has.
- It reads only the window in front, and a button reads the whole screen. On Wayland outside KDE it always reads the whole screen.

## For developers

The Overlay is written in [Blood](https://github.com/anomalyco/blood) (`overlay/`, `desktop/`, `reader/`, `translate/`), with a thin layer of
C and Objective-C for Windows and macOS (`overlay/native/`). Study is written in Python and JavaScript (`yomibento/`). How the parts talk to
each other: [docs/architecture.md](docs/architecture.md).

```sh
sudo sh overlay/get_tools.sh   # compiler and libraries (Ubuntu 24.04 or Debian; without sudo on Windows and macOS)
blood pkg fetch && blood test reader   # also translate, overlay and, on Linux, desktop
overlay/build.sh               # makes dist/, which install.py uses instead of the published version
python -m unittest tests.test_core
python packaging/bundle.py     # the package for this system, from dist/
```

`main` changes only through pull requests that pass the checks, one for each change, with a title such as `fix(kana): …` or `feat(overlay): …`.
By sending a contribution you agree to publish it under the licence of the project, with its additional terms, and confirm that you have the right to
do so. Say in the pull request when something comes from another project, and under which licence.

A release is a pull request of its own, with the version in `packaging/version.txt` and what is new in [CHANGELOG.md](CHANGELOG.md). Once its
checks have passed, run `packaging/release.sh --homebrew` and push. After the merge, run `packaging/release.sh` on `main`.

GitHub Actions runs everything on each change, and tries the Overlay on a real desktop on Linux and Windows (`tests/smoke.py`); on macOS for a
release, or when asked: `gh workflow run checks.yml --ref BRANCH`. A `v*` tag publishes all three. No password or key goes into git: the one for the online copy stays in `deploy/.env` on your server.

## Licence and credits

Ukiwa is free software: you can use, study, share and change it under the [GNU Affero General Public License](LICENSE), version 3 or later,
with [a few additional terms](ADDITIONAL-TERMS.md). If you pass on a modified version, or let other people use one over a network, you must
offer them its source code under the same licence. Versions up to 0.2.3 came out under the MIT licence and stay under it.

The name and the logo are not part of that permission: see [TRADEMARKS.md](TRADEMARKS.md).

What comes with it or is downloaded has licences of its own:

- **Automatic translation**: the Sugoi V4 model by MingShiba, which the installers for Windows and Linux let you leave out. Its
  [terms](https://huggingface.co/entai2965/sugoi-v4-ja-en-ctranslate2/blob/main/LICENSE) allow **research only, not commercial use**.
- **Dictionaries**: [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project) and
  [KANJIDIC2](https://www.edrdg.org/wiki/index.php/KANJIDIC_Project), the property of the
  [Electronic Dictionary Research and Development Group](https://www.edrdg.org/), used in conformance with the Group's
  [licence](https://www.edrdg.org/edrdg/licence.html) (CC BY-SA 4.0), from [jmdict-simplified](https://github.com/scriptin/jmdict-simplified).
  The example words for the kana, `kana-words.json`, come from JMdict and are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) too.
- **Example sentences**: the contributors of [Tatoeba](https://tatoeba.org) ([CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/)).
- **Voice**: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) by hexgrad (Apache 2.0). Four of its Japanese voices learned from recordings of
  [Koniwa](https://github.com/koniwa/koniwa) ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)).
- **Sounds of the kana**: [recorded by Fukujinzuke](https://commons.wikimedia.org/wiki/Category:Lingua_Libre_pronunciation_by_Fukujinzuke) for Lingua Libre
  ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). We cut the silence, made the volume even and saved them as MP3.
- **Text recognition**: PP-OCRv6 by [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), and
  [the same trained on comics](https://huggingface.co/Kellenok/PP-OCRv6_manga) by Kellenok (both Apache 2.0).

The Overlay splits sentences into words with [Kuromoji](https://github.com/atilika/kuromoji), in the Blood version by
[Jisho Lens](https://github.com/elianiva/jisho-lens), whose steps of a conjugated word it shows too (with the rules of
[Jiten](https://github.com/Sirush/Jiten)), and reads the screen with [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) on
[ONNX Runtime](https://github.com/microsoft/onnxruntime). [CTranslate2](https://github.com/OpenNMT/CTranslate2) runs the translation. Parts of
the screen capture come from [Bloodshot](https://github.com/eduardozf/bloodshot). The full notices are in
[third_party/NOTICES.md](third_party/NOTICES.md). Inspired by [nook](https://github.com/elianiva/nook),
[YomiNinja](https://github.com/matt-m-o/YomiNinja), [Yomitan](https://github.com/yomidevs/yomitan) and
[Kimochi](https://github.com/hamstu/kimochi).
