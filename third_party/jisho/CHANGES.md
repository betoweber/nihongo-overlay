# Changes to Jisho Lens

- The tokenizer (`core/token/tokenizer.blood`) with the tool that packs its model (`core/tools/pack_ipadic.py`), and the deinflector with its rules and two text helpers (`core/text/`), all as they were.
- The English phrases for each step of a conjugated word are ported from `DeinflectionPhrase.kt` to `reader/ladder.blood`.
- `core/package.blood` names just that.
- Some of `reader/ocr.blood` and `reader/ocr.c` is ported from Jisho Lens' `ocr/ocr.blood` and `ocr/ort.c`.
