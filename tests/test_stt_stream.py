import asyncio

from voice_agent.stt import FinalTranscript, PartialTranscript, StubSTTStream


def test_stub_stt_stream_emits_partial_and_final() -> None:
    async def run_test() -> None:
        audio_queue: asyncio.Queue[bytes] = asyncio.Queue()
        event_queue: asyncio.Queue[object] = asyncio.Queue()
        stream = StubSTTStream(transcripts=["hello", "hello there"], emit_delay=0.01)

        task = asyncio.create_task(stream.run(audio_queue, event_queue))
        await audio_queue.put(b"pcm")

        first = await asyncio.wait_for(event_queue.get(), timeout=1.0)
        second = await asyncio.wait_for(event_queue.get(), timeout=1.0)

        await stream.stop()
        await task

        assert isinstance(first, PartialTranscript)
        assert first.text == "hello"
        assert isinstance(second, FinalTranscript)
        assert second.text == "hello there"

    asyncio.run(run_test())
