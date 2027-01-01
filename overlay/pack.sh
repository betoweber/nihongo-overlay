#!/bin/sh
# Packs dist/ for a release, with its checksum.
set -eu
cd "$(dirname "$0")/../dist"
cp ../LICENSE ../ADDITIONAL-TERMS.md ../TRADEMARKS.md .
(cd ../third_party && cat NOTICES.md shots/NOTICE.md shots/LICENSE jisho/LICENSE jisho/LICENSE-APACHE-2.0.txt) > NOTICES
case "$(uname -s)" in
Linux)
    name=yomibento-linux-x86_64.tar.gz
    tar -czf "$name" --owner=0 --group=0 yomibento libyomibento_ct2.so LICENSE ADDITIONAL-TERMS.md TRADEMARKS.md NOTICES
    sha256sum "$name" > "$name.sha256" ;;
Darwin)
    name=yomibento-macos-arm64.tar.gz
    COPYFILE_DISABLE=1 tar -czf "$name" "Yomibento.app" LICENSE ADDITIONAL-TERMS.md TRADEMARKS.md NOTICES
    shasum -a 256 "$name" > "$name.sha256" ;;
*)
    name=yomibento-windows-x86_64.zip
    python -m zipfile -c "$name" yomibento.exe yomibento_ct2.dll LICENSE ADDITIONAL-TERMS.md TRADEMARKS.md NOTICES
    sha256sum "$name" > "$name.sha256" ;;
esac
rm LICENSE ADDITIONAL-TERMS.md TRADEMARKS.md NOTICES
