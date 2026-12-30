#!/bin/sh
# Usage: tools/get_dictionary.sh FOLDER -> FOLDER/jmdict.json and FOLDER/kanjidic.json
set -eu
v='3.6.2%2B20261228215504'; n='3.6.2+20261228215504'
from=https://github.com/scriptin/jmdict-simplified/releases/download/$v
mkdir -p "$1"; cd "$1"
curl -fsSL "$from/jmdict-examples-eng-$n.json.tgz" | tar xzO > jmdict.json
curl -fsSL "$from/kanjidic2-en-$n.json.tgz" | tar xzO > kanjidic.json
