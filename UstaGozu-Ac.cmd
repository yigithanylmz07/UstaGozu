@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto launch
where uv >nul 2>nul
if not errorlevel 1 (
    uv venv --python 3.11 .venv
    uv pip install --python .venv\Scripts\python.exe -r requirements.txt
    goto launch
)
python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto problem
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto problem
:launch
echo UstaGozu baslatiliyor... Bu pencereyi acik tutun.
.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.headless=false --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false
if not errorlevel 1 exit /b 0
:problem
echo Python 3.11 kurulumunu ve internet baglantinizi kontrol edin.
pause
exit /b 1
