@echo off
setlocal
pushd "%~dp0" >nul
if errorlevel 1 (
    echo [ERROR] Could not open the project directory.
    pause
    exit /b 2
)

set "PYTHON_EXE="

if defined VIRTUAL_ENV (
    if exist "%VIRTUAL_ENV%\Scripts\python.exe" (
        set "PYTHON_EXE=%VIRTUAL_ENV%\Scripts\python.exe"
    )
)

if not defined PYTHON_EXE (
    if exist ".venv\Scripts\python.exe" (
        set "PYTHON_EXE=%CD%\.venv\Scripts\python.exe"
    )
)

if not defined PYTHON_EXE (
    if exist "..\.venv\Scripts\python.exe" (
        set "PYTHON_EXE=%CD%\..\.venv\Scripts\python.exe"
    )
)

if not defined PYTHON_EXE (
    where python >nul 2>nul
    if not errorlevel 1 set "PYTHON_EXE=python"
)

if not defined PYTHON_EXE (
    echo [ERROR] Python was not found.
    echo Install 64-bit Python 3.11 or newer, then run this file again.
    popd
    pause
    exit /b 2
)

echo Using Python: %PYTHON_EXE%
"%PYTHON_EXE%" build_exe.py %*
set "BUILD_RESULT=%ERRORLEVEL%"
popd

if not "%BUILD_RESULT%"=="0" (
    echo.
    echo Build failed. Review the messages above.
    pause
    exit /b %BUILD_RESULT%
)

echo.
echo Build finished. Open the dist folder to find the EXE and ZIP.
pause
exit /b 0
