@echo off
title One Prastha - AI Growth Suite
cd /d "%~dp0"
echo Starting One Prastha AI Growth Suite at http://127.0.0.1:8080 ...
start "" "http://127.0.0.1:8080"
.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8080 --reload
pause
