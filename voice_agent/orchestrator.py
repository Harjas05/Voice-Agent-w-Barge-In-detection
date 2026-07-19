from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .agent_state import AgentState, TurnState


class LLMClient(Protocol):
    async def stream_reply(self, history: list[dict[str, str]]):
        ...


class TTSPlayer(Protocol):
    async def speak(self, text: str):
        ...

    def stop(self) -> None:
        ...


@dataclass
class LatencyRecord:
    turn_id: int
    event: str
    timestamp: float


class Orchestrator:
    def __init__(self, llm: LLMClient, tts: TTSPlayer, latency_log_path: str | Path | None = None) -> None:
        self.llm = llm
        self.tts = tts
        self.state = TurnState()
        self.history: list[dict[str, str]] = []
        self._task: asyncio.Task[None] | None = None
        self.turn_id = 0
        self._pending_user_text: str | None = None
        self._latency_log_path = Path(latency_log_path) if latency_log_path is not None else None
        self._latency_records: list[dict[str, object]] = []
        self._turn_started_at: float | None = None

    async def start_turn(self, user_text: str) -> None:
        self.turn_id += 1
        self._turn_started_at = time.time()
        self.history.append({"role": "user", "content": user_text})
        self.state.handle("user_speech_started")
        self._task = asyncio.create_task(self._run_reply())
        await asyncio.sleep(0)

    async def handle_partial_transcript(self, text: str) -> None:
        self._pending_user_text = text
        self.state.handle("user_speech_started")
        self._log_event("partial_transcript", text=text)

    async def handle_final_transcript(self, text: str) -> None:
        self._pending_user_text = text
        self.history.append({"role": "user", "content": text})
        self.state.handle("turn_complete")
        self._log_event("turn_complete", text=text)
        self._task = asyncio.create_task(self._run_reply())
        await self._task

    async def handle_user_speech_started(self) -> None:
        if self._task is not None and not self._task.done():
            if self.state.current_state in {AgentState.THINKING, AgentState.SPEAKING}:
                self.state.handle("barge_in")
            self.tts.stop()
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self.history.append({"role": "assistant", "content": "Interrupted response"})
            self.state.handle("user_speech_started")
            self._log_event("barge_in")

    async def _speak_reply(self) -> None:
        self._log_event("tts_first_audio")
        async for _ in self.tts.speak("reply"):
            break

    async def _run_reply(self) -> None:
        self.state.handle("first_llm_token")
        self._log_event("llm_first_token")
        try:
            async for token in self.llm.stream_reply(self.history):
                if token:
                    break
        except asyncio.CancelledError:
            raise
        await self._speak_reply()
        self.state.handle("playback_finished")

    def _log_event(self, event: str, **payload: object) -> None:
        record = {
            "turn_id": self.turn_id,
            "event": event,
            "timestamp": time.time(),
            **payload,
        }
        self._latency_records.append(record)
        if self._latency_log_path is not None:
            self._latency_log_path.parent.mkdir(parents=True, exist_ok=True)
            with self._latency_log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
