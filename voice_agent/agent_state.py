from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class AgentState(str, Enum):
    LISTENING = "LISTENING"
    USER_SPEAKING = "USER_SPEAKING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"


@dataclass
class TurnState:
    current_state: AgentState = AgentState.LISTENING
    history: list[dict[str, str]] = field(default_factory=list)

    def handle(self, event: str) -> None:
        if self.current_state == AgentState.LISTENING and event == "user_speech_started":
            self.current_state = AgentState.USER_SPEAKING
        elif self.current_state == AgentState.USER_SPEAKING and event == "turn_complete":
            self.current_state = AgentState.THINKING
        elif self.current_state == AgentState.THINKING and event == "first_llm_token":
            self.current_state = AgentState.SPEAKING
        elif self.current_state == AgentState.SPEAKING and event == "playback_finished":
            self.current_state = AgentState.LISTENING
        elif self.current_state in {AgentState.THINKING, AgentState.SPEAKING} and event == "barge_in":
            self.current_state = AgentState.INTERRUPTED
        elif self.current_state == AgentState.INTERRUPTED and event == "user_speech_started":
            self.current_state = AgentState.USER_SPEAKING
