@echo off
REM =====================================================
REM  WET-Finance App Launcher
REM  Author: Franklin
REM  Description: Activates virtual environment, runs Streamlit app,
REM  and logs all outputs and errors to streamlit.log
REM =====================================================

REM Change directory to your project folder
cd /d "C:\Users\fkiri\Dropbox (Personal)\Frank files\3. PROJECTS\py_2025\WET-Finance App"

REM Activate virtual environment
call ".venv\Scripts\activate.bat"

REM Display message
echo Launching WET-Finance App...
echo Log file: streamlit.log
echo ------------------------------------------------------

REM Start Streamlit and log all output
python -m streamlit run main.py > streamlit.log 2>&1

REM Optionally open Streamlit in browser
start "" "http://localhost:8501"

REM Pause to keep window open after running
echo ------------------------------------------------------
echo Streamlit app closed or crashed. Check streamlit.log for details.
pause
