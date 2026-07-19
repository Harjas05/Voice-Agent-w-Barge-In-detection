from __future__ import annotations

from .orchestrator import Orchestrator


class StubLLM:
    async def stream_reply(self, history):
        yield "hello"


class StubTTS:
    async def speak(self, text):
        yield b"audio"

    def stop(self) -> None:
        print("tts stopped")


def main() -> None:
    orchestrator = Orchestrator(llm=StubLLM(), tts=StubTTS())
    print("voice-agent scaffold ready")


if __name__ == "__main__":
    main()
