@echo off
echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Starting AI Voice Tutor...
streamlit run app.py
pause
