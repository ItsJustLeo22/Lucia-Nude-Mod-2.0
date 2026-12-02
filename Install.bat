@echo off
setlocal
python "%~dp0lucia_patch.py" install %*
echo.
pause
