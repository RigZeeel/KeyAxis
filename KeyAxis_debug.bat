@echo off
REM KeyAxis DEBUG launcher — runs with a visible console and logs everything,
REM so any crash/traceback is captured to keyaxis_debug.log for diagnosis.
cd /d "%~dp0"
echo.
echo   Launching KeyAxis (DEBUG - console visible, logging to keyaxis_debug.log)
echo   If it crashes, the error is shown below and saved to the log file.
echo.
python app.py 1> keyaxis_debug.log 2>&1
echo.
echo   ============ app exited - output below ============
type keyaxis_debug.log
echo.
echo   ==================================================
echo   (keyaxis_debug.log saved in this folder)
pause
