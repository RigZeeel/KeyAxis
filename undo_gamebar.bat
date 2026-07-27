@echo off
REM Reverses fix_gamebar.bat (removes the no-op protocol handlers).
for %%P in (ms-gamebar ms-gamingoverlay ms-gamebarservices) do reg delete "HKCU\Software\Classes\%%P" /f >nul 2>&1
echo Reverted. (Game DVR toggle left as-is; re-enable in Settings > Gaming if you want it.)
pause
