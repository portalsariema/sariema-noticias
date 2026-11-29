@echo off
cd /d "%~dp0"
python -m pip install --quiet --user anthropic
for /f "delims=" %%p in ('where pythonw') do if not defined PW set "PW=%%p"
schtasks /Create /F /TN "Sariema - robo de noticias" /SC HOURLY /MO 3 /TR "\"%PW%\" \"%~dp0robo_diario.py\""
echo.
echo Robo ligado: roda a cada 3 horas, com o computador ligado, sem o Claude.
pause
