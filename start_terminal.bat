@echo off
cd /d "%~dp0"
where uv >nul 2>nul && (uv run jobbot) || (set PYTHONPATH=src& python -m jobbot)
pause
