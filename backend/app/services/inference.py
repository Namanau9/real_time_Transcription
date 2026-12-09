import asyncio
import logging
import os
from time import monotonic


class Inference:
    """Keep timed-out native calls counted until their worker actually exits."""

    def __init__(self):
        self.jobs = set()
        self.limit = int(os.getenv("MAX_CONCURRENT_SESSIONS", "1"))
        self.timeout = float(os.getenv("INFERENCE_TIMEOUT_SECONDS", "60"))

    async def run(self, window, provider, language, stop):
        if len(self.jobs) >= self.limit:
            raise BufferError("Inference capacity exhausted")
        started = monotonic()
        task = asyncio.create_task(
            asyncio.to_thread(window.decode, provider, language, stop)
        )
        self.jobs.add(task)

        def finished(job):
            self.jobs.discard(job)
            if not job.cancelled():
                job.exception()
            logging.getLogger("voxstream").info(
                "inference_finished duration_ms=%d active=%d",
                (monotonic() - started) * 1000,
                len(self.jobs),
            )

        task.add_done_callback(finished)
        return await asyncio.wait_for(asyncio.shield(task), self.timeout)
