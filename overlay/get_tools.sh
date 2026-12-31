#!/bin/sh
# Installs what overlay/build.sh needs. Ubuntu 24.04 or Debian, as root: Clang, development packages and
# Blood. macOS and Windows (in Git's sh): Blood, into ~/blood; they bring their own Xcode or Visual Studio
# with Clang.
set -eu
version=0.0.28
case "$(uname -s)" in
Linux)
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends clang lld curl ca-certificates git python3 \
        libx11-dev libxext-dev libxrandr-dev libxres-dev libdbus-1-dev libfreetype6 libx11-xcb1 squashfs-tools >/dev/null
    name=linux-x86_64.tar.gz sum=6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b folder=/opt/blood ;;
Darwin) name=macos-arm64.tar.gz sum=67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1 folder=$HOME/blood ;;
*) name=windows-x86_64.zip sum=096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b folder=$HOME/blood ;;
esac
mkdir -p "$folder"
file=$folder/blood-$name
curl -fsSL --retry 5 --retry-delay 5 --retry-all-errors -o "$file" "https://github.com/anomalyco/blood/releases/download/v$version/blood-$version-$name"
got=$( (sha256sum "$file" 2>/dev/null || shasum -a 256 "$file") | cut -d' ' -f1)
[ "$got" = "$sum" ] || { echo "Blood: wrong checksum" >&2; exit 1; }
case $name in *.zip) python -m zipfile -e "$file" "$folder" ;; *) tar -xzf "$file" -C "$folder" ;; esac
rm "$file"
if [ "$(uname -s)" = Linux ]; then ln -sf "$folder/blood" /usr/local/bin/blood
elif [ -n "${GITHUB_PATH:-}" ]; then (if [ -d "$folder/bin" ]; then cd "$folder/bin"; else cd "$folder"; fi && if command -v cygpath >/dev/null; then cygpath -w "$PWD"; else pwd; fi) >> "$GITHUB_PATH"
else echo "Blood is in $folder: add it to PATH"; fi
