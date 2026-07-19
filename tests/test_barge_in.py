import asyncio

from voice_agent.agent_state import AgentState
from voice_agent.orchestrator import Orchestrator


class InterruptibleLLM:
    def __init__(self) -> None:
        self.cancelled = False

    async def stream_reply(self, history):
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        yield "reply"


class InterruptibleTTS:
    def __init__(self) -> None:
        self.stop_calls = 0

    async def speak(self, text: str):
        yield b"audio"

    def stop(self) -> None:
        self.stop_calls += 1


def test_barge_in_interrupts_active_reply() -> None:
    async def run_test() -> None:
        llm = InterruptibleLLM()
        tts = InterruptibleTTS()
        orchestrator = Orchestrator(llm=llm, tts=tts)

        await orchestrator.start_turn("hello")
        await orchestrator.handle_user_speech_started()

        assert llm.cancelled is True
        assert tts.stop_calls == 1
        assert orchestrator.state.current_state == AgentState.USER_SPEAKING
        assert orchestrator.history[-1]["content"] == "Interrupted response"

    asyncio.run(run_test())
