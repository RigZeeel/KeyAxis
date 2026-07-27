@echo off
REM ============================================================================
REM  fix_gamebar.bat - stop the "Get an app to open this ms-gamebar link" popup
REM  that Windows throws whenever a virtual controller (KeyAxis's ViGEm pad)
REM  connects.
REM
REM  Everything is PER-USER (HKCU), needs no admin, and is FULLY reversible:
REM  before changing anything we record the previous state under
REM  HKCU\Software\KeyAxis\GameBarBackup, and undo_gamebar.bat puts it back
REM  exactly as it was - restoring old values, and deleting only the keys that
REM  did not exist beforehand.
REM
REM    fix_gamebar.bat            run interactively
REM    fix_gamebar.bat /silent    no output, no pause (used by the installer)
REM ============================================================================
setlocal EnableDelayedExpansion

set "QUIET="
if /i "%~1"=="/silent" set "QUIET=1"

set "BK=HKCU\Software\KeyAxis\GameBarBackup"
set "GCS=HKCU\System\GameConfigStore"
set "GDVR=HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR"
REM Where full .reg exports of any PRE-EXISTING handlers are kept, so we can put
REM them back byte-for-byte rather than just deleting what we added.
set "BKDIR=%LOCALAPPDATA%\KeyAxis\gamebar_backup"

if not defined QUIET (
  echo.
  echo   Applying the Game Bar popup fix ^(per-user, reversible^)...
  echo.
)

REM -- 1) Record the ORIGINAL state, once. Never overwrite an existing backup,
REM       or running this twice would capture our own changes as "original".
reg query "%BK%" /v Saved >nul 2>&1
if errorlevel 1 (
  call :SaveDword "%GCS%"  GameDVR_Enabled    gcs_GameDVR_Enabled
  call :SaveDword "%GDVR%" AppCaptureEnabled  gdvr_AppCaptureEnabled
  for %%P in (ms-gamebar ms-gamingoverlay ms-gamebarservices) do call :SaveKeyExists %%P
  reg add "%BK%" /f /v Saved /t REG_DWORD /d 1 >nul 2>&1
)

REM -- 2) Give the gaming-overlay protocols a harmless no-op handler, so Windows
REM       stops asking "which app should open this link?" when a pad appears.
for %%P in (ms-gamebar ms-gamingoverlay ms-gamebarservices) do (
  reg add "HKCU\Software\Classes\%%P" /f /ve /d "URL:%%P" >nul 2>&1
  reg add "HKCU\Software\Classes\%%P" /f /v "URL Protocol" /d "" >nul 2>&1
  reg add "HKCU\Software\Classes\%%P\shell\open\command" /f /ve /d "\"%SystemRoot%\System32\systray.exe\"" >nul 2>&1
)

REM -- 3) Turn off Game DVR / background recording (what actually triggers it).
reg add "%GCS%"  /f /v GameDVR_Enabled   /t REG_DWORD /d 0 >nul 2>&1
reg add "%GDVR%" /f /v AppCaptureEnabled /t REG_DWORD /d 0 >nul 2>&1

REM  (undo_gamebar.bat ships alongside this script - it reads the backup above.)

if not defined QUIET (
  echo   Done. The ms-gamebar popup should no longer appear when pedals start.
  echo   ^(To undo: run undo_gamebar.bat in this folder. The KeyAxis uninstaller
  echo    also runs it automatically.^)
  echo.
  pause
)
exit /b 0


REM ---------------------------------------------------------------- helpers --
:SaveDword
REM  %1=key  %2=value name  %3=backup value name.  Stores the current value, or
REM  the marker ABSENT when the value doesn't exist yet.
set "CUR="
for /f "tokens=2,*" %%A in ('reg query %1 /v %2 2^>nul ^| findstr /i /c:"%~2"') do set "CUR=%%B"
if defined CUR (
  reg add "%BK%" /f /v %3 /d "!CUR!" >nul 2>&1
) else (
  reg add "%BK%" /f /v %3 /d "ABSENT" >nul 2>&1
)
exit /b 0

:SaveKeyExists
REM  %1=protocol name. Records whether the user already had a handler. If they
REM  did, export the WHOLE key first - we're about to overwrite its value, and
REM  "don't delete it" isn't enough on its own to call this reversible.
reg query "HKCU\Software\Classes\%~1" >nul 2>&1
if errorlevel 1 (
  reg add "%BK%" /f /v "existed_%~1" /d "0" >nul 2>&1
) else (
  if not exist "%BKDIR%" mkdir "%BKDIR%" >nul 2>&1
  reg export "HKCU\Software\Classes\%~1" "%BKDIR%\%~1.reg" /y >nul 2>&1
  reg add "%BK%" /f /v "existed_%~1" /d "1" >nul 2>&1
)
exit /b 0
