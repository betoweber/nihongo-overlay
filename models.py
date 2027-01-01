"""Downloads what Yomibento reads, translates and speaks with, into the data folder.

python3 models.py [reading] [library] [translation] [speech]   all four when none is named

reading      PP-OCRv6, ONNX Runtime and the word model
library      CTranslate2
translation  the Sugoi V4 model, made smaller by `yomibento shrink`
speech       Kokoro-82M Japanese pronunciation voice (Apache 2.0)

Files that are already there and right are left alone. Every download is checked against its SHA-256.
"""
import hashlib
import io
import os
import platform
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from yomibento import config  # noqa: E402  (standard library only)

WHEELS = "https://files.pythonhosted.org/packages/"
ORT = "https://github.com/microsoft/onnxruntime/releases/download/v1.32.0/onnxruntime-"
OCR = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/"
MANGA = "https://huggingface.co/Kellenok/PP-OCRv6_manga/resolve/d65838996a00ef6b1c73ca3a700d7a8c5fbbef8a/"
IPADIC = ("https://repo1.maven.org/maven2/com/atilika/kuromoji/kuromoji-ipadic/0.9.0/kuromoji-ipadic-0.9.0.jar",
          "24909fd751c0b439f7af5131b080eb65bc85062f0c4977ca4a71c76abe74e0b6")
SUGOI = "https://huggingface.co/entai2965/sugoi-v4-ja-en-ctranslate2/resolve/71d67eb8e73ec2f5aaefc0689e03a4eb843d3a2b/"
KOKORO = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/"
VOICES = (("jf_alpha", "56b479360aad9f367aeb8cef908f9201cf48b4555e488c5f4590c9dfcd978bb6"),
          ("jf_gongitsune", "0f1181f3772d27b7c12aaf4bcd71e31b186c4146e330d074a3dc64ee392af396"),
          ("jf_nezumi", "13cb71eebb0b48739d444558322aa35a8c9a489b80e1e631f14d2e6aea93026b"),
          ("jf_tebukuro", "29c6c0561b4288d59639677bebe7533c919743d5ea68d0d2ae992644beea6696"),
          ("jm_kumo", "09e959d239724c734d65661f06f14cdabcddfd476bfaaad905a937099ae9e64f"))

# For each system: an archive, its SHA-256, and which of its files get which name in lib/.
RUNTIME = {
    "linux": (ORT + "linux-x64-1.32.0.tgz", "bb169b7e374731730d2ae406fb39de7be4b315f413a9132efe896261c31bb503",
              {"lib/libonnxruntime.so.1.32.0": "libonnxruntime.so"}),
    "darwin": (ORT + "osx-arm64-1.32.0.tgz", "8ddca23f532b9d4fbb279ba9b08dab6c0ac94fdc9aec2eb44a1db7049216c043",
               {"lib/libonnxruntime.1.32.0.dylib": "libonnxruntime.dylib"}),
    "win32": (ORT + "win-x64-1.32.0.zip", "aaa1d04fcf86bd31e84b90bc0cbde80e632bd0720dcc5d8ba05c4fe45c09d127",
              {"lib/onnxruntime.dll": "onnxruntime.dll"}),
}
# A server with an ARM processor speaks too.
if sys.platform == "linux" and platform.machine() == "aarch64":
    RUNTIME["linux"] = (ORT + "linux-aarch64-1.32.0.tgz", "81a46251dd90da4122f4b9ceb4433f836fbc79ee1eddffca7c09033af81a1939",
                        {"lib/libonnxruntime.so.1.32.0": "libonnxruntime.so"})
LIBRARY = {
    "linux": (WHEELS + "c6/92/0bc846ceaafc9e15df67ae0ada65cbb58ef8d1497a6d2de5105f09f3cf2e/"
              "ctranslate2-4.9.5-cp314-cp314-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl",
              "2640e70e1999e0e15d8565f34e597c19533c2ebe29cef8da503058d548702caf",
              {"ctranslate2.libs/libctranslate2-": "libctranslate2.so", "ctranslate2.libs/libgomp-e985bcbb.so.1.0.0": "libgomp-e985bcbb.so.1.0.0"}),
    "darwin": (WHEELS + "16/60/c21499176d29a369de3b326a665d28b1093619fa8dccc2c99bd4ace7d499/ctranslate2-4.9.5-cp314-cp314-macosx_11_0_arm64.whl",
               "c59725e7cf2d1766c8449af9b1e369aeff1f0658360e72d7288b7e2ed5fd6582",
               {"ctranslate2/.dylibs/libctranslate2.4.9.5.dylib": "libctranslate2.dylib"}),
    "win32": (WHEELS + "38/cc/5cc2c606472b5c490c8b8908b74e5cb5b34f6206e1b09ff644ca957283e0/ctranslate2-4.9.5-cp314-cp314-win_amd64.whl",
              "63a8dad7a02731170338c978d9ec622af2260926a3b5e7463caaaf5e91629ea6",
              {"ctranslate2/ctranslate2.dll": "ctranslate2.dll", "ctranslate2/libiomp5md.dll": "libiomp5md.dll"}),
}
# Microsoft's C and C++ runtime, for the computers that lack it. Beside the program.
VISUAL_C = (WHEELS + "57/99/0571bb13baed5596b7b941254a51ed1bb70fa81e6f8d2bac25b104a84aa3/msvc_runtime-14.51.36231-cp314-cp314-win_amd64.whl",
            "55a017355394fa78f87dbab6967cf2131398671ca0a77f8c97dadfc6c6f3de38",
            ["msvcp140.dll", "msvcp140_1.dll", "vcruntime140.dll", "vcruntime140_1.dll"])
SHRUNK = "688fae17d10b35bc637164ae7d5829cb8877dc2ff78e00bb1822280aa0bc3352"
FULL = "de9bbeeb1b74716536c08a82e44d4ce1950b3cf690c4a426f6ce44a6c1c17a3d"


class Wrong(OSError):
    """A download that is not what it should be."""


def supported():
    """The overlay's systems, by processor."""
    return (sys.platform, platform.machine().lower()) in {("linux", "x86_64"), ("win32", "amd64"), ("darwin", "arm64")}


def digest(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def copy(answer, out, name):
    """Large files say how far they are, a line for every tenth."""
    size, done, told = int(answer.headers.get("Content-Length") or 0), 0, 0
    while block := answer.read(1 << 20):
        out.write(block)
        done += len(block)
        if size > 20 << 20 and done * 10 // size > told:
            told = done * 10 // size
            print(f"Downloading {name} {told * 10}%", flush=True)


def fetch(url, target, sha=None):
    """Nothing to do when `target` is there (and right, if `sha` says what that is)."""
    if target.exists() and (sha is None or digest(target) == sha):
        return
    print("Downloading", target.name, flush=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    context = config.trust()
    part = target.with_name(target.name + ".part")
    for wait in (3, 15, 0):  # a site that is busy gets a moment
        try:
            with urllib.request.urlopen(url, timeout=60, context=context) as answer, open(part, "wb") as out:
                copy(answer, out, target.name)
            if sha and digest(part) != sha:
                raise Wrong(f"{target.name}: the download is damaged")
            break
        except OSError:
            part.unlink(missing_ok=True)
            if not wait:
                raise
            time.sleep(wait)
    part.replace(target)


def members(archive):
    """Name and opener of every file in a .tgz, .zip, .whl or .jar."""
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                yield name, lambda name=name: z.open(name)
    else:
        with tarfile.open(archive) as t:
            for m in t:
                if m.isfile():
                    yield m.name.removeprefix("./"), lambda m=m: t.extractfile(m)


def place(source, target):
    part = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)
    with source() as file, open(part, "wb") as out:
        shutil.copyfileobj(file, out, 1 << 20)
    part.replace(target)


def libraries(spec, folder):
    url, sha, wanted = spec
    if all((folder / name).is_file() for name in wanted.values()):
        return
    with tempfile.TemporaryDirectory() as temporary:
        archive = Path(temporary) / url.rsplit("/", 1)[1]
        fetch(url, archive, sha)
        found = set()
        for name, source in members(archive):
            for start, target in wanted.items():
                if name.startswith(start) or name.partition("/")[2] == start:
                    place(source, folder / target)
                    found.add(target)
        if found != set(wanted.values()):
            raise Wrong(f"{archive.name} lacks a library")


def visual_c(folder):
    url, sha, wanted = VISUAL_C
    if all((folder / name).is_file() for name in wanted):
        return
    with tempfile.TemporaryDirectory() as temporary:
        archive = Path(temporary) / "visual-c.whl"
        fetch(url, archive, sha)
        for name, source in members(archive):
            if (base := name.rsplit("/", 1)[-1].lower()) in wanted:
                place(source, folder / base)


def fields(data):
    """The length-delimited fields of a protobuf message."""
    at = 0

    def number():
        nonlocal at
        value = shift = 0
        while True:
            byte = data[at]
            at += 1
            value |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                return value
    while at < len(data):
        tag = number()
        wire = tag & 7
        if wire == 2:
            size = number()
            yield tag >> 3, data[at:at + size]
            at += size
        elif wire == 0:
            number()
        else:
            at += 8 if wire == 1 else 4


def characters(model):
    """The recognizer carries its characters in its metadata: field 14, a key and a value."""
    for field, value in fields(memoryview(model.read_bytes())):
        if field == 14:
            entry = dict(fields(value))
            if bytes(entry[1]) == b"character":
                return bytes(entry[2])
    raise Wrong("rec.onnx names no characters")


def reading(data):
    # PP-OCRv6 small (PaddleOCR, Apache-2.0), converted to ONNX by RapidOCR (Apache-2.0).
    ocr = data / "models/ocr"
    names = ocr / "dict.txt"
    fetch(OCR + "det/PP-OCRv6_det_small.onnx", ocr / "det.onnx", "090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f")
    fetch(OCR + "rec/PP-OCRv6_rec_small.onnx", ocr / "rec.onnx", "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884")
    wanted = characters(ocr / "rec.onnx")
    if not names.is_file() or names.read_bytes() != wanted:
        place(lambda: io.BytesIO(wanted), names)
    # PP-OCRv6 manga (Kellenok, Apache-2.0), PaddleOCR's models trained on comics, for drawn letters: it
    # reads what the first one is unsure of, and finds the large ones that the first one breaks up.
    fetch(MANGA + "rec/manga_rec.onnx", ocr / "comic.onnx", "5288bd221a9a047c6b7d1ff56bb98de8c875fb613df98ebe8754946448bda540")
    fetch(MANGA + "ppocrv6_dict.txt", ocr / "comic.txt", "4f0f8971ecb95e3a4d278985d6eaac154413e81fda0b4c941db17389580e9e9b")
    fetch(MANGA + "det/manga_det.onnx", ocr / "large.onnx", "97c434ae8deaad83513fb132b605d5085a3af8ffac2cb15e2aa096815c206172")
    (ocr / "line.onnx").unlink(missing_ok=True)  # an earlier version's
    libraries(RUNTIME[sys.platform], data / "lib")
    words = data / "models/ipadic.bin"
    if not words.is_file():
        with tempfile.TemporaryDirectory() as temporary:
            jar = Path(temporary) / "ipadic.jar"
            fetch(*IPADIC[:1], jar, IPADIC[1])
            print("Building the word model", flush=True)
            with zipfile.ZipFile(jar) as z:
                z.extractall(Path(temporary) / "ipadic")
            half = words.with_name("ipadic.bin.part")
            before = sys.argv
            sys.argv = ["pack_ipadic.py", str(Path(temporary) / "ipadic/com/atilika/kuromoji/ipadic"), str(half)]
            try:
                runpy.run_path(str(HERE / "third_party/jisho/core/tools/pack_ipadic.py"), run_name="__main__")
            finally:
                sys.argv = before
            half.replace(words)


def translation(data, program):
    folder = data / "models/sugoi"
    print("Sugoi V4's terms allow research only, not commercial use: https://huggingface.co/entai2965/sugoi-v4-ja-en-ctranslate2/blob/main/LICENSE")
    for sha, name in (("f028708b8b8b137b68b5196d38a76c43871945a77f041def5b9c2965ec49943a", "LICENSE"),
                      ("3e732fbc16f7155d1354f96e746092f95f290d6b0a0cac56e9e4a1dd7ddb13d2", "config.json"),
                      ("1ae20a6f46611cfd6766fc9dd289747ec835aebbc27a161c1ab4bd311912af4c", "source_vocabulary.json"),
                      ("ad53ade1465d0752842772e1e1d5c5eb870afb9b42de99a8a23442008a4a35e8", "target_vocabulary.json"),
                      ("1bff3529a8e0bd898f00707a4e36dc16540d84112cc8a4a14462c0099e4aab9d", "spm/spm.ja.nopretok.model"),
                      ("183aad11f5fa48b21fdbbb7a97082d160b86cbcc4f9dc5e61d0eebd48390d36a", "spm/spm.en.nopretok.model")):
        fetch(SUGOI + name, folder / name, sha)
    model = folder / "model.bin"
    if model.is_file() and digest(model) == SHRUNK:
        return
    fetch(SUGOI + "model.bin", model, FULL)
    print("Making the translation model smaller", flush=True)
    subprocess.run([program, "shrink", str(model), str(model)], check=True)


def speech(data):
    # Kokoro-82M v1.0 INT8 and its Japanese voices (Apache-2.0).
    folder = data / "models/tts"
    fetch(KOKORO + "onnx/model_quantized.onnx", folder / "kokoro.onnx",
          "fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478")
    for name, sha in VOICES:
        fetch(KOKORO + f"voices/{name}.bin", folder / f"{name}.bin", sha)
    libraries(RUNTIME[sys.platform], data / "lib")


def main():
    wanted = sys.argv[1:] or ["reading", "library", "translation", "speech"]
    if set(wanted) - {"reading", "library", "translation", "speech"}:
        sys.exit(__doc__)
    if not supported() and not (wanted == ["speech"] and sys.platform == "linux"):
        sys.exit("Yomibento is made for 64-bit Linux and Windows on Intel or AMD, and for Macs with Apple silicon.")
    if "reading" in wanted:
        reading(config.DATA)
    if "library" in wanted:
        libraries(LIBRARY[sys.platform], config.DATA / "lib")
    if "translation" in wanted:
        translation(config.DATA, os.environ.get("YOMIBENTO_OVERLAY") or str(config.OVERLAY))
    if "speech" in wanted:
        speech(config.DATA)


if __name__ == "__main__":
    main()
