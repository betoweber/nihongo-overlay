#!/bin/sh
# Installs Ukiwa on Linux, for you alone and without an administrator's password:
#
#   curl -fsSL https://betoweber.github.io/ukiwa/install.sh | sh
#
# Run it again to update. What comes after `sh -s --` changes what it does:
#   --no-translation   leaves out the automatic translation (1 GB to download, 270 MB kept)
#   --remove           takes Ukiwa away; your words stay
#
# It downloads the AppImage of the latest release, compares its checksum and has it install itself, which is
# the same as opening it and choosing Install. Nothing happens before the last line: half a download does nothing.

say() { if [ "$portuguese" ]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi; }
stop() { say "$@" >&2; exit 1; }

suitable() {
    { [ "$(uname -s)" = Linux ] && case "$(uname -m)" in x86_64 | amd64) ;; *) false ;; esac; } ||
        stop "This is for 64-bit Linux on Intel or AMD. For Windows and macOS: $page" \
             "Isto é para Linux de 64 bits em Intel ou AMD. Para Windows e macOS: $page"
    [ "$(id -u)" != 0 ] ||
        stop "Run it as yourself, without sudo: Ukiwa is installed for one person." \
             "Execute com o seu usuário, sem sudo: o Ukiwa é instalado para uma pessoa."
    # "glibc 2.41"; nothing at all on systems with another C library, such as Alpine.
    libc=$(getconf GNU_LIBC_VERSION 2>/dev/null) || libc=
    minor=${libc#glibc 2.}
    case "$minor" in '' | *[!0-9]*) minor=0 ;; esac
    [ "$minor" -ge 38 ] ||
        stop "This Linux is too old or too different for Ukiwa. It needs Ubuntu 24.04, Debian 13, Fedora 39, a current SteamOS or newer." \
             "Este Linux é antigo ou diferente demais para o Ukiwa. Ele precisa de Ubuntu 24.04, Debian 13, Fedora 39, um SteamOS atual ou mais novo."
    for tool in curl sha256sum mktemp; do
        command -v "$tool" >/dev/null || stop "Install $tool first." "Instale $tool primeiro."
    done
}

remove() {
    [ -x "$app/python/bin/python3" ] || stop "Ukiwa is not installed here." "O Ukiwa não está instalado aqui."
    "$app/python/bin/python3" "$app/install.py" --remove </dev/null
}

# Without somebody to ask, as the AppImage does by itself: with the translation.
ask() {
    [ -z "$without" ] && [ -t 1 ] && { : </dev/tty; } 2>/dev/null || return 0
    say "Automatic translation too? It downloads about 1 GB and keeps 270 MB. For research only, not commercial use." \
        "Instalar também a tradução automática? Ela baixa cerca de 1 GB e guarda 270 MB. Só para pesquisa, sem uso comercial."
    if [ "$portuguese" ]; then printf '[S/n] '; else printf '[Y/n] '; fi
    read -r answer </dev/tty || answer=
    case "$answer" in [nN]*) without=--no-translation ;; esac
}

main() {
    set -eu
    page=https://github.com/betoweber/yomibento
    from=${UKIWA_FROM:-$page/releases/latest/download}
    app=${YOMIBENTO_DATA:-${XDG_DATA_HOME:-$HOME/.local/share}/yomibento}/app
    file=Ukiwa-x86_64.AppImage portuguese='' without=''
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in pt*) portuguese=yes ;; esac
    suitable
    for option; do
        case "$option" in
            --no-translation) without=$option ;;
            --remove) remove; return ;;
            *) stop "What is $option? There are --no-translation and --remove." "O que é $option? Existem --no-translation e --remove." ;;
        esac
    done
    ask

    # Not in /tmp, from where some systems let no program run.
    cache=${XDG_CACHE_HOME:-$HOME/.cache}
    mkdir -p "$cache"
    folder=$(mktemp -d "$cache/ukiwa.XXXXXX")
    trap 'rm -rf "$folder"' EXIT
    trap 'exit 130' INT TERM HUP
    say "Downloading Ukiwa…" "Baixando o Ukiwa…"
    { curl -fsSL --retry 3 -o "$folder/sum" "$from/$file.sha256" && curl -fL --retry 3 --progress-bar -o "$folder/$file" "$from/$file"; } ||
        stop "It could not be downloaded. Check your connection and run the same line again." \
             "Não foi possível baixar. Confira a sua conexão e execute a mesma linha de novo."
    wanted=$(cut -d' ' -f1 "$folder/sum")
    found=$(sha256sum "$folder/$file" | cut -d' ' -f1)
    [ "$wanted" = "$found" ] ||
        stop "The file did not arrive as it was published, and nothing was installed. Run the same line again." \
             "O arquivo não chegou como foi publicado, e nada foi instalado. Execute a mesma linha de novo."
    chmod +x "$folder/$file"
    # Unpacked there and then, so that it needs no FUSE.
    TMPDIR=$folder APPIMAGE_EXTRACT_AND_RUN=1 "$folder/$file" --install $without </dev/null ||
        stop "Something could not be installed. Run the same line again: it goes on from where it stopped." \
             "Alguma parte não pôde ser instalada. Execute a mesma linha de novo: ela continua de onde parou."
    say "
To begin, open Ukiwa Study.
To remove it, run the same line with  sh -s -- --remove  at the end. Your words stay." "
Para começar, abra o Ukiwa Study no menu de aplicativos.
Para remover, execute a mesma linha com  sh -s -- --remove  no fim. As suas palavras ficam."
}

main "$@"
