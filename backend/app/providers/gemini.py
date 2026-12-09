import asyncio
import logging
import os
import threading
from typing import Protocol
import numpy as np
from google import genai
from google.genai import types

from app.providers.base import Provider, Word


class GeminiProvider:
    def __init__(self):
        self.client: genai.Client | None = None
        self.session = None
        self._receive_task = None
        self._audio_queue: asyncio.Queue | None = None
        self._interim_buffer: str = ""
        self._final_buffer: str = ""
        self._last_text: str = ""
        self._language: str | None = None
        self._logger = logging.getLogger("voxstream.gemini")
        self._model = os.getenv("GEMINI_MODEL", "gemini-3.5-transcribe-live")
        self._api_key = os.getenv("GEMINI_API_KEY")
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._lock = threading.Lock()

    def initialize(self) -> None:
        if not self._api_key:
            raise RuntimeError("GEMINI_API_KEY environment variable is required")
        self._logger.info("Initializing Gemini Live provider with model: %s", self._model)
        self.client = genai.Client(
            api_key=self._api_key,
            http_options={"api_version": "v1beta"},
        )
        self._logger.info("Gemini client initialized")

    def _map_language(self, language: str | None) -> list[str]:
        if language is None or language == "auto":
            return []
        if language == "hi":
            return ["hi-IN"]
        if language == "en":
            return ["en-US"]
        return []

    async def _connect_session(self, language: str | None) -> None:
        config = types.LiveConnectConfig(
            response_modalities=["TEXT"],
            input_audio_transcription=types.AudioTranscriptionConfig(),
        )
        self._logger.info("Connecting to Gemini Live API")
        self._ctx = self.client.aio.live.connect(
            model=self._model,
            config=config,
        )
        self.session = await self._ctx.__aenter__()
        self._logger.info("Gemini Live session connected")

    async def _receive_loop(self) -> None:
        try:
            async for response in self.session.receive():
                self._logger.info("Received response from Gemini")
                server_content = response.server_content
                if not server_content:
                    continue
                if server_content.input_transcription:
                    tr = server_content.input_transcription
                    if tr.text:
                        self._logger.info("Transcription: %s (finished=%s)", tr.text, getattr(tr, "finished", None))
                        with self._lock:
                            self._interim_buffer = tr.text
                            if getattr(tr, "finished", False) or tr.text == self._last_text:
                                self._final_buffer = tr.text
                            self._last_text = tr.text
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self._logger.error("Gemini receive loop error: %s", repr(e))

    async def _run_session(self, language: str | None) -> None:
        self._language = language
        self._interim_buffer = ""
        self._final_buffer = ""
        self._last_text = ""
        self._audio_queue = asyncio.Queue()
        await self._connect_session(language)
        self._receive_task = asyncio.ensure_future(self._receive_loop())
        self._ready.set()
        # Keep the loop running
        await asyncio.Event().wait()

    def _start_background(self, language: str | None) -> None:
        self._loop = asyncio.new_event_loop()
        self._ready.clear()
        self._thread = threading.Thread(
            target=self._run_loop, args=(language,), daemon=True
        )
        self._thread.start()
        self._ready.wait(timeout=30)

    def _run_loop(self, language: str | None) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._run_session(language))

    def start_session(self, language: str | None) -> None:
        self._start_background(language)

    def send_audio(self, audio_chunk: bytes) -> None:
        if self._audio_queue and self.session and self._loop:
            mime_type = "audio/pcm;rate=16000"
            blob = types.Blob(data=audio_chunk, mime_type=mime_type)
            asyncio.run_coroutine_threadsafe(
                self.session.send_realtime_input(audio=blob), self._loop
            )

    def get_interim(self) -> str:
        with self._lock:
            interim = self._interim_buffer
            self._interim_buffer = ""
            return interim

    def get_final_and_clear(self) -> str:
        with self._lock:
            final = self._final_buffer
            self._final_buffer = ""
            return final

    def close_session(self) -> None:
        if self._receive_task and not self._receive_task.done():
            self._receive_task.cancel()
        if self.session and self._loop:
            try:
                fut = asyncio.run_coroutine_threadsafe(self.session.close(), self._loop)
                fut.result(timeout=5)
            except Exception:
                pass
        if self._loop:
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread:
            self._thread.join(timeout=5)

    def close(self) -> None:
        self._logger.info("Closing Gemini provider")
        self.close_session()
        self.client = None


class GeminiStreamingProvider:
    def __init__(self):
        self._provider = GeminiProvider()
        self._session_started = False

    def initialize(self) -> None:
        self._provider.initialize()

    def decode(
        self, audio: np.ndarray, language: str | None
    ) -> tuple[list[Word], bool]:
        if not self._session_started:
            self._provider.start_session(language)
            self._session_started = True

        audio_bytes = (audio * 32768).astype(np.int16).tobytes()
        self._provider.send_audio(audio_bytes)

        # Brief wait for transcription results
        import time
        time.sleep(0.5)

        words = []
        interim = self._provider.get_interim()
        if interim:
            words.append(Word(interim, len(audio)))

        final = self._provider.get_final_and_clear()
        endpoint = False
        if final:
            words = [Word(final, len(audio))]
            endpoint = True

        return words, endpoint

    def close(self) -> None:
        if self._session_started:
            self._provider.close_session()
        self._provider.close()
        self._session_started = False