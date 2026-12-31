# Changelog

What changed in each version of Yomibento.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-12-31

Version 0.1.0 cannot update itself: install this one by hand, one last time. Your words stay.

### Added

- **Study installs new versions.** It looks once a day and tells you, or installs them when you close it. Choose in **Settings → 更新 New versions**, where you can also turn it off.
- **Choose the shortcut with one click.** Click it in the settings of the Overlay or of Study and press the new keys. On KDE and GNOME you no longer need the system's keyboard settings. On Sway and similar the shortcut stays in their configuration.
- **Start with the computer.** The Overlay and Study can each open when you turn the computer on.
- **Study is one click from the game.** A book on the strip opens it.
- **700 example words for the kana.** The hint shows one word with the letter, with arrows to the others, and you can save the word. The letters also come in a more varied order.
- **Lines as a list or as a grid.** In a wide window, two lines fit beside each other.
- **The online copy says words too.** And when the voice is missing, Study tells you.

### Changed

- **One theme, language and level everywhere.** What you choose in the Overlay, in Study or in the online copy counts for all three; the latest choice wins.
- **The Overlay reads the monitor you are using.** The strip opens where the text is, and you can drag it to another monitor. The setting for the monitor is gone.
- **"si" is asked again as "shi".** Other spellings, such as si, ti and hu, are neither right nor wrong: the practice shows the usual one and lets you type it.
- **Every theme has the octopus**, Plain too.

### Fixed

- **Icons are no longer read as words.** Symbols on the screen, such as those of a chat window, could show up as Japanese words.
- **Pages stay still.** The kana hint, the side menu and the scrollbar no longer push anything around.
- **The Overlay finds Study when opened from the application menu.** Before, words could stay silent there.
- **On a Mac with two monitors, dragging the strip works.** The Overlay got the positions of the monitors wrong.

## [0.1.0] - 2026-12-30

The first version: the Overlay, which reads the screen and explains Japanese over any game or window, and Yomibento Study, which keeps your words and helps you remember them. For Windows, Linux and macOS.

[Unreleased]: https://github.com/betoweber/yomibento/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/betoweber/yomibento/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/betoweber/yomibento/releases/tag/v0.1.0
