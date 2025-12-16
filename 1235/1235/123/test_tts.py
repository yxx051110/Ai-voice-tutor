import asyncio
import edge_tts

async def test_tts():
    print("Testing Edge TTS...")
    text = "Hello, this is a test of the voice system."
    voice = "en-US-AriaNeural"
    output = "test_audio.mp3"
    try:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output)
        print(f"Success! Saved to {output}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_tts())
