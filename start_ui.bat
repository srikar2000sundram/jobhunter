@echo off
cd /d "%~dp0"
where uv >nul 2>nul && (uv run jobbot-ui) || (set PYTHONPATH=src& python -m jobbot.interfaces.web.app)
pause
