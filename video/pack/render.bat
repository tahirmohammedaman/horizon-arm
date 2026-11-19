@echo off
rem Render the horizon-arm launch film (1920x1080) and cut it to horizon-arm.mp4.
rem Needs Blender 5.x. Finds the newest install under Program Files, or set BLENDER
rem to blender.exe first. Stop any time; running it again resumes, then re-cuts
rem (so it also picks up a new track in video\music\).
cd /d "%~dp0"
rem The pack holds the launch film; the scripts' default film is now anatomy.
set "HORIZON_FILM=launch"
if not defined BLENDER for /d %%d in ("%ProgramFiles%\Blender Foundation\Blender*") do set "BLENDER=%%~d\blender.exe"
if not defined BLENDER set "BLENDER=blender"
"%BLENDER%" -b --factory-startup --python "%CD%\video\blender\scene.py" -- --quality final --out "%CD%\video\build\frames\final" --save
rem Any non-zero exit stops here. "if errorlevel 1" misses negative codes (a killed
rem or crashed Blender), which used to fall through and cut a partial film.
if %errorlevel% neq 0 exit /b 1
set "MUSIC="
for %%f in (video\music\*.mp3 video\music\*.wav video\music\*.flac video\music\*.ogg video\music\*.m4a video\music\*.aac) do if not defined MUSIC set "MUSIC=%CD%\%%f"
set CUT="%BLENDER%" -b --factory-startup --python "%CD%\video\blender\edit.py" -- --frames "%CD%\video\build\frames\final" --titles "%CD%\video\build\titles\final" --out "%CD%\horizon-arm.mp4" --fps 30
if defined MUSIC (%CUT% --music "%MUSIC%") else (%CUT%)
if %errorlevel% neq 0 exit /b 1
echo done: %CD%\horizon-arm.mp4
pause
