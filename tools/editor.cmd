@echo off
cd /d "%~dp0.."
_tools\venv\Scripts\python.exe tools\editor.py
if errorlevel 1 pause
