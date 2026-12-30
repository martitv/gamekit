# /// script
# requires-python = ">=3.10"
# dependencies = ["faster-whisper>=1.1", "sounddevice>=0.5", "numpy>=1.26"]
# ///
"""The talk key of a playtest: opens the microphone only while the game says somebody talks, then turns the speech
into text on this computer (faster-whisper, CPU). The voice is never sent anywhere; only the model is downloaded, once.

Started by `gk playtest` (tools/playtest.py), at low priority, in its own process so it costs the game no frames.
The game tells it over UDP on 127.0.0.1: "on <id>" (said again every half second while the talk lasts), "off <id>", "quit".
It answers "open <id>" and "closed <id>", so the game shows the sign exactly while the microphone is open.
Writes talk/<id>.wav and one line per talk to heard.jsonl, with "nothing": true when nobody spoke: that is no comment
(tools/playtest.py, comments). Only when it is sure: a talk with a sound that may be a voice stays one. The wav always stays.
"""
from __future__ import annotations

import argparse
import json
import queue
import re
import socket
import sys
import threading
import time
import wave
from pathlib import Path

RATE = 16000
ALIVE = 1.5  # no word from the game this long: the key counts as let go
LONGEST = 90.0  # seconds one talk may last
TOO_SHORT = 1.0  # seconds: a talk this short may bring no sample at all, a longer one means the microphone is broken
MAYBE_VOICE = 0.2  # speech probability (0-1) that may be a voice; faster-whisper's own is 0.5. Hiss is mostly under 0.15
ROOT = Path(__file__).resolve().parent.parent


def glossary_terms(path: Path) -> list[str]:
    """Terms of design/ubiquitous-language.md: the first column of its tables."""
    if not path.exists():
        return []
    terms = re.findall(r"^\| ([^|*]+?) \|", path.read_text(encoding="utf-8"), re.M)
    return list(dict.fromkeys(t.strip() for t in terms if t.strip() not in ("Term", "---") and not t.startswith("-")))


def fix_terms(text: str, terms: list[str]) -> str:
    """'Ground Pound' and 'ground-pound' become the glossary's 'Groundpound'. Words already written as one keep their case."""
    for term in terms:
        word = term.replace(" ", "")
        if " " in term or len(word) < 6 or not word.isalpha():
            continue
        for cut in range(3, len(word) - 2):
            pattern = rf"\b{re.escape(word[:cut])}[ -]{re.escape(word[cut:])}\b"
            text = re.sub(pattern, term, text, flags=re.I)
    return text


def save_wav(path: Path, samples) -> None:
    import numpy as np
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16).tobytes())


def load_wav(path: Path):
    """A 16-bit wav as 16 kHz mono floats."""
    import numpy as np
    with wave.open(str(path)) as w:
        rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        data = w.readframes(w.getnframes())
    if width != 2:
        sys.exit(f"{path}: only 16-bit wav")
    a = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
    a = a.reshape(-1, channels).mean(axis=1)
    if rate != RATE:
        a = np.interp(np.arange(0, len(a) * RATE / rate) * rate / RATE, np.arange(len(a)), a).astype(np.float32)
    return a


class Mic:
    """The real microphone, opened in start() and closed in stop(). Nothing else here touches the device."""

    def __init__(self) -> None:
        self.chunks: list = []
        self.stream = None

    def start(self) -> None:
        import sounddevice as sd
        self.chunks = []
        self.stream = sd.InputStream(samplerate=RATE, channels=1, dtype="float32",
                                     callback=lambda data, frames, t, status: self.chunks.append(data[:, 0].copy()))
        self.stream.start()

    def stop(self):
        import numpy as np
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        return np.concatenate(self.chunks) if self.chunks else np.zeros(0, dtype=np.float32)


class FakeMic:
    """A wav file instead of the microphone, for tests: gives as much of it as the key was held."""

    def __init__(self, path: Path) -> None:
        self.samples = load_wav(path)
        self.began = 0.0
        self.stream = None

    def start(self) -> None:
        self.began = time.monotonic()
        self.stream = True

    def stop(self):
        self.stream = None
        return self.samples[: int((time.monotonic() - self.began) * RATE)]


class Ears:
    """faster-whisper, loaded on a thread so the microphone is ready at once."""

    def __init__(self, model: str, terms: list[str]) -> None:
        self.model_name = model
        self.terms = terms
        self.model = None
        self.ready = threading.Event()
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self) -> None:
        from faster_whisper import WhisperModel
        try:
            self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
        except Exception:  # not downloaded yet: the one time it goes to the network, for the model and nothing else
            print(f"hear: downloading model {self.model_name} (once)", flush=True)
            self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8", cpu_threads=4)
        self.ready.set()
        print(f"hear: model {self.model_name} ready", flush=True)

    def text(self, samples) -> str:
        self.ready.wait()
        hot = " ".join(t for t in self.terms if " " not in t)[:400]
        segments, _ = self.model.transcribe(samples, language="en", beam_size=5, vad_filter=True, hotwords=hot or None)
        return fix_terms(" ".join(s.text.strip() for s in segments).strip(), self.terms)

    def is_silent(self, samples) -> bool:
        """Surely nobody spoke, not even softly: made loud first, and far more easily taken for a voice than in text()."""
        import numpy as np
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        if not np.any(samples):
            return True
        level = max(float(np.percentile(np.abs(samples), 99)), 1e-5)  # not the peak: the click of the key is louder than a soft voice
        loud = np.clip(samples * (0.3 / level), -1.0, 1.0).astype(np.float32)
        return not any(get_speech_timestamps(s, VadOptions(threshold=MAYBE_VOICE)) for s in (samples, loud))


def heard_row(cid: str, samples, open_for: float, ears) -> dict:
    """The line for one talk. Whatever goes wrong here, it stays a comment: only a sure silence is "nothing"."""
    row = {"id": cid, "text": "", "seconds": round(len(samples) / RATE, 2), "model": ears.model_name if ears else ""}
    if ears is None:
        return row
    try:
        if len(samples) == 0 and open_for > TOO_SHORT:
            row["error"] = "the microphone gave no sound"
            return row
        row["text"] = ears.text(samples) if len(samples) > RATE // 4 else ""
        if not row["text"] and ears.is_silent(samples):
            row["nothing"] = True
    except Exception as e:  # the next talk must still be heard
        row["error"] = f"hearing: {e}"[:200]
    return row


def serve(folder: Path, mic, ears: Ears | None, sock: socket.socket) -> None:
    todo: queue.Queue = queue.Queue()

    def hear() -> None:
        while True:
            job = todo.get()
            if job is None:
                return
            cid, samples, open_for = job
            began = time.monotonic()
            row = heard_row(cid, samples, open_for, ears)
            row["took"] = round(time.monotonic() - began, 2)
            with open(folder / "heard.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            print(f"hear: {cid} {row['text']!r} {row.get('error', '')}", flush=True)

    worker = threading.Thread(target=hear)
    worker.start()
    talking, game, last, began = "", None, 0.0, 0.0
    done: set[str] = set()  # a late "on" for a talk that was closed here must not record silence over it

    def close() -> None:
        nonlocal talking
        samples = mic.stop()
        save_wav(folder / "talk" / f"{talking}.wav", samples)
        sock.sendto(f"closed {talking}".encode(), game)
        todo.put((talking, samples, time.monotonic() - began))
        done.add(talking)
        talking = ""

    sock.settimeout(0.1)
    while True:
        try:
            data, sender = sock.recvfrom(256)
        except (socket.timeout, ConnectionResetError):
            data, sender = b"", None
        words = data.decode("utf-8", "replace").split()
        now = time.monotonic()
        if words[:1] == ["quit"]:
            break
        if words[:1] == ["on"] and len(words) == 2:
            game, last = sender, now
            if not talking and words[1] not in done:
                try:
                    mic.start()
                except Exception as e:  # no microphone, or Windows does not let this app use it
                    print(f"hear: the microphone did not open: {e}", flush=True)
                    sock.sendto(f"failed {words[1]}".encode(), game)
                    with open(folder / "heard.jsonl", "a", encoding="utf-8") as f:
                        f.write(json.dumps({"id": words[1], "text": "", "error": f"microphone: {e}"[:200]}) + "\n")
                    continue
                talking, began = words[1], now
                sock.sendto(f"open {talking}".encode(), game)
        elif words[:1] == ["off"] and talking:
            close()
        elif talking and (now - last > ALIVE or now - began > LONGEST):
            close()
    if talking:
        close()
    todo.put(None)
    worker.join()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder")
    p.add_argument("--model", default="small.en")
    p.add_argument("--fake-mic", help="a wav file stands in for the microphone (tests)")
    p.add_argument("--no-model", action="store_true", help="record only, no speech to text (tests)")
    a = p.parse_args()
    folder = Path(a.folder)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    ears = None if a.no_model else Ears(a.model, glossary_terms(ROOT / "design" / "ubiquitous-language.md"))
    mic = FakeMic(Path(a.fake_mic)) if a.fake_mic else Mic()
    (folder / "hear.json").write_text(json.dumps({"port": sock.getsockname()[1], "model": a.model,
                                                  "fake": bool(a.fake_mic)}), encoding="utf-8")
    print(f"hear: listening for the talk key on udp {sock.getsockname()[1]}", flush=True)
    serve(folder, mic, ears, sock)
    return 0


if __name__ == "__main__":
    sys.exit(main())
