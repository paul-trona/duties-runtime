@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py -3 -m duties_runtime) || (python -m duties_runtime)
if not defined CI pause
