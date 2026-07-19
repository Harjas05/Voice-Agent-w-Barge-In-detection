import asyncio
import json
import tempfile
from pathlib import Path

from voice_agent.orchestrator import Orchestrator


class LoggingLLM:
    async def stream_reply(self, history):
        yield "reply"


class LoggingTTS:
    async def speak(self, text: str):
        yield b"audio"

    def stop(self) -> None:
        return None


def test_latency_records_are_written() -> None:
    async def run_test() -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "latency.jsonl"
            orchestrator = Orchestrator(llm=LoggingLLM(), tts=LoggingTTS(), latency_log_path=path)
            await orchestrator.handle_partial_transcript("hello")
            await orchestrator.handle_final_transcript("hello there")

            records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
            assert records
            assert any(record["event"] == "partial_transcript" for record in records)
            assert any(record["event"] == "turn_complete" for record in records)
            assert any(record["event"] == "llm_first_token" for record in records)
            assert any(record["event"] == "tts_first_audio" for record in records)

    asyncio.run(run_test())
