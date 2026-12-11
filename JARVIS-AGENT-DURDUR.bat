@echo off
chcp 65001 >nul
title JARVIS Agent Core durdur
powershell -NoProfile -Command "try{$c=Get-Content (Join-Path $env:APPDATA 'JARVIS\config.json') -Raw|ConvertFrom-Json;Invoke-RestMethod -Method Post -Uri ('http://localhost:'+$c.port+'/quit') -Headers @{'X-Jarvis-Token'=$c.token} -TimeoutSec 3|Out-Null;Write-Host 'JARVIS Agent durduruldu.'}catch{Write-Host 'Agent zaten calismiyor.'}"
echo.
set /p CEVAP=Bilgisayar acilinca otomatik baslamasini da kaldirayim mi? (E/H): 
if /i "%CEVAP%"=="E" (
  del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS Agent.lnk" 2>nul
  echo Otomatik baslatma kaldirildi.
)
pause
