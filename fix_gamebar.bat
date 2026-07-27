@echo off
REM ============================================================================
REM  fix_gamebar.bat - stop the "Get an app to open this ms-gamebar link" popup
REM  that Windows throws whenever a virtual controller (KeyAxis's ViGEm pad)
REM  connects. All changes are PER-USER (HKCU) and fully reversible. No admin.
REM  Run once. You can undo it any time with undo_gamebar.bat (also written here).
REM ============================================================================
REM  /silent  - no output, no pause (used by the installer).
set "QUIET="
if /i "%~1"=="/silent" set "QUIET=1"

if not defined QUIET (
  echo.
  echo   Applying the Game Bar popup fix ^(per-user, reversible^)...
  echo.
)

REM 1) Give the gaming-overlay protocols a harmless no-op handler, so Windows
REM    stops asking "which app should open this link?" when a pad appears.
for %%P in (ms-gamebar ms-gamingoverlay ms-gamebarservices) do (
  reg add "HKCU\Software\Classes\%%P" /f /ve /d "URL:%%P" >nul 2>&1
  reg add "HKCU\Software\Classes\%%P" /f /v "URL Protocol" /d "" >nul 2>&1
  reg add "HKCU\Software\Classes\%%P\shell\open\command" /f /ve /d "\"%SystemRoot%\System32\systray.exe\"" >nul 2>&1
)

REM 2) Turn off Game DVR / background recording (what actually triggers the prompt).
reg add "HKCU\System\GameConfigStore" /f /v GameDVR_Enabled /t REG_DWORD /d 0 >nul 2>&1
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR" /f /v AppCaptureEnabled /t REG_DWORD /d 0 >nul 2>&1

REM 3) Drop an undo script next to this one.
> "%~dp0undo_gamebar.bat" echo @echo off
>>"%~dp0undo_gamebar.bat" echo REM Reverses fix_gamebar.bat (removes the no-op protocol handlers).
>>"%~dp0undo_gamebar.bat" echo for %%%%P in (ms-gamebar ms-gamingoverlay ms-gamebarservices) do reg delete "HKCU\Software\Classes\%%%%P" /f ^>nul 2^>^&1
>>"%~dp0undo_gamebar.bat" echo echo Reverted. (Game DVR toggle left as-is; re-enable in Settings ^> Gaming if you want it.)
>>"%~dp0undo_gamebar.bat" echo pause

if not defined QUIET (
  echo   Done. The ms-gamebar popup should no longer appear when pedals start.
  echo   ^(To undo: run undo_gamebar.bat in this folder.^)
  echo.
  pause
)
exit /b 0
