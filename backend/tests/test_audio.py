import pytest
from app.services.audio import Window, validate_frame
from app.providers.whisper import Word


@pytest.mark.parametrize(
    "frame", [b"", b"x", bytes(8194)], ids=["empty", "odd", "oversize"]
)
def test_invalid(frame):
    with pytest.raises(ValueError):
        validate_frame(frame)


def test_stable_prefix_and_flush():
    class Decoder:
        def decode(self, audio, lang):
            assert audio.max() == 0.5
            return (
                [Word("आज", 3200), Word("meeting", len(audio) - 1000)]
                if len(audio) in (16000, 32000)
                else [Word("meeting", 12000)]
            ), False

    w = Window()
    for _ in range(2):
        for _ in range(20):
            w.append(b"\x00\x40" * 800)
        events = w.decode(Decoder(), None)
    assert events[0]["text"] == "आज"
    assert events[1]["text"] == "meeting"
    assert w.decode(Decoder(), None, True)[0]["text"] == "meeting"
    assert not w.pcm


def test_buffer_limit():
    w = Window()
    for _ in range(120):
        w.append(bytes(8000))
    with pytest.raises(BufferError):
        w.append(bytes(2))
