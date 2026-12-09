from dataclasses import dataclass
from typing import Protocol
import numpy as np


@dataclass(frozen=True)
class Word:
    text: str
    end: int


class Provider(Protocol):
    def initialize(self) -> None: ...
    def decode(
        self, audio: np.ndarray, language: str | None
    ) -> tuple[list[Word], bool]: ...
    def close(self) -> None: ...