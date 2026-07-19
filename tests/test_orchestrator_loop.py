import asyncio

from voice_agent.agent_state import AgentState
from voice_agent.orchestrator import Orchestrator


class FakeLLM:
    def __init__(self) -> None:
        self.calls: list[list[dict[str, str]]] = []

    async def stream_reply(self, history):
        self.calls.append(history)
        yield "reply"


class FakeTTS:
    def __init__(self) -> None:
        self.speeches: list[str] = []
        self.stop_calls = 0

    async def speak(self, text: str):
        self.speeches.append(text)
        yield b"audio"

    def stop(self) -> None:
        self.stop_calls += 1


def test_orchestrator_processes_final_transcript_into_reply() -> None:
    async def run_test() -> None:
        llm = FakeLLM()
        tts = FakeTTS()
        orchestrator = Orchestrator(llm=llm, tts=tts)

        await orchestrator.handle_partial_transcript("hello")
        assert orchestrator.state.current_state == AgentState.USER_SPEAKING

        await orchestrator.handle_final_transcript("hello there")
        await asyncio.sleep(0.01)

        assert orchestrator.state.current_state == AgentState.LISTENING
        assert llm.calls
        assert llm.calls[0][-1]["content"] == "hello there"
        assert tts.speeches == ["reply"]

    asyncio.run(run_test())
