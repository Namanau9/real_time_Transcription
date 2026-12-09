import asyncio
import logging
import os
from typing import Protocol
import numpy as np
from google import genai
from google.genai import types

from app.config import audio as settings
from app.providers.base import Provider, Word


class GeminiProvider:
    def __init__(self):
        self.client: genai.Client | None = None
        self.session = None
        self._receive_task: asyncio.Task | None = None
        self._audio_queue: asyncio.Queue | None = None
        self._transcript_buffer: list[str] = []
        self._interim_buffer: str = ""
        self._final_buffer: str = ""
        self._language: str | None = None
        self._logger = logging.getLogger("voxstream.gemini")
        self._model = os.getenv("GEMINI_MODEL", "gemini-3.5-transcribe-live")
        self._api_key = os.getenv("GEMINI_API_KEY")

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
        language_codes = self._map_language(language)
        config = types.LiveConnectConfig(
            response_modalities=["TEXT"],
            input_audio_transcription=types.AudioTranscriptionConfig(
                language_codes=language_codes,
                mode="VERBATIM",
            ),
        )
        self._logger.info("Connecting to Gemini Live API with language_codes: %s", language_codes)
        self.session = await self.client.aio.live.connect(
            model=self._model,
            config=config,
        )
        self._logger.info("Gemini Live session connected")

    async def _receive_loop(self) -> None:
        try:
            async for response in self.session.receive():
                server_content = response.server_content
                if not server_content:
                    continue

                if server_content.interim_input_transcription:
                    interim = server_content.interim_input_transcription
                    if interim.text:
                        self._interim_buffer = interim.text

                if server_content.input_transcription:
                    final = server_content.input_transcription
                    if final.text:
                        self._final_buffer = final.text
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self._logger.error("Gemini receive loop error: %s", e)
            raise

    async def start_session(self, language: str | None) -> None:
        self._language = language
        self._transcript_buffer = []
        self._interim_buffer = ""
        self._final_buffer = ""
        self._audio_queue = asyncio.Queue()
        await self._connect_session(language)
        self._receive_task = asyncio.create_task(self._receive_loop())

    def send_audio(self, audio_chunk: bytes) -> None:
        if self._audio_queue and self.session:
            mime_type = "audio/pcm;rate=16000"
            self._audio_queue.put_nowait(
                types.Blob(data=audio_chunk, mime_type=mime_type)
            )

    async def flush_audio(self) -> None:
        if self.session:
            await self.session.send_realtime_input(audio_stream_end=True)

    def get_interim(self) -> str:
        return self._interim_buffer

    def get_final_and_clear(self) -> str:
        final = self._final_buffer
        self._final_buffer = ""
        return final

    async def close_session(self) -> None:
        if self._receive_task:
            self._receive_task.cancel()
            try:
                await self._receive_task
            except asyncio.CancelledError:
                pass
        if self.session:
            await self.session.close()
            self.session = None

    def close(self) -> None:
        self._logger.info("Closing Gemini provider")
        if self._receive_task and not self._receive_task.done():
            self._receive_task.cancel()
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
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(self._provider.start_session(language))
            else:
                loop.run_until_complete(self._provider.start_session(language))
            self._session_started = True
            self._provider._language = language

        audio_bytes = (audio * 32768).astype(np.int16).tobytes()
        self._provider.send_audio(audio_bytes)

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
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(self._provider.close_session())
            else:
                loop.run_until_complete(self._provider.close_session())
        self._provider.close()
        self._session_started = False