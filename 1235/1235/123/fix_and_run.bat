@echo off
REM Change directory to the location of this script
cd /d "%~dp0"

echo 1. Using local environment...
set "PYTHON_EXE=.conda\python.exe"

if not exist "%PYTHON_EXE%" (
    echo Error: Local python environment not found at %PYTHON_EXE%
    echo Please ensure the .conda folder is present.
    pause
    exit /b 1
)

echo.
echo 2. Ensuring dependencies are installed...
"%PYTHON_EXE%" -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Error: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo 3. Starting Streamlit App...
"%PYTHON_EXE%" -m streamlit run app.py
pause
