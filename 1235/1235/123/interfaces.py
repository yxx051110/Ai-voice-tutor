from abc import ABC, abstractmethod

class VoiceInputInterface(ABC):
    """Interface for voice input (STT)"""
    @abstractmethod
    def record(self, audio_bytes: bytes) -> str:
        """Transcribe audio bytes to text"""
        pass

class LLMInterface(ABC):
    """Interface for Language Model"""
    @abstractmethod
    def chat(self, message: str, history: list = None) -> str:
        """Send message to LLM and get response"""
        pass

class TTSInterface(ABC):
    """Interface for Text-to-Speech"""
    @abstractmethod
    async def speak(self, text: str, output_file: str) -> None:
        """Convert text to speech and save to file"""
        pass
