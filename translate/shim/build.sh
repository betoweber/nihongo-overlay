#!/bin/sh
# Builds the shim over CTranslate2, to ship beside the program. Usage: build.sh FOLDER
# Needs curl, python3 and clang++ or g++; on Windows Git's sh inside a Visual Studio prompt.
set -eu
[ $# = 1 ] || { echo "usage: $0 FOLDER" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
out=$(cd "$1" && pwd)
cache=${XDG_CACHE_HOME:-$HOME/.cache}/yomibento-build
source=$cache/CTranslate2-4.9.5
mkdir -p "$cache"

if [ ! -d "$source" ]; then
    curl -fL --retry 3 -o "$cache/headers.part" https://github.com/OpenNMT/CTranslate2/archive/refs/tags/v4.9.5.tar.gz
    sum=$( (sha256sum "$cache/headers.part" 2>/dev/null || shasum -a 256 "$cache/headers.part") | cut -d' ' -f1)
    [ "$sum" = 8a98d73fc887ffc41562cacc28b49607df3450b66b9517a57ac0b22a625471e5 ] || { echo "wrong checksum" >&2; exit 1; }
    rm -rf "$cache/unpack" && mkdir "$cache/unpack"
    # The headers only; some of the rest are links, which Windows refuses.
    tar -xzf "$cache/headers.part" -C "$cache/unpack" CTranslate2-4.9.5/include CTranslate2-4.9.5/third_party/spdlog 2>/dev/null ||
        tar -xzf "$cache/headers.part" -C "$cache/unpack" CTranslate2-4.9.5/include
    mv "$cache/unpack/CTranslate2-4.9.5" "$source"
    rm -rf "$cache/unpack" "$cache/headers.part"
fi
python=$(command -v python3 || command -v python)
YOMIBENTO_DATA=$cache/data "$python" "$here/../../models.py" library
lib=$cache/data/lib
compiler=${CXX:-$(command -v clang++ || echo g++)}
common="-O2 -std=c++17 -I$source/include -I$source/third_party"

case "$(uname -s)" in
Linux) "$compiler" -shared -fPIC -s $common "$here/ct2.cpp" "$lib/libctranslate2.so" -o "$out/libyomibento_ct2.so" ;;
Darwin)
    # Its calls are found when it is opened, in the library that is open by then.
    "$compiler" -shared -fPIC -mmacosx-version-min=15.0 -undefined dynamic_lookup $common "$here/ct2.cpp" -o "$out/libyomibento_ct2.dylib"
    codesign -f -s - "$out/libyomibento_ct2.dylib" ;;
*)
    cd "$cache"
    export MSYS2_ARG_CONV_EXCL='*'
    { echo "LIBRARY ctranslate2.dll"; echo EXPORTS; dumpbin /exports "$(cygpath -w "$lib/ctranslate2.dll")" | tr -d '\r' | awk '$1 ~ /^[0-9]+$/ && $3 ~ /^[0-9A-F]+$/ && $4 ~ /^\?/ {print "    " $4}'; } > ct2.def
    lib /nologo /machine:x64 /def:ct2.def /out:ct2.lib
    cl /nologo /LD /O2 /EHsc /MD /std:c++17 "/I$(cygpath -w "$source/include")" "/I$(cygpath -w "$source/third_party")" \
        "$(cygpath -w "$here/ct2.cpp")" "/Fe:$(cygpath -w "$out/yomibento_ct2.dll")" /link ct2.lib
    rm -f "$out/yomibento_ct2.lib" "$out/yomibento_ct2.exp" ;;
esac
