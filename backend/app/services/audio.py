import numpy as np
from app.providers.whisper import Provider, Word


def validate_frame(data: bytes):
    if not data or len(data) % 2 or len(data) > 8192:
        raise ValueError("Invalid PCM frame")


class Window:
    def __init__(self):
        self.pcm = bytearray()
        self.offset = 0
        self.fresh = 0
        self.previous: list[Word] = []

    def append(self, frame: bytes):
        validate_frame(frame)
        if len(self.pcm) + len(frame) > 960000:
            raise BufferError("Audio buffer is full")
        self.pcm.extend(frame)
        self.fresh += len(frame)

    def decode(self, provider: Provider, language: str | None, stop=False):
        if not self.pcm or (not stop and self.fresh < 32000):
            return []
        audio = np.frombuffer(bytes(self.pcm), dtype="<i2").astype(np.float32) / 32768
        words, endpoint = provider.decode(audio, language)
        self.fresh = 0
        cut = 0
        count = 0
        if stop or endpoint:
            count, cut = len(words), len(audio)
            if not words and not stop:
                cut = max(0, cut - 3200)
        else:
            for old, new in zip(self.previous, words):
                if (
                    old.text.casefold() != new.text.casefold()
                    or new.end > len(audio) - 12800
                ):
                    break
                count += 1
                cut = new.end
            if len(audio) >= 96000 and not cut:
                count = sum(w.end <= len(audio) - 12800 for w in words)
                cut = (
                    words[count - 1].end
                    if count
                    else (0 if words else len(audio) - 12800)
                )
        events = []
        if count:
            events.append(
                dict(
                    type="final",
                    text=" ".join(w.text for w in words[:count]),
                    start_ms=self.offset // 16,
                    end_ms=(self.offset + words[count - 1].end) // 16,
                )
            )
        del self.pcm[: cut * 2]
        self.offset += cut
        self.previous = [Word(w.text, w.end - cut) for w in words[count:]]
        if self.previous:
            events.append(
                dict(type="partial", text=" ".join(w.text for w in self.previous))
            )
        return events
