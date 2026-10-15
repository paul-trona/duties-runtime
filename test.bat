@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py -3
%PY% -m duties_runtime.probe %*
set RC=%ERRORLEVEL%
if not defined CI pause
exit /b %RC%
