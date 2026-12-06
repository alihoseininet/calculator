@echo off
setlocal
pushd "%~dp0"
where py >nul 2>nul && call :launch py -3 && exit /b 0
where python >nul 2>nul && call :launch python && exit /b 0
for /d %%D in ("%ProgramFiles%\WindowsApps\OpenAI.CodexPrimaryRuntime.*") do (
    if exist "%%D\dependencies\python\python.exe" (
        call :launch "%%D\dependencies\python\python.exe" && exit /b 0
    )
)
echo Python 3.11 or newer with Tcl/Tk is required.
pause
exit /b 1

:launch
%* -B -c "import math, tkinter; assert hasattr(math, 'cbrt'); root = tkinter.Tk(); root.destroy()" 2>nul
if errorlevel 1 exit /b 1
%* -B calculator.py
exit /b %errorlevel%
