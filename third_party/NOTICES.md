# Third-party notices

What Yomibento contains or downloads, besides the code of Jisho Lens and Bloodshot (their
licences are in `third_party/jisho/LICENSE` and `third_party/shots/LICENSE`).

## Kuromoji and IPADIC

Yomibento splits sentences into words with `core/token/tokenizer.blood`, which ports the tokenizer of Kuromoji, a Japanese
morphological analyzer. `core/tools/pack_ipadic.py` repacks Kuromoji's IPADIC
model into the one file that the port reads:

- Kuromoji, <https://github.com/atilika/kuromoji>, `com.atilika.kuromoji:kuromoji-core` and
  `com.atilika.kuromoji:kuromoji-ipadic` version 0.9.0. Copyright 2010-2015
  Atilika Inc. and contributors. Licensed under the Apache License, Version
  2.0; the full text is in
  `third_party/jisho/LICENSE-APACHE-2.0.txt`.
- The IPADIC model is `mecab-ipadic-2.7.0-20070801`, obtained from
  <https://atilika.com/releases/mecab-ipadic/mecab-ipadic-2.7.0-20070801.tar.gz>.
  Nara Institute of Science and Technology (NAIST) holds the copyright. Use,
  reproduction, and distribution of the data is permitted, provided that any
  copy includes the NAIST and ICOT notices below.

NAIST disclaimer and ICOT Free Software conditions, as distributed with IPADIC:

> Nara Institute of Science and Technology (NAIST), the copyright holders,
> disclaims all warranties with regard to this software, including all implied
> warranties of merchantability and fitness, in no event shall NAIST be liable
> for any special, indirect or consequential damages or any damages whatsoever
> resulting from loss of use, data or profits, whether in an action of
> contract, negligence or other tortuous action, arising out of or in connection
> with the use or performance of this software.
>
> A large portion of the dictionary entries originate from ICOT Free Software.
> The following conditions for ICOT Free Software applies to the current
> dictionary as well.
>
> Each User may also freely distribute the Program, whether in its original form
> or modified, to any third party or parties, PROVIDED that the provisions of
> Section 3 ("NO WARRANTY") will ALWAYS appear on, or be attached to, the
> Program, which is distributed substantially in the same form as set out herein
> and that such intended distribution, if actually made, will neither violate or
> otherwise contravene any of the laws and regulations of the countries having
> jurisdiction over the User or the intended distribution itself.
>
> NO WARRANTY
>
> The program was produced on an experimental basis in the course of the research
> and development conducted during the project and is provided to users as so
> produced on an experimental basis. Accordingly, the program is provided
> without any warranty whatsoever, whether express, implied, statutory or
> otherwise. The term "warranty" used herein includes, but is not limited to,
> any warranty of the quality, performance, merchantability and fitness for a
> particular purpose of the program and the nonexistence of any infringement or
> violation of any right of any third party.
>
> Each user of the program will agree and understand, and be deemed to have
> agreed and understood, that there is no warranty whatsoever for the program
> and, accordingly, the entire risk arising from or otherwise connected with the
> program is assumed by the user.
>
> Therefore, neither ICOT, the copyright holder, or any other organization that
> participated in or was otherwise related to the development of the program and
> their respective officials, directors, officers and other employees shall be
> held liable for any and all damages, including, without limitation, general,
> special, incidental and consequential damages, arising out of or otherwise in
> connection with the use or inability to use the program or any product,
> material or result produced or otherwise obtained by using the program,
> regardless of whether they have been advised of, or otherwise had knowledge
> of, the possibility of such damages at any time during the project or
> thereafter. Each user will be deemed to have agreed to the foregoing by his or
> her commencement of use of the program. The term "use" as used herein
> includes, but is not limited to, the use, modification, copying and
> distribution of the program and the production of secondary products from the
> program.
>
> In the case where the program, whether in its original form or modified, was
> distributed or delivered to or received by a user from any person,
> organization or entity other than ICOT, unless it makes or grants independently
> of ICOT any specific warranty to the user in writing, such person,
> organization or entity, will also be exempted from and not be held liable to
> the user for any such damages as noted above as far as the program is
> concerned.

## PP-OCRv6

The installer downloads the PP-OCRv6 small text detection and recognition models of PaddleOCR,
<https://github.com/PaddlePaddle/PaddleOCR>, licensed under the Apache License, Version 2.0.
It also downloads PP-OCRv6 manga, the same models trained on comics (the Manga109-s data set) by
Kellenok, <https://huggingface.co/Kellenok/PP-OCRv6_manga>, licensed under the Apache License,
Version 2.0.

## Deconjugation rules

The steps of a conjugated word come from `third_party/jisho/core/text`: the rules of Jiten
(<https://github.com/Sirush/Jiten>), which credits JL (<https://github.com/rampaa/JL>) and Nazeka,
and the port of their deconjugator in Jisho Lens, both Apache License, Version 2.0.

## ONNX Runtime

The installer downloads ONNX Runtime, which runs the text recognition,
<https://github.com/microsoft/onnxruntime>, Copyright (c) Microsoft
Corporation, licensed under the MIT License. The permission text at the end applies.

## CTranslate2

The installer downloads CTranslate2, <https://github.com/OpenNMT/CTranslate2>, which runs the translation
model. `translate/shim/ct2.cpp` is built with its headers and those of spdlog. Copyright (c) 2018- SYSTRAN,
copyright (c) 2019- The OpenNMT Authors, and copyright (c) 2016-present Gabi Melman and spdlog contributors,
all under the MIT License. The permission text at the end applies.

## Blood

The overlay contains Blood's standard library and its `bsqlite` and `image` packages,
<https://github.com/anomalyco/blood>, licensed under the MIT License. The permission text at the end applies, with this notice:

> Copyright (c) 2026 Anomaly

Blood's library includes code and data from other projects, among them the
Unicode Character Database, Zstandard, libdeflate, and Żmij.
<https://github.com/anomalyco/blood/blob/v0.0.28/THIRD-PARTY-NOTICES.md> lists
them with their licenses.

## Permission text of the MIT License

> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

## In the ready-made packages only

The AppImage, the Windows installer and the Homebrew package also carry:

- Python 3.13, from <https://github.com/astral-sh/python-build-standalone>. Copyright Python Software Foundation; its licence is
  in the package, in `python/lib/python3.13/LICENSE.txt` or `python/LICENSE.txt`.
- py-fsrs, <https://github.com/open-spaced-repetition/py-fsrs>, MIT licence, and certifi, <https://github.com/certifi/python-certifi>,
  Mozilla Public License 2.0. Their licences are beside them in `site-packages`.
- In the AppImage, the AppImage runtime, <https://github.com/AppImage/type2-runtime>, MIT licence.
