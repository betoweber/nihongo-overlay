#!/bin/sh
# Builds the overlay into dist/: the program and the bridge to the translation library.
# Needs Blood 0.0.28, Clang, curl and python3. On Linux also the X11, Xext, Xrandr, XRes and D-Bus
# development packages; on Windows a Visual Studio prompt with Git's sh.
set -eu
cd "$(dirname "$0")/.."
mkdir -p dist
ending=
case "$(uname -s)" in Linux | Darwin) ;; *) ending=.exe ;; esac
(cd overlay && blood build --release -o "../dist/yomibento$ending")
translate/shim/build.sh dist
if [ "$(uname -s)" = Darwin ]; then
    app="dist/Yomibento.app"
    rm -rf "$app" && mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
    mv dist/yomibento dist/libyomibento_ct2.dylib "$app/Contents/MacOS"
    cp overlay/native/Info.plist "$app/Contents"
    cp overlay/native/icon.icns "$app/Contents/Resources"
    # Without an Apple account. macOS ties the permission to see the screen to this exact build.
    codesign -f --deep -s - "$app"
fi
