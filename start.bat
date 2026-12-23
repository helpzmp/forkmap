@echo off
cd /d "%~dp0"
py -3 forkmap.py %*
if errorlevel 1 python forkmap.py %*
