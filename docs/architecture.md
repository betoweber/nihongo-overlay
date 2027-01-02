# How Ukiwa is built

Two products that work alone and better together.

| | **Ukiwa** | **Ukiwa Study** |
| --- | --- | --- |
| What | Reads the Japanese on the screen, in a game or anywhere else, when a shortcut is pressed and explains it in a strip over it | Keeps the words, for practice: words, review, kana, lines read |
| When it runs | In the background while playing. Almost nothing in memory until the shortcut is pressed | Only while its window is open (or on a server, for the phone) |
| Made with | Blood (`overlay/`, `desktop/`, `reader/`, `translate/`, `third_party/jisho/`) | Python standard library + `fsrs` (`yomibento/`), HTML and JavaScript (`yomibento/web/`) |

For every level, from the first kana to fluent readers, and for any game. Nothing in the product is about one game, one computer or one
person. App text is English (the overlay also in Brazilian Portuguese) with short Japanese labels.

Whatever happens in or to a game belongs to the overlay alone, with its settings. What it reads and saves goes to Study. Back comes only
which words are saved and known.

## Budget

- Overlay waiting: 8 to 22 MB depending on the system, no CPU. Its worker process holds the models and ends 20 seconds after the last reading.
- Shortcut to text on screen: well under 1 second, also when the worker has to start. Results appear in steps: words first, translation after.
- Overlay download: about 100 MB plus the optional translation model (270 MB).
- Study: about 30 MB while open, without its window.

## Files the two share

`DATA` is `$YOMIBENTO_DATA`, else `yomibento` in the system's folder for program data: `$XDG_DATA_HOME` or `~/.local/share` on Linux,
`%LOCALAPPDATA%` on Windows, `~/Library/Application Support` on macOS.
Writers replace a file (write to a temporary name, then rename) or append one whole line with one `write` on a file opened for append.

- `dictionary.sqlite`: read only for both (made by `yomibento/dictionary.py`, see `build` there).
- `inbox.jsonl`: the overlay appends, Study takes. One JSON object a line, UTF-8:
  - `{"type":"line","at":<unix seconds>,"text":"…","translation":"…"}`: the text the strip closed on, and before it those that were used (a word
    looked up, a sound, the translation, a line more or less). Study keeps a passage once, whether more or less of it was read each time.
  - `{"type":"word","at":…,"entry":<dictionary id>,"word":"…","sentence":"…","translation":"…"}`
  Study renames the file to `inbox.taking`, imports it, deletes it. A leftover `inbox.taking` is imported first. Importing twice changes nothing.
- `saved.txt`: Study writes, the overlay reads. One dictionary id a line, with ` known` after it for words marked as known. The overlay adds its
  own fresh saves in memory until Study catches up.
- `overlay.json`: settings of the overlay, which alone reads and writes it. Study's settings ask the overlay (`yomibento setting`, below). Missing file or key = default:
  `{"reading":"romaji","translation":"show","freeze":false,"read_key":"Shift+F8","offered":false,"introduced":false,"toggle_key":"Ctrl+Alt+Shift+J","size":"normal","ground":"90","pinned":""}` (`size`: `small`, `normal` or `large`)
  - `reading`: what stands with the words. `romaji` = kana and romaji, `kana` = kana above kanji, `unknown` = kana above kanji of words not
    marked known, `none` = nothing (still shown for the word that is picked).
  - `translation`: `show`, `tap` (hidden until asked for) or `off` (not even computed).
  - `ground`: how much of the strip's background is there, of 100: `100`, `95`, `90`, `85` or `80`, under which the letters could not be told from a
    bright game. Only the background lets through; the card of a word a little less than the strip. Without a compositor everything is solid.
  - `pinned`: where every strip opens, once somebody chose so in its menu: `up` or `down` (the way it grows), its centre and the edge that stays put,
    in thousandths of the monitor, and the monitor's name when it is not the one being read. Empty while each opens next to the text it reads; a strip
    that is dragged then stays there for that reading only. Until 0.3.0 every drag was kept, in `place`, which is no longer read.
  - `read_key`: the shortcut, where the overlay listens for it itself. Until 0.3.0 it was `Ctrl+Alt+J`, and `install.py` writes that one down for
    whoever had the overlay before. `offered`: they were offered the new one, which happens once, or chose one since.
  - `introduced`: the overlay, started first by somebody who never used Study, opened Study once, where the introduction is.
- `programs.json`: only the overlay reads and writes it, and it never leaves the computer: `{"programs":[{"id":"…","name":"…","pause":true,"off":false,"seen":0}]}`:
  the programs the strip was used in, the last one at the end. `id` says which program it is (`desktop/program.blood`), `pause` that it is paused while the
  strip is open (until 0.3.0 `false` was an answer too, and `freeze` in `overlay.json` a switch for all: `one_by_one` in `settings.blood`), `off` that the shortcut does nothing there, not even take a
  picture, `guarded` that an anti-cheat lay beside it, so that it is never paused, and `seen` when the strip was last opened in it (unix seconds).
  Both count for the same game started in another way too (`may_be_same`). Of those
  without a decision only the last 12 are kept.
- `study.open`: the page of Study that the overlay opens it for, `settings/overlay`. Study, open already or just starting, goes there and deletes
  it; one older than a minute is from a Study that did not open.
- `shortcut.wait`: there for the few seconds in which Study's settings wait for a new shortcut: since when (ms). The old shortcut, pressed
  then, adds ` pressed` instead of reading the screen, and Study says that it is already the one.
- `intro.wait`: there while the introduction in Study goes on: since when (ms), and what the overlay did last: ` ready`, ` taken` (another
  program has the shortcut), ` line` (read), ` word` (picked), ` nothing` (no text found) or ` closed`. Study reads it and deletes it at the end.
- `report.json`: a problem somebody tells with 報告 in the overlay: `{"at","text","translation","image","width","height","part"}`. `image` is a picture of the
  monitor in the folder that lives in memory, `part` the game's window in it (left, top, width, height in pixels). Study takes both off the disk at
  once (`yomibento/report.py`), keeps only the window's part, in memory, and opens its page 報告. Only its button
  sends anything: what the page shows, the version and the system go to a small receiver (`deploy/reports`), which opens an issue in a private repository.
- `shared.json`: the theme and the language, which are one choice for the overlay, Study and the online copy. Both programs read and replace it:
  `{"theme":"grape","theme_at":0,"language":"en","language_at":0}`. `_at` is when it was chosen (ms); syncing sends both, and Study's level, voice and light or dark, and
  the latest choice wins. Study sees a change within a second, the overlay at its next reading. Missing (before 0.1.1): each program's old choice.
  - `theme`: `grape`, `tako` (shown as Azuki since 0.3.0), `matcha`, `milk` or `plain`.
  - `language`: `en` or `pt` (Brazilian Portuguese); missing or unknown means `en`. The worker and the
    programs under it write English; the overlay translates where it shows (`overlay/words.blood`). Meanings and line translations stay English.
- `models/sugoi/`: the optional translation model (`model.bin` in 8 bits, see `yomibento/shrink.py`). `models/ocr/`: `det.onnx`, `rec.onnx` and `dict.txt`
  (PP-OCRv6 small), `comic.onnx` and `comic.txt` (PP-OCRv6 manga, for drawn letters that the small one is unsure of), `large.onnx`
  (the manga detector, for large ones: a second search at half the size). `models/ipadic.bin`. `lib/`: ONNX Runtime and CTranslate2.
  `models.py` downloads all of these, by address and checksum.

## The overlay: one program, `yomibento`

- `yomibento`: start in the background, say so in the strip for a moment. Again while running: say it is running, with buttons for its settings (which are in Study), for Study and to turn it off.
- `yomibento background`: the same without a word. "Start with the computer" runs this, from `~/.config/autostart`, the Run key or a launch agent;
  that entry is itself the setting (`overlay/desk.blood`).
- `yomibento read`, `toggle`, `close` (the strip), `settings`, `quit`: tell the running one (Linux and macOS: a socket only this user can open; Windows: a message to its
  window); `read` starts it first when needed. KDE, GNOME and other Wayland desktops keep the shortcut and call these; elsewhere the overlay
  holds the key itself. `yomibento setting key` asks KDE (KGlobalAccel) or GNOME (gsettings) for another one.
- `yomibento portuguese`: puts the reader's notes, one a line, into Portuguese. Study asks it (`yomibento/lines.py`) after the worker has taken
  a line apart; the words are kept with the line, so the online copy shows them without having the overlay.
- `yomibento-study say WORD`: pronounces a word and ends. The overlay's loudspeaker starts it; an open Study, which has the voice loaded, does the work.
- `yomibento worker`: the process with the models. Started by the overlay, ends when idle or when its input closes.
- `yomibento setting [NAME VALUE]`, `yomibento program [ID open|never|pause|run]`: short processes that answer in one line of JSON with what is
  set, or what is chosen for each program, and change one of them first when asked to (`overlay/asked.blood`); they end with 1 when that was
  refused, as pausing a game with an anti-cheat is. Study's settings ask them (`yomibento/startup.py`), so each setting is kept in one place, and the
  running overlay is told to `reload`: an open strip changes at once.
- `yomibento cut`: only on Wayland outside KDE, a short process that turns the desktop's picture file into the pixels of one monitor, so
  that the overlay itself never holds a whole picture.

### Packages

- `desktop/` (`yomibento.desktop`, Linux): monitors, a picture of one monitor as RGBA, the active window (process, title, monitor, full screen), freeze and resume.
- `reader/` (`yomibento.reader`): the worker. Text recognition, words, dictionary, romaji, grammar notes.
- `translate/` (`yomibento.translate`): `Translator.open(dir, library)`, `translate(text) -> str`, `close()`.
- `overlay/` (`yomibento.overlay`): the program, the strip, the shortcuts, starting and stopping the worker. `stage.blood` is the one place that
  knows the system: on Linux it calls `x11.blood` and `desktop/`, on Windows and macOS `native/shell_win.c` and `native/shell_mac.m`
  through the functions of `native/shell.h`. Drawing, layout and settings are the same everywhere.
  The text and the card of a picked word are two scenes on one canvas (`board.blood`), clear between them; `place.blood` says where each goes:
  the text stays at the game's, and the card finds room beside it, or over or under it, without covering either.
  The frame round the text on screen is a second small window that lets every click through.
  On X11 the strip's window is cut to its picture (XShape): without a compositor that gives it its round corners, with one what is clear,
  around the corners and between the text and the card, lets clicks through.
- `third_party/jisho/`: the tokenizer of Jisho Lens (MIT, elianiva).

### Pictures of the screen

| System | Way |
| --- | --- |
| X11 | Xlib |
| KDE on Wayland | KWin, which allows it for the installed program; else Spectacle |
| Sway, Hyprland and others with wlroots' protocol | `grim` |
| GNOME and the rest | the desktop portal, which asks once |
| Windows | GDI |
| macOS | ScreenCaptureKit, without the strip itself; the system asks once for each version |

### Worker protocol

One JSON object a line on standard input and output. Logs go to standard error.

- in `{"id":1,"op":"read","image":"/run/user/…/yomibento.rgba","width":1920,"height":1080,"translate":true,"left":0,"top":0,"wide":0,"tall":0,"mouse_x":-1,"mouse_y":-1,"only":""}` (the worker deletes the file after loading it;
  the four numbers are the window to read, in pixels, and all of the picture without a width; then where the mouse is, or less than 0; `only`, which the introduction uses, is the one text
  to answer with where it is on the picture)
- in `{"id":2,"op":"analyze","text":"…","translate":true}`, `{"id":3,"op":"translate","text":"…"}`
- out, in order, all with the `id`:
  - `{"event":"blocks","blocks":["the most likely dialogue","other text on screen",…],"boxes":[[x,y,width,height],…],"lines":[[[x,y,width,height],…],…],"next":[-1,…],"parts":[[[x,y,width,height],…],…],"columns":[[x,y,width,height],…]}`
    (`read` only). One box for each block, around all its lines, and one for each line of each block, in pixels of the picture. A long text comes
    as several blocks of up to three lines. The overlay marks the text it shows with the boxes, steps through them from top to bottom, and adds
    lines to a text or takes them away: it joins the lines and asks to `analyze` them.
    Running text, as web pages and books have it, comes a sentence a block, at most 42 letters each, wherever its lines break (`reader/running.blood`).
    The sentence under the mouse is then the first block, and `next` is the number of the block that goes on after each, or -1: the overlay adds a
    sentence at a time there. `parts` is what a block takes of each line, which the overlay underlines, and `columns` the box of the whole text.
    The boxes of a game have none of these.
  - `{"event":"line","line":{"text":"…","words":[…]}}`
  - `{"event":"translation","text":"…"}` when asked for and a model is installed
  - `{"event":"done"}` or `{"event":"error","message":"…"}`

A word is what `yomibento/japanese.py` `analyze` returns today:
`{"surface","plain":true}` for punctuation and Latin text, otherwise
`{"surface","kana","romaji","base","type","note","parts":[{"text","note"}],"ladder":[{"form","ending","rule","meaning"}],"entries":[{"id","kanji":[],"kana":[],"common","senses":[{"pos_text":[],"misc_text":[],"gloss":[],"info":[],"example":[ja,en]|null}]}],"kanji":[{"literal","on":[],"kun":[],"meaning":[],"strokes","jlpt","grade"}]}`.
`ladder` has the steps of a conjugated word from the form that was read to the dictionary's: what each adds (`ending`), by which `rule`, and what it means.

## Study

`python -m yomibento study` opens its own window (Python server on `127.0.0.1:8777`, pages from `yomibento/web/`), `python -m yomibento host` is the online copy.
It reads no screen and translates nothing; its only model is the voice, loaded when a word is first listened to. The data lives in `study.sqlite`; the online copy syncs rows (`store.py`, `sync.py`).

The online copy follows the app's version (`online.py`): at each exchange the app says which one it is, and an older copy downloads that release's
`Ukiwa-online.tar.gz` into its data folder and goes on as it. Python, the dictionary and the voice stay those of the image, so what a new version needs
of them has to be asked for in `online.check`, which that version runs before it takes over.

## What people download

`packaging/bundle.py` makes one package for each system: `Ukiwa-Setup-x86_64.exe` (NSIS), `Ukiwa-x86_64.AppImage` and the archive
that `Casks/ukiwa.rb` gives to Homebrew. All three carry the same folder: a Python of their own in `python/`, the overlay in `dist/`,
Study and `install.py`, which does the same work as from the source. The models are downloaded by it, not carried: the translation
model's licence does not let us pass it on.

The app was called Yomibento until 0.2.3. People see the new name everywhere; what only programs read keeps the first one: the
data folder, the module and the commands, the headers, the variables, the Mac's identifier, the keys of the Windows registry. Each
release also has its packages under the names that 0.2.3 looks for when it updates itself (`packaging/bundle.py --names-before`), and
`tests/package.py --from 0.2.3` does such an update.

- **Windows** keeps the folder in `%LOCALAPPDATA%\Programs\Yomibento`.
- **The AppImage** copies the folder to `app/` in the data folder and opens it from there. KWin gives pictures of the screen only to a
  program whose place is in the menu, and an AppImage has a new place each time it runs.
- **Homebrew** keeps it in its Caskroom.

Study installs new versions itself (`yomibento/update.py`): it asks GitHub for the latest release, downloads the package of its system, checks
it against the checksum GitHub gives, and runs it without a window (on a Mac, `brew upgrade`). Then it becomes the new version; on Windows
the installer has to end it first and opens it again (`/REOPEN`). The page reloads when it finds a newer server. From the source, it only says
that there is a new version.

`checks.yml` tries Study and, through `overlay.yml`, builds, installs and tries all of this; it skips the overlay when a run built the same
programs already. `release.yml` does not build again: it publishes the files of the last run
whose programs are the same as the tag's. `packaging/release.sh` makes that tag, and before the merge it writes the checksum
in the cask. The page says what `CHANGELOG.md` says about the version.

## Freezing the game

Only the process of the active full-screen window, never a desktop, browser or our own process, and only
a game for which that was turned on in Study's settings. A game is told from others by its file,
with Steam's number, the prefix and the `.exe` under Wine, or what Java, Python or an emulator runs; what cannot be told is never stopped. Nor is a game with a
known guard against cheating beside its files. Whether a game is played online is not guessed. The game always resumes:
when the strip closes, when the overlay ends or crashes (a small guard process resumes it), and after 5 minutes at most.

## Games that hold the mouse

A game may keep the mouse for itself (an active X grab, which Wine makes of `ClipCursor`), and then no click comes to the strip. Only then, and only on Linux
so far, the strip takes mouse and keyboard with grabs of its own on the root window (`Stage.take_over`, `hands.blood`). Wine lets go of the mouse when it hears
that the keyboard went elsewhere, and takes it again by itself once it is given back. Nothing is sent to the game.

- Not before there is something to click, and not while a key or a button is down: the game has to hear it let go. Going back waits for the same, so that the
  click or the Esc that asked for it is not heard by the game.
- A click beside the strip gives both back, and the strip stays to be read. The shortcut brings the same strip back. Another window in front, Alt, the system's key
  and the keys of the desktop (`stroke`) give them back at once. If the overlay ends, the X server does.
- A game that does not let go of the mouse leaves the strip with the keys alone; one that keeps the keyboard too, with the shortcut, which closes it.
- `overlay/testdata/game.py bottom hold|grab|both` is a game of each kind.

## Rules

- No picture of the screen leaves the computer or stays on disk.
- Nothing is injected into a game or read from its memory. The overlay is for offline games; turn it off for online ones.
- No secrets in the repository.
