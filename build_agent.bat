@echo off
REM Build the Python agent into a standalone Windows executable using Nuitka.
REM Run this after generating agent.py from the web UI.

if "%~1"=="" (
    echo Usage: build_agent.bat ^<path_to_agent.py^>
    echo Example: build_agent.bat .\data\agent.py
    exit /b 1
)

set AGENT_FILE=%~1
set OUTPUT_DIR=%~dp1

echo Building standalone executable from %AGENT_FILE% ...

python -m nuitka ^
    --standalone ^
    --onefile ^
    --windows-console-mode=force ^
    --output-dir=%OUTPUT_DIR% ^
    --remove-output ^
    %AGENT_FILE%

if %errorlevel% neq 0 (
    echo Build failed.
    exit /b %errorlevel%
)

echo Build complete. Executable is in %OUTPUT_DIR%
