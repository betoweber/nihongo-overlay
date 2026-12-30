#!/bin/sh
# What Homebrew runs to install and to remove (Casks/yomibento.rb); the arguments go to install.py.
set -eu
cd "$(dirname "$0")/.."
# Not signed with an Apple account, so macOS would refuse to open it.
/usr/bin/xattr -dr com.apple.quarantine "$PWD"
exec python/bin/python3 -u install.py "$@"
