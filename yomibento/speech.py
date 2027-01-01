"""Offline Japanese pronunciation using Kokoro-82M (Apache 2.0) through ONNX Runtime's C API.

Uses the ONNX Runtime library that models.py already downloads, so no extra Python packages are needed.
"""
from collections import OrderedDict
import ctypes
import io
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

from . import config

SAMPLE_RATE = 24000
MAX_CACHE = 128

# One person's recordings of the 104 kana, in web/audio/ with their credit (CREDITS.txt).
KANA_CLIP = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o",
    "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
    "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
    "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
    "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no",
    "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo",
    "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro",
    "わ": "wa", "を": "wo", "ん": "n",
    "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go",
    "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
    "だ": "da", "ぢ": "di", "づ": "du", "で": "de", "ど": "do",
    "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po",
    "きゃ": "kya", "きゅ": "kyu", "きょ": "kyo",
    "しゃ": "sya", "しゅ": "syu", "しょ": "syo",
    "ちゃ": "cya", "ちゅ": "cyu", "ちょ": "cyo",
    "にゃ": "nya", "にゅ": "nyu", "にょ": "nyo",
    "ひゃ": "hya", "ひゅ": "hyu", "ひょ": "hyo",
    "みゃ": "mya", "みゅ": "myu", "みょ": "myo",
    "りゃ": "rya", "りゅ": "ryu", "りょ": "ryo",
    "ぎゃ": "gya", "ぎゅ": "gyu", "ぎょ": "gyo",
    "じゃ": "zya", "じゅ": "zyu", "じょ": "zyo",
    "びゃ": "bya", "びゅ": "byu", "びょ": "byo",
    "ぴゃ": "pya", "ぴゅ": "pyu", "ぴょ": "pyo",
    # Other kana with the same sound.
    "ゐ": "i", "ゑ": "e", "ぢゃ": "zya", "ぢゅ": "zyu", "ぢょ": "zyo",
    "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o", "ゃ": "ya", "ゅ": "yu", "ょ": "yo", "ゎ": "wa",
}

# Kokoro-82M v1.0 tokenizer vocabulary (subset used for Japanese IPA).
VOCAB = {
    "$": 0, ";": 1, ":": 2, ",": 3, ".": 4, "!": 5, "?": 6, " ": 16,
    "ʣ": 18, "ʥ": 19, "ʦ": 20, "ʨ": 21, "ᵝ": 22,
    "a": 43, "b": 44, "d": 46, "e": 47, "h": 50, "i": 51, "j": 52, "k": 53,
    "m": 55, "n": 56, "o": 57, "p": 58, "s": 61, "t": 62, "v": 64, "w": 65, "z": 68,
    "ɕ": 77, "ç": 78, "ɡ": 92, "ɯ": 110, "ɲ": 114, "ɴ": 115, "ɸ": 118,
    "ɾ": 125, "ʔ": 148, "ː": 158, "ʲ": 164,
}

# Two-character kana combinations (yoon and foreign katakana sounds, after converting to hiragana).
DIGRAPHS = {
    "きゃ": "kʲa", "きゅ": "kʲɯ", "きょ": "kʲo",
    "ぎゃ": "ɡʲa", "ぎゅ": "ɡʲɯ", "ぎょ": "ɡʲo",
    "しゃ": "ɕa",  "しゅ": "ɕɯ",  "しょ": "ɕo",  "しぇ": "ɕe",
    "じゃ": "ʥa",  "じゅ": "ʥɯ",  "じょ": "ʥo",  "じぇ": "ʥe",
    "ちゃ": "ʨa",  "ちゅ": "ʨɯ",  "ちょ": "ʨo",  "ちぇ": "ʨe",
    "ぢゃ": "ʥa",  "ぢゅ": "ʥɯ",  "ぢょ": "ʥo",
    "にゃ": "ɲa",  "にゅ": "ɲɯ",  "にょ": "ɲo",
    "ひゃ": "ça",  "ひゅ": "çɯ",  "ひょ": "ço",
    "びゃ": "bʲa", "びゅ": "bʲɯ", "びょ": "bʲo",
    "ぴゃ": "pʲa", "ぴゅ": "pʲɯ", "ぴょ": "pʲo",
    "みゃ": "mʲa", "みゅ": "mʲɯ", "みょ": "mʲo",
    "りゃ": "ɾʲa", "りゅ": "ɾʲɯ", "りょ": "ɾʲo",
    "ふぁ": "ɸa",  "ふぃ": "ɸi",  "ふぇ": "ɸe",  "ふぉ": "ɸo",
    "てぃ": "ti",  "でぃ": "di",  "とぅ": "tɯ",  "どぅ": "dɯ",
    "うぃ": "wi",  "うぇ": "we",  "うぉ": "wo",
    "つぁ": "ʦa",  "つぃ": "ʦi",  "つぇ": "ʦe",  "つぉ": "ʦo",
    "ゔぁ": "ba",  "ゔぃ": "bi",  "ゔぇ": "be",  "ゔぉ": "bo",
}

SINGLES = {
    "あ": "a",  "い": "i",  "う": "ɯ",  "え": "e",  "お": "o",
    "ぁ": "a",  "ぃ": "i",  "ぅ": "ɯ",  "ぇ": "e",  "ぉ": "o",
    "か": "ka", "き": "ki", "く": "kɯ", "け": "ke", "こ": "ko",
    "が": "ɡa", "ぎ": "ɡi", "ぐ": "ɡɯ", "げ": "ɡe", "ご": "ɡo",
    "さ": "sa", "し": "ɕi", "す": "sɯ", "せ": "se", "そ": "so",
    "ざ": "za", "じ": "ʥi", "ず": "ʣɯ", "ぜ": "ze", "ぞ": "zo",
    "た": "ta", "ち": "ʨi", "つ": "ʦɯ", "て": "te", "と": "to",
    "だ": "da", "ぢ": "ʥi", "づ": "ʣɯ", "で": "de", "ど": "do",
    "な": "na", "に": "ɲi", "ぬ": "nɯ", "ね": "ne", "の": "no",
    "は": "ha", "ひ": "çi", "ふ": "ɸɯ", "へ": "he", "ほ": "ho",
    "ば": "ba", "び": "bi", "ぶ": "bɯ", "べ": "be", "ぼ": "bo",
    "ぱ": "pa", "ぴ": "pi", "ぷ": "pɯ", "ぺ": "pe", "ぽ": "po",
    "ま": "ma", "み": "mi", "む": "mɯ", "め": "me", "も": "mo",
    "や": "ja", "ゆ": "jɯ", "よ": "jo",
    "ゃ": "ja", "ゅ": "jɯ", "ょ": "jo",
    "ら": "ɾa", "り": "ɾi", "る": "ɾɯ", "れ": "ɾe", "ろ": "ɾo",
    "わ": "wa", "ゐ": "i",  "ゑ": "e",  "を": "o",  "ん": "ɴ",
    "ゔ": "bɯ", "っ": "ʔ",  "ー": "ː",
    "、": ",",  "。": ".",  "・": " ",  " ": " ",   "　": " ",
    "！": "!",  "？": "?",  "!": "!",  "?": "?",  "…": ",",
}


def to_hiragana(text):
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        elif ch not in ".-・－":
            out.append(ch)
        elif ch == "・":
            out.append(" ")
    return "".join(out)


def kana_to_ipa(text):
    """Converts Japanese kana (hiragana/katakana) to Kokoro IPA phonemes."""
    s = to_hiragana(text.strip())
    out = []
    i = 0
    n = len(s)
    while i < n:
        if i + 1 < n and s[i:i + 2] in DIGRAPHS:
            out.append(DIGRAPHS[s[i:i + 2]])
            i += 2
            continue
        ch = s[i]
        # Long vowel pairs: おう -> oː, うう -> ɯː, ああ -> aː, いい -> iː, えい -> eː
        prev = out[-1][-1] if out and out[-1] else ""
        if ch == "う" and prev in ("o", "ɯ"):
            out.append("ː")
            i += 1
            continue
        if ch == "い" and prev in ("e", "i"):
            out.append("ː")
            i += 1
            continue
        if ch == "あ" and prev == "a":
            out.append("ː")
            i += 1
            continue
        if ch in SINGLES:
            out.append(SINGLES[ch])
        i += 1
    return "".join(out).strip()


def encode_tokens(kana):
    ipa = kana_to_ipa(kana)
    ids = [VOCAB[c] for c in ipa if c in VOCAB]
    if not ids:
        return []
    return [0, *ids[:500], 0]


def _ort_lib_path():
    name = {"win32": "onnxruntime.dll", "darwin": "libonnxruntime.dylib"}.get(sys.platform, "libonnxruntime.so")
    return config.VOICE / "lib" / name


def _model_paths(voice=config.DEFAULTS["voice"]):
    folder = config.VOICE / "models/tts"
    return folder / "kokoro.onnx", folder / f"{voice}.bin"


def voices():
    """The voices that can be chosen here: none without the model."""
    if not (_ort_lib_path().is_file() and _model_paths()[0].is_file()):
        return []
    return [voice for voice in config.VOICES if _model_paths(voice)[1].is_file()]


def chosen():
    """The chosen voice, or the usual one while it is not installed."""
    voice = config.chosen(config.load(), "voice")
    return voice if _model_paths(voice)[1].is_file() else config.DEFAULTS["voice"]


def kana_clip(text):
    """The recording of a kana that stands alone, also as え？ or 「あ…」; nothing for a word."""
    alone = re.fullmatch(r"\W*(\w+)\W*", text)
    name = KANA_CLIP.get(to_hiragana(alone[1])) if alone else None
    if not name:
        return None
    path = config.WEB / "audio" / f"{name}.mp3"
    return path.read_bytes() if path.is_file() else None


def has_model():
    model, voice = _model_paths()
    return _ort_lib_path().is_file() and model.is_file() and voice.is_file()


def available():
    return has_model() or (config.WEB / "audio/a.mp3").is_file()


class _ApiBase(ctypes.Structure):
    _fields_ = [
        ("GetApi", ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_uint32)),
        ("GetVersionString", ctypes.CFUNCTYPE(ctypes.c_char_p)),
    ]


class _Engine:
    def __init__(self):
        lib_path = _ort_lib_path()
        model_path, voice_path = _model_paths()
        if not (lib_path.is_file() and model_path.is_file() and voice_path.is_file()):
            raise RuntimeError("Pronunciation voice is not installed.")
        if sys.platform == "win32":
            os.add_dll_directory(str(lib_path.parent))
        self.lib = ctypes.CDLL(str(lib_path))
        self.lib.OrtGetApiBase.restype = ctypes.POINTER(_ApiBase)
        self._base = self.lib.OrtGetApiBase().contents
        api_ptr = self._base.GetApi(17)
        api = ctypes.cast(api_ptr, ctypes.POINTER(ctypes.c_void_p))

        def fn(idx, restype, *argtypes):
            return ctypes.CFUNCTYPE(restype, *argtypes)(api[idx])

        self._err = fn(2, ctypes.c_char_p, ctypes.c_void_p)
        self._release_status = fn(93, None, ctypes.c_void_p)
        self._release_val = fn(96, None, ctypes.c_void_p)
        self._release_info = fn(99, None, ctypes.c_void_p)
        self._release_opts = fn(100, None, ctypes.c_void_p)
        create_env = fn(3, ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p))
        create_opts = fn(10, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        set_threads = fn(24, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)
        set_log = fn(22, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)
        path_type = ctypes.c_wchar_p if sys.platform == "win32" else ctypes.c_char_p
        create_sess = fn(7, ctypes.c_void_p, ctypes.c_void_p, path_type, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        create_mem = fn(69, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))
        self._create_tensor = fn(
            49, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_int64), ctypes.c_size_t, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p),
        )
        self._run = fn(
            9, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_char_p), ctypes.POINTER(ctypes.c_void_p), ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_char_p), ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p),
        )
        self._shape_info = fn(65, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
        self._dims_count = fn(61, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t))
        self._dims = fn(62, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int64), ctypes.c_size_t)
        self._data = fn(51, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))

        self.env = ctypes.c_void_p()
        self._check(create_env(3, b"yomibento-tts", ctypes.byref(self.env)))
        opts = ctypes.c_void_p()
        self._check(create_opts(ctypes.byref(opts)))
        try:
            self._check(set_threads(opts, min(4, os.cpu_count() or 2)))
            self._check(set_log(opts, 3))
            self.sess = ctypes.c_void_p()
            path_arg = str(model_path) if sys.platform == "win32" else str(model_path).encode("utf-8")
            self._check(create_sess(self.env, path_arg, opts, ctypes.byref(self.sess)))
        finally:
            self._release_opts(opts)

        self.mem = ctypes.c_void_p()
        self._check(create_mem(1, 0, ctypes.byref(self.mem)))
        self.voices = {}

    def _check(self, status):
        if status:
            msg = self._err(status).decode("utf-8", "replace")
            self._release_status(status)
            raise RuntimeError(msg)

    def synthesize(self, tokens, speed=0.95, voice=config.DEFAULTS["voice"]):
        n_tok = len(tokens)
        if voice not in self.voices:
            self.voices[voice] = _model_paths(voice)[1].read_bytes()
        styles = self.voices[voice]
        idx = min(max(n_tok - 2, 0), len(styles) // 1024 - 1)
        style_buf = (ctypes.c_float * 256).from_buffer_copy(styles[idx * 1024 : (idx + 1) * 1024])
        ids_buf = (ctypes.c_int64 * n_tok)(*tokens)
        speed_buf = (ctypes.c_float * 1)(speed)

        ids_shape = (ctypes.c_int64 * 2)(1, n_tok)
        style_shape = (ctypes.c_int64 * 2)(1, 256)
        speed_shape = (ctypes.c_int64 * 1)(1)

        t_ids, t_style, t_speed = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        out_vals = (ctypes.c_void_p * 1)()
        info = ctypes.c_void_p()
        try:
            self._check(self._create_tensor(self.mem, ids_buf, ctypes.sizeof(ids_buf), ids_shape, 2, 7, ctypes.byref(t_ids)))
            self._check(self._create_tensor(self.mem, style_buf, ctypes.sizeof(style_buf), style_shape, 2, 1, ctypes.byref(t_style)))
            self._check(self._create_tensor(self.mem, speed_buf, ctypes.sizeof(speed_buf), speed_shape, 1, 1, ctypes.byref(t_speed)))

            in_names = (ctypes.c_char_p * 3)(b"input_ids", b"style", b"speed")
            in_vals = (ctypes.c_void_p * 3)(t_ids, t_style, t_speed)
            out_names = (ctypes.c_char_p * 1)(b"waveform")
            self._check(self._run(self.sess, None, in_names, in_vals, 3, out_names, 1, out_vals))

            self._check(self._shape_info(out_vals[0], ctypes.byref(info)))
            ndims = ctypes.c_size_t()
            self._check(self._dims_count(info, ctypes.byref(ndims)))
            dims = (ctypes.c_int64 * ndims.value)()
            self._check(self._dims(info, dims, ndims.value))
            total = 1
            for d in dims:
                total *= d
            data_ptr = ctypes.c_void_p()
            self._check(self._data(out_vals[0], ctypes.byref(data_ptr)))
            raw = ctypes.string_at(data_ptr.value, total * 4)
            return struct.unpack(f"<{total}f", raw)
        finally:
            for ptr in (t_ids, t_style, t_speed, out_vals[0]):
                if ptr:
                    self._release_val(ptr)
            if info:
                self._release_info(info)


def _to_wav(samples):
    # Trim excessive leading/trailing silence while keeping 40 ms padding on each side.
    pad = int(SAMPLE_RATE * 0.04)
    start = 0
    end = len(samples)
    while start < end and abs(samples[start]) < 0.008:
        start += 1
    while end > start and abs(samples[end - 1]) < 0.008:
        end -= 1
    if start < end:
        start = max(0, start - pad)
        end = min(len(samples), end + pad)
        samples = samples[start:end]
    pcm = struct.pack(
        f"<{len(samples)}h",
        *(max(-32767, min(32767, int(s * 32767.0))) for s in samples),
    )
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)
    return buf.getvalue()


_lock = threading.Lock()
_engine = None
_cache = OrderedDict()


def speak(text, voice=config.DEFAULTS["voice"]):
    """Returns 24 kHz WAV bytes pronouncing Japanese kana `text` via Kokoro-82M."""
    tokens = encode_tokens(text)
    if not tokens:
        return None
    key = (voice, *tokens)
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
        global _engine
        if _engine is None:
            _engine = _Engine()
        wav = _to_wav(_engine.synthesize(tokens, speed=0.96, voice=voice))
        _cache[key] = wav
        if len(_cache) > MAX_CACHE:
            _cache.popitem(last=False)
        return wav


def speak_audio(text):
    """Returns (content_type, bytes) for Japanese kana/word pronunciation."""
    # Whatever voice is chosen: Kokoro cannot be understood when it says a single kana.
    clip = kana_clip(text)
    if clip:
        return "audio/mpeg", clip
    voice = chosen()
    model, styles = _model_paths(voice)
    if not (_ort_lib_path().is_file() and model.is_file() and styles.is_file()):
        return None, None
    wav = speak(text, voice)
    return ("audio/wav", wav) if wav else (None, None)


def _from_study(text):
    """The open Study has the voice loaded, so it answers sooner."""
    import urllib.parse
    import urllib.request
    try:
        url = f"http://127.0.0.1:{config.PORT}/api/speak?" + urllib.parse.urlencode({"text": text})
        with urllib.request.urlopen(url, timeout=8) as answer:
            kind = answer.headers.get_content_type()
            return (kind, answer.read()) if kind.startswith("audio/") else (None, None)
    except (OSError, ValueError):
        return None, None


def _play(path):
    if sys.platform == "win32":
        send = ctypes.WinDLL("winmm").mciSendStringW
        if not send(f'open "{path}" type mpegvideo alias word', None, 0, None):
            send("play word wait", None, 0, None)
            send("close word", None, 0, None)
        return
    players = [["afplay"]] if sys.platform == "darwin" else [
        ["pw-play"], ["paplay"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"], ["mpv", "--no-video", "--really-quiet"], ["aplay", "-q"]]
    for player in players:
        if shutil.which(player[0]) and not subprocess.run(
                [*player, str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode:
            return


def say(text):
    """Pronounce `text` aloud and return when it is over."""
    text = text.strip()[:400]
    kind, audio = _from_study(text)
    if not audio:
        kind, audio = speak_audio(text)
    if not audio:
        return
    with tempfile.TemporaryDirectory(prefix="yomibento-") as folder:
        path = Path(folder) / ("word.mp3" if kind == "audio/mpeg" else "word.wav")
        path.write_bytes(audio)
        _play(path)
