# Third-party notices

What Ukiwa contains or downloads, besides the code of Jisho Lens and Bloodshot (their
licences are in `third_party/jisho/LICENSE` and `third_party/shots/LICENSE`).

## Kuromoji and IPADIC

Ukiwa splits sentences into words with `core/token/tokenizer.blood`, which ports the tokenizer of Kuromoji, a Japanese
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

## JMdict and KANJIDIC2

The installer builds the dictionary from JMdict and KANJIDIC2, as packed by jmdict-simplified,
<https://github.com/scriptin/jmdict-simplified>. These files are the property of the Electronic Dictionary
Research and Development Group, <https://www.edrdg.org/>, and are used in conformance with the Group's
licence, <https://www.edrdg.org/edrdg/licence.html>: Creative Commons Attribution-ShareAlike 4.0 International,
<https://creativecommons.org/licenses/by-sa/4.0/>. About the files:
<https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project> and
<https://www.edrdg.org/wiki/index.php/KANJIDIC_Project>. Each version of Ukiwa takes a recent edition of them.

`yomibento/web/kana-words.json`, the example words for the kana, comes from JMdict. That file is not under
the licence of the rest of Ukiwa: it is licensed under CC BY-SA 4.0 as well. We chose the words,
shortened the meanings and added the Portuguese ones.

## Tatoeba

The example sentences in the dictionary were written by the contributors of Tatoeba, <https://tatoeba.org>,
and are licensed under Creative Commons Attribution 2.0 France, <https://creativecommons.org/licenses/by/2.0/fr/>.

## Kokoro

The installer downloads the voice, Kokoro-82M by hexgrad, <https://huggingface.co/hexgrad/Kokoro-82M>, in the
ONNX form of <https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX>, licensed under the Apache License,
Version 2.0. Its voices jf_gongitsune, jf_nezumi, jf_tebukuro and jm_kumo learned from recordings of Koniwa,
<https://github.com/koniwa/koniwa>, licensed under Creative Commons Attribution 3.0,
<https://creativecommons.org/licenses/by/3.0/>.

The sentence and the words to hear on the download page, in `site/voice/`, were made with that voice (jf_alpha), except よ, を and か,
which are the recordings of Fukujinzuke credited below under Sounds of the kana.

## Sugoi V4

Only when automatic translation is chosen, the installer downloads the Sugoi V4 model by MingShiba,
<https://sugoitoolkit.com>, from <https://huggingface.co/entai2965/sugoi-v4-ja-en-ctranslate2>, and makes it smaller
on your computer. It is no open-source model. It comes under terms of use of Nippon Telegraph and Telephone
Corporation: it "can only be used for research purposes involving information analysis" and "is not available for
commercial use", <https://huggingface.co/entai2965/sugoi-v4-ja-en-ctranslate2/blob/main/LICENSE>. The same text is
installed beside the model.

## Fredoka

The letters of the titles in Study are Fredoka, <https://github.com/hafontia/Fredoka-One>, under the SIL Open Font License,
Version 1.1. The full text is in `yomibento/web/fredoka-licence.txt`.

## Noto Sans CJK

The Japanese letters of the download page, `site/jp-400.woff2` and `site/jp-700.woff2`, are Noto Sans CJK JP,
<https://github.com/notofonts/noto-cjk>, © 2014-2021 Adobe, under the SIL Open Font License, Version 1.1.
Change: only the letters which the page uses were kept. The full text is in `site/fonts-licence.txt`.

## Logos on the download page

The download page marks its buttons with the logos of Windows, Linux (the penguin Tux), Apple and GitHub, drawn in one colour.
The drawings in `site/src/logos/` are from Simple Icons 11.0.0, <https://github.com/simple-icons/simple-icons>, which gives
them under CC0 1.0. That covers the drawings, not the marks: Windows is a trademark of Microsoft, the Apple logo is a
trademark of Apple Inc., GitHub is a trademark of GitHub, Inc., and Linux is a registered trademark of Linus Torvalds; Tux was drawn by Larry Ewing
(lewing@isc.tamu.edu) with The GIMP. They only say for which system a download is, and where the source is. Ukiwa has no connection with their
owners, who neither made nor approved it.

## Sounds of the kana

`yomibento/web/audio/` has the 104 kana as recorded by Fukujinzuke for Lingua Libre,
<https://commons.wikimedia.org/wiki/Category:Lingua_Libre_pronunciation_by_Fukujinzuke>, licensed under the
Creative Commons Attribution 4.0 International licence, <https://creativecommons.org/licenses/by/4.0/>.
Changes: the silence at both ends was cut, the volume was made even, and the files were saved as MP3 under
other names.

## ONNX Runtime

The installer downloads ONNX Runtime, which runs the text recognition,
<https://github.com/microsoft/onnxruntime>, Copyright (c) Microsoft
Corporation, licensed under the MIT License. The permission text at the end applies.

## CTranslate2

The installer downloads CTranslate2, <https://github.com/OpenNMT/CTranslate2>, which runs the translation
model. `translate/shim/ct2.cpp` is built with its headers and those of spdlog. Copyright (c) 2018- SYSTRAN,
copyright (c) 2019- The OpenNMT Authors, and copyright (c) 2016-present Gabi Melman and spdlog contributors,
all under the MIT License. The permission text at the end applies.

The CTranslate2 library for Linux and Windows contains the Intel oneAPI Math Kernel Library, which is not open source:
Copyright (c) Intel Corporation, under the Intel Simplified Software License,
<https://www.intel.com/content/www/us/en/developer/articles/license/onemkl-license-faq.html>. Beside it come the OpenMP
runtime of GCC on Linux (GPL 3.0 with the GCC Runtime Library Exception) and Intel's on Windows.

## Microsoft Visual C++ runtime

On Windows computers that lack it, the installer downloads Microsoft's C and C++ runtime, from
<https://pypi.org/project/msvc-runtime/>. Copyright (c) Microsoft Corporation, under the licence terms of Visual Studio.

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
- Only the AppImage: the program that opens it, from <https://github.com/AppImage/type2-runtime>, MIT licence. It contains musl libc (MIT),
  libfuse (LGPL 2.1), squashfuse (BSD 2-clause), Zstandard (BSD) and zlib (zlib licence). That page has their licences and source.
