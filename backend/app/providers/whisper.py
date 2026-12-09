import os
from dataclasses import dataclass
from typing import Protocol
import numpy as np
from app.config import audio as settings
from faster_whisper import WhisperModel
from faster_whisper.utils import download_model
from faster_whisper.vad import VadOptions, get_speech_timestamps


@dataclass(frozen=True)
class Word:
    text: str
    end: int  # samples relative to the window


class Provider(Protocol):
    def initialize(self) -> None: ...
    def decode(
        self, audio: np.ndarray, language: str | None
    ) -> tuple[list[Word], bool]: ...
    def close(self) -> None: ...


class Whisper:
    def initialize(self):
        name = os.getenv("WHISPER_MODEL", "small")
        if name not in {"tiny", "base", "small", "medium", "large-v3"}:
            raise ValueError("Select a supported multilingual model")
        revision = os.getenv("WHISPER_REVISION") or (
            "536b0662742c02347bc0e980a01041f333bce120" if name == "small" else None
        )
        if not revision:
            raise ValueError("Configure WHISPER_REVISION for this model")
        path = download_model(name, revision=revision)
        self.model = WhisperModel(
            path,
            device=os.getenv("WHISPER_DEVICE", "cpu"),
            compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
        )

    def decode(self, audio, language):
        spans = get_speech_timestamps(
            audio,
            VadOptions(
                min_speech_duration_ms=100,
                min_silence_duration_ms=settings.endpoint_ms,
                speech_pad_ms=0,
            ),
        )
        if not spans:
            return [], True
        start = max(0, spans[0]["start"] - settings.preroll_ms * 16)
        segments, _ = self.model.transcribe(
            audio[start:],
            task="transcribe",
            language=language,
            word_timestamps=True,
            beam_size=1,
            condition_on_previous_text=False,
        )
        words = [
            Word(w.word.strip(), min(len(audio), start + round(w.end * 16000)))
            for seg in segments
            for w in seg.words or []
            if w.word.strip()
        ]
        return words, len(audio) - spans[-1]["end"] >= settings.endpoint_ms * 16

    def close(self):
        self.model = None
