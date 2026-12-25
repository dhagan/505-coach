@echo off
rem Double-click, or drop a folder of boat tracks on this file, to build that race's results page.
cd /d "%~dp0"
python -m coach.race --open %*
pause
