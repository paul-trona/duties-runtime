@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py -3
%PY% --version >nul 2>nul || (echo Python 3 is needed. Install it from https://www.python.org/downloads/ and tick "Add Python to PATH". & (if not defined CI pause) & exit /b 1)
%PY% -c "import duties_runtime.duties as d; print('Duty packs found:', d.load_packs()['names'])"
where ollama >nul 2>nul && (echo Ollama found.) || (echo NOTE: Ollama not found. Get it from https://ollama.com/download then run: ollama pull llama3.2)
echo.
echo Installed. Double-click start.bat to start, then test.bat to run the tests.
if not defined CI pause
exit /b 0
