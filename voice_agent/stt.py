from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Protocol


@dataclass
class PartialTranscript:
    text: str
    timestamp: float


@dataclass
class FinalTranscript:
    text: str
    timestamp: float


class STTStream(Protocol):
    async def run(self, audio_queue: asyncio.Queue[bytes], event_queue: asyncio.Queue[object]) -> None:
        ...

    async def stop(self) -> None:
        ...


class StubSTTStream:
    def __init__(self, transcripts: list[str], emit_delay: float = 0.0) -> None:
        self.transcripts = transcripts
        self.emit_delay = emit_delay
        self._stopped = False

    async def run(self, audio_queue: asyncio.Queue[bytes], event_queue: asyncio.Queue[object]) -> None:
        while not self._stopped:
            try:
                chunk = await asyncio.wait_for(audio_queue.get(), timeout=0.05)
            except asyncio.TimeoutError:
                continue
            if not chunk:
                continue
            for idx, text in enumerate(self.transcripts):
                if idx == 0:
                    event_queue.put_nowait(PartialTranscript(text=text, timestamp=time.time()))
                else:
                    event_queue.put_nowait(FinalTranscript(text=text, timestamp=time.time()))
                if self.emit_delay:
                    await asyncio.sleep(self.emit_delay)
            break

    async def stop(self) -> None:
        self._stopped = True
