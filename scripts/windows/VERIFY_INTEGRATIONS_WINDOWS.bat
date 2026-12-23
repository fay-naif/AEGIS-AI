@echo off
cd /d "%~dp0..\.."
python scripts\verify_integrations.py --neural --groq
pause
