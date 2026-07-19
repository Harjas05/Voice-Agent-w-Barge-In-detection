import asyncio

from voice_agent.agent_state import AgentState, TurnState
from voice_agent.orchestrator import Orchestrator


class FakeLLM:
    def __init__(self) -> None:
        self.cancelled = False

    async def stream_reply(self, history):
        self.cancelled = False
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        yield "token"


class FakeTTS:
    def __init__(self) -> None:
        self.stop_called = False

    async def speak(self, text):
        yield b"audio"

    def stop(self) -> None:
        self.stop_called = True


def test_state_machine_transitions() -> None:
    state = TurnState()

    assert state.current_state == AgentState.LISTENING

    state.handle("user_speech_started")
    assert state.current_state == AgentState.USER_SPEAKING

    state.handle("turn_complete")
    assert state.current_state == AgentState.THINKING

    state.handle("first_llm_token")
    assert state.current_state == AgentState.SPEAKING

    state.handle("playback_finished")
    assert state.current_state == AgentState.LISTENING


def test_barge_in_cancels_llm_and_stops_tts() -> None:
    async def run_test() -> None:
        llm = FakeLLM()
        tts = FakeTTS()
        orchestrator = Orchestrator(llm=llm, tts=tts)

        await orchestrator.start_turn("hello")
        await asyncio.sleep(0)
        await orchestrator.handle_user_speech_started()

        assert orchestrator.state.current_state == AgentState.USER_SPEAKING
        assert llm.cancelled is True
        assert tts.stop_called is True
        assert orchestrator.history[-1]["role"] == "assistant"
        assert "interrupted" in orchestrator.history[-1]["content"].lower()

    asyncio.run(run_test())
