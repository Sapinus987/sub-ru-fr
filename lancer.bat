@echo off
cd /d C:\twitch-stt
call env\Scripts\activate.bat
start /b pythonw subtitles.py