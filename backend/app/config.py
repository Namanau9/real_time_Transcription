"""Validated limits shared by capture buffering, VAD and worker admission."""

import os
from pydantic import BaseModel, Field, model_validator


class AudioSettings(BaseModel):
    decode_interval_ms: int = Field(1000, ge=250, le=4000)
    overlap_ms: int = Field(800, ge=0, le=3000)
    window_ms: int = Field(6000, ge=1500, le=15000)
    preroll_ms: int = Field(200, ge=0, le=1000)
    endpoint_ms: int = Field(600, ge=100, le=3000)
    buffer_seconds: int = Field(30, ge=5, le=30)

    @model_validator(mode="after")
    def validate_window(self):
        if self.window_ms <= max(self.overlap_ms, self.decode_interval_ms):
            raise ValueError("Window must exceed overlap and inference cadence")
        if self.buffer_seconds * 1000 <= self.window_ms:
            raise ValueError("Audio buffer must exceed recognition window")
        return self

    @property
    def interval_bytes(self):
        return self.decode_interval_ms * 32

    @property
    def capacity(self):
        return self.buffer_seconds * 32000


audio = AudioSettings.model_validate(
    {
        field: os.environ["AUDIO_" + field.upper()]
        for field in AudioSettings.model_fields
        if "AUDIO_" + field.upper() in os.environ
    }
)
