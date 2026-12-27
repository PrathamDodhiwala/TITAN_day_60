@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% -c "import numpy,pandas,scipy" >nul 2>&1
if errorlevel 1 (
  echo Installing model dependencies...
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
%PY% app.py
pause
