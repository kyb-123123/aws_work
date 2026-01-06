@echo off
title WORKLOG Server

:start
echo [%date% %time%] Starting server...
python -m uvicorn main:app --host 0.0.0.0 --port 8000

echo [%date% %time%] Server crashed. Restarting in 3 seconds...
timeout /t 3 /nobreak
goto start
