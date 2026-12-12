@echo off
chcp 65001 >nul
title JARVIS Agent Core kurulumu
echo.
echo  =========================================
echo     JARVIS AGENT CORE - KURULUM
echo  =========================================
echo.
set "AGDIR=%LOCALAPPDATA%\JARVIS\agent"
if not exist "%AGDIR%" mkdir "%AGDIR%"

echo [1/6] Python kontrol ediliyor...
set "PYEXE="
for /f "delims=" %%i in ('py -3 -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%i"
if not defined PYEXE for /f "delims=" %%i in ('python -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%i"
if not defined PYEXE (
  echo      Python yok, winget ile kuruluyor. Bu birkac dakika surebilir...
  winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PYEXE (
  echo.
  echo  HATA: Python kurulamadi. python.org adresinden Python 3.12 kurup bu dosyayi tekrar calistir.
  pause & exit /b 1
)
for %%d in ("%PYEXE%") do set "PYDIR=%%~dpd"
set "PYW=%PYDIR%pythonw.exe"
echo      Python: %PYEXE%

echo [2/6] Calisan eski Agent kapatiliyor...
powershell -NoProfile -Command "try{$c=Get-Content (Join-Path $env:APPDATA 'JARVIS\config.json') -Raw -ErrorAction Stop|ConvertFrom-Json;Invoke-RestMethod -Method Post -Uri ('http://localhost:'+$c.port+'/quit') -Headers @{'X-Jarvis-Token'=$c.token} -TimeoutSec 3|Out-Null;Start-Sleep 1}catch{}; Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'jarvis_agent\.py' -and $_.ProcessId -ne $PID } | %% { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; Start-Sleep 1"

echo [3/6] Agent indiriliyor...
del "%AGDIR%\jarvis_agent.py" 2>nul
curl.exe -fsSL -H "Accept: application/vnd.github.raw" "https://api.github.com/repos/duygusalbilal-cyber/J.A.R.V.I.S./contents/agent/jarvis_agent.py?ref=main" -o "%AGDIR%\jarvis_agent.py"
if not exist "%AGDIR%\jarvis_agent.py" curl.exe -fsSL "https://raw.githubusercontent.com/duygusalbilal-cyber/J.A.R.V.I.S./main/agent/jarvis_agent.py" -o "%AGDIR%\jarvis_agent.py"
findstr /c:"VERSION = " "%AGDIR%\jarvis_agent.py"
if not exist "%AGDIR%\jarvis_agent.py" (
  echo  HATA: Agent indirilemedi. Internet baglantini kontrol et.
  pause & exit /b 1
)

echo [4/6] Paketler yukleniyor (psutil, pillow, numpy, sounddevice)...
"%PYEXE%" -m pip install --upgrade --user --disable-pip-version-check -q psutil pillow numpy sounddevice
echo      "Hey JARVIS" paketi yukleniyor (openwakeword)...
"%PYEXE%" -m pip install --user --disable-pip-version-check -q openwakeword onnxruntime
if errorlevel 1 echo      Not: Hey JARVIS paketi kurulamadi. El saklatma ve diger ozellikler yine calisir.
echo      Klip makinesi icin ffmpeg kontrol ediliyor...
where ffmpeg >nul 2>nul
if errorlevel 1 if not exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe" winget install -e --id Gyan.FFmpeg --silent --accept-package-agreements --accept-source-agreements

echo [5/6] Bilgisayar acilinca otomatik baslatma ayarlaniyor...
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell;$s=$w.CreateShortcut([Environment]::GetFolderPath('Startup')+'\JARVIS Agent.lnk');$s.TargetPath=$env:PYW;$s.Arguments=[char]34+$env:AGDIR+'\jarvis_agent.py'+[char]34;$s.WorkingDirectory=$env:AGDIR;$s.Description='JARVIS Agent Core';$s.Save()"
setx OLLAMA_ORIGINS "https://duygusalbilal-cyber.github.io" >nul

echo [6/6] Agent baslatiliyor...
start "" "%PYW%" "%AGDIR%\jarvis_agent.py"
timeout /t 5 >nul
set "TOKEN="
for /f "usebackq delims=" %%t in (`powershell -NoProfile -Command "(Get-Content (Join-Path $env:APPDATA 'JARVIS\config.json') -Raw|ConvertFrom-Json).token"`) do set "TOKEN=%%t"
echo %TOKEN%| clip
echo.
echo  =========================================
echo     KURULUM TAMAM
echo.
echo     ESLESME KODU:  %TOKEN%
echo     (panoya kopyalandi)
echo.
echo     JARVIS ^> Ayarlar ^> Agent Core ^> Eslesme kodu
echo     kutusuna yapistir (Ctrl+V) ve AGENT'A BAGLAN'a bas.
echo.
echo     Acil durdurma: Ctrl+Alt+End
echo     Kaldirmak/durdurmak: JARVIS-AGENT-DURDUR.bat
echo  =========================================
echo.
pause
