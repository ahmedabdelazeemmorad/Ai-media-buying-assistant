@echo off
REM ============================================================
REM  AI Media Buying Assistant - one-click launcher (Windows)
REM  Double-click this file, or run it from a terminal.
REM ============================================================
cd /d "%~dp0"
echo.
echo  Starting AI Media Buying Assistant dashboard...
echo  A browser tab will open at http://localhost:8501
echo  (First launch sets up data + models, so give it a moment.)
echo.
python -m streamlit run dashboard/app.py
pause
