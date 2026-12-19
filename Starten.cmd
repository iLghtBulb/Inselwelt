@echo off
setlocal
cd /d "%~dp0"
if exist "%LocalAppData%\Python\pythoncore-3.14-64\python.exe" (
    "%LocalAppData%\Python\pythoncore-3.14-64\python.exe" -B spiel.py
) else (
    py -B spiel.py
)
if errorlevel 1 (
    echo.
    echo Inselwelt braucht Python ab 3.10, pygame-ce und NumPy.
    echo Mehr dazu steht in der Datei Liesmich.md.
    pause
)
