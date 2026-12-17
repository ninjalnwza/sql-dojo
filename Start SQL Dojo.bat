@echo off
title SQL Dojo
cd /d "%~dp0"
set "PY=C:\Program Files\Python312\python.exe"
if exist "%PY%" (
  "%PY%" app\server.py
) else (
  py -3 app\server.py
)
echo.
pause
