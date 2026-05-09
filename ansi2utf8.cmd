@echo off
setlocal

for /d %%D in ("%LocalAppData%\Programs\Python\Python*") do (
    if exist "%%~fD\python.exe" (
        "%%~fD\python.exe" "%~dp0convert.py" %*
        exit /b %ERRORLEVEL%
    )
)

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py -3 "%~dp0convert.py" %*
    exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python "%~dp0convert.py" %*
    exit /b %ERRORLEVEL%
)

echo Python was not found. Add Python to PATH, or install Python from https://www.python.org/downloads/
exit /b 9009
