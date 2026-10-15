@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py -3 -m duties_runtime.probe %*) || (python -m duties_runtime.probe %*)
if not defined CI pause
