@echo off
rem confconv launcher for Windows.
rem
rem   run.bat install                 - install dependencies
rem   run.bat test [pytest args]      - run tests
rem   run.bat examples                - translate examples\*.conf
rem   run.bat -i in.conf -o out.toml  - run the translator
setlocal

set "ROOT_DIR=%~dp0"
if exist "%ROOT_DIR%.venv\Scripts\python.exe" (
    set "PYTHON=%ROOT_DIR%.venv\Scripts\python.exe"
) else (
    set "PYTHON=python"
)
set "PYTHONPATH=%ROOT_DIR%src;%PYTHONPATH%"

if /i "%~1"=="install" goto install
if /i "%~1"=="test" goto test
if /i "%~1"=="examples" goto examples

"%PYTHON%" -m confconv %*
exit /b %ERRORLEVEL%

:install
"%PYTHON%" -m pip install -r "%ROOT_DIR%requirements.txt"
exit /b %ERRORLEVEL%

:test
shift
pushd "%ROOT_DIR%"
"%PYTHON%" -m pytest %1 %2 %3 %4 %5 %6 %7 %8 %9
set "CODE=%ERRORLEVEL%"
popd
exit /b %CODE%

:examples
for %%F in ("%ROOT_DIR%examples\*.conf") do (
    "%PYTHON%" -m confconv --input "%%~fF" --output "%%~dpnF.toml"
    if errorlevel 1 exit /b 1
    echo %%~fF -^> %%~dpnF.toml
)
exit /b 0
