# AI Voice Tutor Demo

This project implements the AI Voice Interaction architecture described in the team plan.

## Features
- **Voice Interaction**: Speak to the AI and hear the response.
- **Roles**: Switch between English Tutor, Strict Examiner, etc.
- **Architecture**: Built using OOP principles (Interfaces, Services).
- **Tech Stack**: Streamlit, OpenAI (Whisper/GPT), Edge TTS.

## Setup
1. Run `run_demo.bat` to install dependencies and start the app.
2. Enter your OpenAI API Key in the sidebar (supports DeepSeek via Base URL).

## Project Structure
- `app.py`: Main application (UI/Controller).
- `interfaces.py`: Abstract Base Classes (VoiceInput, LLM, TTS).
- `services.py`: Concrete implementations of services.
- `requirements.txt`: Python dependencies.
