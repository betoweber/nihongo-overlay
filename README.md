<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/hero-dark.webp"><img src="docs/pictures/hero-light.webp" alt="Yomibento: read your games, pack the words. A strip over a game explains the word 救ってくれない, and a phone shows the same line in Study." width="860"></picture>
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

Learn Japanese by playing games, from your first kana to fluency. *Yomi* is reading and a *bento* is a lunch box: you read in the game, pack
the words, and enjoy them later. It is two programs that work alone and better together, on Linux, Windows and macOS:

- **Yomibento**, the overlay. A shortcut reads the screen and explains the line in a strip over the game.
- **Yomibento Study**, the study app. It keeps your words and helps you remember them.

## Screenshots

<table>
  <tr>
    <td align="center" colspan="2"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/game-dark.webp"><img src="docs/pictures/game-light.webp" alt="The strip over a visual novel: two lines with their readings and the translation, and the card of the word 行きません" width="100%"></picture><br><sub><b>画面 In the game</b> · click a word for its meaning, and for the steps from its form to the dictionary's</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/practice-dark.webp"><img src="docs/pictures/practice-light.webp" alt="A word to remember, with the line where it was met, beside the numbers of the day" width="100%"></picture><br><sub><b>練習 Practice</b> · your words come back just before you forget them</sub></td>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/lines-dark.webp"><img src="docs/pictures/lines-light.webp" alt="The Lines page, with the steps and the meaning of a word open under the line" width="100%"></picture><br><sub><b>台詞 Lines</b> · what you read, every word a click away</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/words-dark.webp"><img src="docs/pictures/words-light.webp" alt="The list of words beside the page of one word" width="100%"></picture><br><sub><b>言葉 Words</b> · each with the line where you met it</sub></td>
    <td align="center" width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/pictures/kana-dark.webp"><img src="docs/pictures/kana-light.webp" alt="Kana practice with a hint open" width="100%"></picture><br><sub><b>かな Kana</b> · one letter at a time, with sound and hints</sub></td>
  </tr>
</table>

<sub>The games in the pictures do not exist: their art was generated for this page. The strip over them is the real one.</sub>

## Features

### In the game

- **Any game, any window.** It reads the screen, so nothing needs setting up for each game.
- **Every word explained.** Reading, meaning, grammar notes and kanji. 救ってくれない finds 救う and shows
  each step between the two, with what it means and how it sounds.
- **As much text as you want.** Long texts come a few lines at a time: **−** and **+** take a line away or add the next one.
- **As much help as you want.** Romaji, only kana, only on words you don't know yet, or none. The translation can wait until you ask.
- **Hear it.** A natural Japanese voice says the word, without internet.
- **One click saves a word**, together with the line it came from.
- **Light.** It weighs almost nothing until you press the shortcut. It can also pause an offline game while you read.

### When you study

- **Spaced review** of the words you saved, shown in the lines where you met them.
- **Kana practice** with recorded sounds, a hint for each letter, words that use it, and a chart of what you know.
- **The lines you read**, with the translation hidden until you want it.
- **A Japanese keyboard** that turns kana into kanji like a phone's, and romaji typing.
- **On your phone too**, with an online copy that only you can open.

### Make it yours

- **Five themes**, four of colours and a plain one.
- **English or Brazilian Portuguese**, always with the Japanese name first. Dictionary meanings and translations are in English.

## Install

No administrator needed, and nothing else to install first. Both programs come together, and the first time they download what they read
and translate with.

| System | Install | Then open it from |
| --- | --- | --- |
| Windows 10 or 11, 64-bit | download [**Yomibento-Setup-x86_64.exe**](https://github.com/betoweber/yomibento/releases/latest/download/Yomibento-Setup-x86_64.exe) and open it | the Start menu |
| 64-bit Linux: X11, KDE, GNOME, Sway and others with Wayland | download [**Yomibento-x86_64.AppImage**](https://github.com/betoweber/yomibento/releases/latest/download/Yomibento-x86_64.AppImage), allow it to run (Properties → Permissions) and open it | the application menu |
| macOS 15 or newer on Apple silicon (M1 and later) | with [Homebrew](https://brew.sh), the two lines below in Terminal | the Applications folder in your home folder |

```sh
brew tap betoweber/yomibento https://github.com/betoweber/yomibento
brew install --cask yomibento
```

Study looks for a new version once a day and can install it for you, right away or whenever you close it: **Settings → 更新 New versions**,
where you can also turn that off. To remove Yomibento, use Windows' Settings, open the AppImage again or
run `brew uninstall --cask yomibento`. Your words stay on the computer.

Linux has to be recent: Ubuntu 24.04, Debian 13, Fedora 39, current SteamOS or newer.

The first time, some systems ask for something:

- **macOS**: permission to record the screen. Allow it in System Settings and open the Overlay again. macOS asks again after each update.
- **GNOME**: permission to take screenshots. It appears as soon as the Overlay opens; choose **Allow**.
- **Sway, Hyprland and similar**: install `grim`, and add the shortcut to their configuration. For Sway:
  `bindsym Ctrl+Alt+j exec yomibento toggle`.
- **Windows**: the installer is not signed, so a blue warning may appear: **More info → Run anyway**.

<details>
<summary>Install from the source instead</summary>

With [Python](https://www.python.org/downloads/) 3.11 or newer, download this project (**Code → Download ZIP**), open the folder and run
`./install.sh`, or `install.bat` on Windows. Options: `--study` (only Study), `--no-translation` (without automatic translation, 270 MB
less) and `--remove` (removes the programs and keeps your data). On an Intel Mac this installs only Study.

</details>

## Use

1. Open **Yomibento**. It stays in the background.
2. In the game, in a borderless window or full screen, with the whole line on screen, press **Ctrl + Alt + J** to capture the text (press it
   again to close the strip, or click the refresh button on the strip to capture again). Another key is one click away in the Overlay's
   settings. On a Mac, **Alt** is the **Option** key.
3. Open **Yomibento Study** when you want to practise, from the menu of your system or with the book on the strip, which closes the strip. The words you saved in the game are already there.

In the strip, click a word for its meaning, a loudspeaker to hear the line or the word, the two sheets to copy the line and **保存 Save** to keep it. Drag the strip anywhere, also
to another monitor; **⋯ → Reset position** sends it back.

Study keeps the text that was open when you closed the strip, and every other one in which you clicked a word, listened or opened the translation.
Texts you only step past are not kept.

The Overlay's settings are in the **⋯** menu of the strip. You can also open **Yomibento** again while it runs: it shows buttons for
its settings, for Study and for closing it. The shortcut and what starts with the computer are in Study's settings too.

Close it before you play online. It injects nothing into the game and never reads its memory, but anti-cheat programs may dislike any
window on top. Pausing the game is optional, off at first, and also only for offline games.

## Your data

You choose:

- **Only on your computer** (the default). Everything is in one local file. There is no account and nothing about you is sent anywhere. Backup and
  export to Anki are in the settings. Once a day Study asks GitHub for the number of the newest version; you can turn that off.
- **Also on your own server**, to practise on your phone. You need Docker and an address with HTTPS:

  ```sh
  git clone https://github.com/betoweber/yomibento && cd yomibento
  echo "YOMIBENTO_PASSWORD=a-password-of-12-letters-or-more" > deploy/.env && chmod 600 deploy/.env
  docker compose -f deploy/compose.yml up -d --build
  ```

  The service opens only on `127.0.0.1:8777`. Put a proxy with HTTPS in front of it (with Caddy: `reverse_proxy 127.0.0.1:8777`) and enter
  its address and the password in Study's settings. Each server keeps the data of one person. No domain? Cloudflare gives an address
  for free: [deploy/cloudflare](deploy/cloudflare/README.md).

  When you update Yomibento, the server gets the same version from GitHub by itself. It says so in the settings when a new version needs more than that:
  then run `git pull` and the last line above again. To update it only by hand, add `YOMIBENTO_PROGRAM: ""` under `environment` in `deploy/compose.yml`.

Reading and translating happen on your computer, and no picture of your screen stays on disk or leaves it by itself. The one exception is yours to make: when you report a problem with 報告, what that page shows is sent to a private place that only the makers see, once you press Send.

## Limits

- Reading the screen, the kana readings and the automatic translation are sometimes wrong. Very decorated letters are the hardest.
- On Windows, the strip may not appear over games in exclusive full screen. Use a borderless window.
- On Wayland, the strip needs XWayland, which almost every system already has.
- It reads whatever Japanese is on the screen, also outside the game: keep other windows from covering the line.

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

Yomibento is free software: you can use, study, share and change it under the [GNU Affero General Public License](LICENSE), version 3 or later,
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
