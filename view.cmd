@echo off
rem Double-click to browse the coach pages and evidence on this computer.
cd /d "%~dp0"
python -m coach.viewer --open
if errorlevel 1 pause
