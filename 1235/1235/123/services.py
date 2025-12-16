import os
import tempfile
import edge_tts
import pyttsx3
import speech_recognition as sr
from openai import OpenAI, APIConnectionError, AuthenticationError
from interfaces import VoiceInputInterface, LLMInterface, TTSInterface

PROVIDER_URLS = {
    "openai": None,
    "groq": "https://api.groq.com/openai/v1",
    "deepseek": "https://api.deepseek.com"
}

def _resolve_base_url(provider=None, base_url=None):
    p = (provider or "").strip().lower()
    if base_url:
        return base_url.strip()
    if p in PROVIDER_URLS:
        return PROVIDER_URLS[p]
    return None

class WhisperService(VoiceInputInterface):
    def __init__(self, api_key=None, base_url=None, provider="openai"):
        self.client = None

    def record(self, audio_bytes: bytes) -> str:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_audio:
            temp_audio.write(audio_bytes)
            temp_audio_path = temp_audio.name
        try:
            recognizer = sr.Recognizer()
            with sr.AudioFile(temp_audio_path) as source:
                audio = recognizer.record(source)
            
            # Try Google Web Speech API first (Faster & Better, requires internet)
            try:
                text = recognizer.recognize_google(audio)
                return text
            except sr.RequestError:
                # API was unreachable or unresponsive
                pass
            except sr.UnknownValueError:
                # Speech was unintelligible
                pass
            except Exception:
                pass

            # Fallback to Sphinx (Offline, Slower, Lower Accuracy)
            try:
                text = recognizer.recognize_sphinx(audio)
                return text
            except Exception as e:
                return f"[Error in STT: Google API failed and Offline Sphinx failed: {str(e)}]"
        finally:
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)

class TutorAgent(LLMInterface):
    def __init__(self, api_key=None, base_url=None, provider="openai", system_prompt="You are a helpful AI tutor.", model="gpt-3.5-turbo"):
        if api_key:
            api_key = api_key.strip()
        resolved_url = _resolve_base_url(provider, base_url)
        self.client = OpenAI(api_key=api_key, base_url=resolved_url) if api_key else None
        self.system_prompt = system_prompt
        self.model = model

    def chat(self, message: str, history: list = None) -> str:
        if not self.client:
            return "[Error: API Key not configured]"
        
        messages = [{"role": "system", "content": self.system_prompt}]
        if history:
            # Ensure history format is correct
            messages.extend(history)
        messages.append({"role": "user", "content": message})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages
            )
            return response.choices[0].message.content
        except APIConnectionError:
            return f"[Error in LLM: Connection error. Unable to connect to '{self.client.base_url}'. Please check your internet connection or Base URL.]"
        except AuthenticationError:
            return "[Error in LLM: Authentication failed. Please check your API Key.]"
        except Exception as e:
            error_msg = str(e)
            print(f"LLM Error Details: {error_msg}") # Log to console for debugging
            if "405" in error_msg:
                  return f"[Error in LLM: 405 Method Not Allowed. This usually means the Base URL '{self.client.base_url}' is incorrect for Chat Completions. For DeepSeek, try 'https://api.deepseek.com'.]"
            if "402" in error_msg or "Insufficient Balance" in error_msg:
                  return "[Error in LLM: Your API account has insufficient balance. Please top up your credits at the provider's dashboard (e.g., DeepSeek Platform).]"
            return f"[Error in LLM: {error_msg}]"

class EdgeTTSService(TTSInterface):
    def __init__(self, voice="en-US-AriaNeural", mode="online"):
        self.voice = voice
        self.mode = mode # 'online' or 'offline'

    async def speak(self, text: str, output_file: str) -> None:
        if self.mode == "offline":
            self._speak_offline(text, output_file)
            return

        try:
            # Try Online Edge TTS first
            communicate = edge_tts.Communicate(text, self.voice)
            await communicate.save(output_file)
        except Exception as e:
            print(f"EdgeTTS Error: {e}. Switching to Offline TTS (pyttsx3).")
            self._speak_offline(text, output_file)

    def _speak_offline(self, text: str, output_file: str) -> None:
        try:
            engine = pyttsx3.init()
            # Try to set a voice that matches the language if possible, but default is fine
            # SAPI5 usually has a default voice
            engine.save_to_file(text, output_file)
            engine.runAndWait()
        except Exception as e2:
            print(f"Offline TTS Error: {e2}")
            raise e2
