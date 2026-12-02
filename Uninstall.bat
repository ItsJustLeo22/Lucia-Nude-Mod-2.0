@echo off
setlocal
python "%~dp0lucia_patch.py" uninstall %*
echo.
pause
