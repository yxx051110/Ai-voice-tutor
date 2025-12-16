import pyttsx3

def test_pyttsx3():
    print("Testing Offline TTS...")
    engine = pyttsx3.init()
    engine.save_to_file("Hello, this is an offline voice test.", "test_offline.mp3")
    engine.runAndWait()
    print("Done.")

if __name__ == "__main__":
    test_pyttsx3()
