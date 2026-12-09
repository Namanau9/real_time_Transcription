"""Run the production window decoder on synthetic eSpeak 22050 Hz mono audio."""

import json, sys, time, unicodedata
from pathlib import Path
import numpy as np
from app.providers.whisper import Whisper
from app.services.audio import Window


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]


def normalize(text):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFC", text.casefold())
            if not unicodedata.category(c).startswith("P")
        ).split()
    )


def run(directory):
    provider = Whisper()
    provider.initialize()
    refs = json.loads((directory / "references.json").read_text(encoding="utf8"))
    for index, ref in enumerate(refs + ["", ""]):
        if index < len(refs):
            source = np.fromfile(directory / f"{index}.raw", dtype="<i2")
            wave = np.interp(
                np.arange(0, len(source), 22050 / 16000), np.arange(len(source)), source
            ).astype("<i2")
        else:
            wave = (
                np.zeros(32000, dtype="<i2")
                if index == len(refs)
                else np.random.default_rng(42).normal(0, 150, 32000).astype("<i2")
            )
        if index == 7:
            wave = np.clip(
                wave.astype(float)
                + np.random.default_rng(42).normal(0, 100, len(wave)),
                -32768,
                32767,
            ).astype("<i2")
        window = Window()
        text = []
        start = time.perf_counter()
        cpu = time.process_time()
        first = None
        sim_clock = 0.0
        for pos in range(0, len(wave), 800):
            window.append(wave[pos : pos + 800].tobytes())
            tick = time.perf_counter()
            events = window.decode(provider, None)
            sim_clock = max(sim_clock, (pos + 800) / 16000) + time.perf_counter() - tick
            for event in events:
                if event["type"] == "partial" and first is None:
                    first = sim_clock
                if event["type"] == "final":
                    text.append(event["text"])
        tick = time.perf_counter()
        for event in window.decode(provider, None, True):
            if event["type"] == "final":
                text.append(event["text"])
        finish = time.perf_counter()
        hyp = " ".join(text)
        a, b = normalize(ref), normalize(hyp)
        result = dict(
            index=index,
            reference=ref,
            output=hyp,
            seconds=len(wave) / 16000,
            first_partial_simulated_s=first,
            flush_s=finish - tick,
            rtf=(finish - start) / (len(wave) / 16000),
            cpu_s=time.process_time() - cpu,
            word_errors=distance(a.split(), b.split()),
            words=len(a.split()),
            character_errors=distance(a, b),
            characters=len(a),
        )
        print(json.dumps(result, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
