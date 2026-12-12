@echo off
rem netapp_automation local launcher (Windows). Double-click to run.
rem Keep this file ASCII-only: cmd.exe parses .bat files in the OEM code page.
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"
if exist "%VENV_PY%" goto run

echo [1/2] Preparing Python virtual environment (.venv)...
call :find_python
if errorlevel 1 goto use_uv
%PY_CMD% -m venv ".venv"
if errorlevel 1 goto use_uv
goto run

:use_uv
echo Python 3.10+ not found. Using uv to download a private Python 3.12...
where uv >nul 2>&1
if not errorlevel 1 goto uv_ready
if not exist "%USERPROFILE%\.local\bin\uv.exe" goto install_uv
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
goto uv_ready

:install_uv
echo Installing uv (https://astral.sh/uv)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
where uv >nul 2>&1
if errorlevel 1 goto fail_uv

:uv_ready
if exist ".venv" rmdir /s /q ".venv"
uv venv --seed --python 3.12 ".venv"
if errorlevel 1 goto fail_venv

:run
echo [2/2] Checking packages and starting server...
"%VENV_PY%" "%~dp0scripts\run_local_server.py" %*
if errorlevel 1 goto failed
goto end

:find_python
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 (
  set "PY_CMD=py -3"
  exit /b 0
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 (
  set "PY_CMD=python"
  exit /b 0
)
exit /b 1

:fail_uv
echo [ERROR] Could not install uv. Install Python 3.12 from https://www.python.org and run again.
goto failed

:fail_venv
echo [ERROR] Could not create the virtual environment.
goto failed

:failed
echo.
echo Something went wrong. Read the messages above.
pause
exit /b 1

:end
endlocal
