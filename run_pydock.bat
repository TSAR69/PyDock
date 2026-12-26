@echo off
setlocal

set PYTHON_EXE=python
where python >nul 2>&1
if errorlevel 1 (
    set PYTHON_EXE=py
)

echo Starting PyDock...
"%PYTHON_EXE%" -m src.main %*
