@echo off
chcp 65001 >nul
title JARVIS - Uygulamasiz telefon baglantisi
echo.
echo  ======================================================
echo    JARVIS  ^|  TELEFONA UYGULAMA KURMADAN BAGLANTI
echo  ======================================================
echo.
echo  DIKKAT: Bu ayar JARVIS adresini internete acar. Adresi bilen herkes
echo  sayfaya ulasabilir; bilgisayarini koruyan sey 20 haneli yeni eslesme
echo  kodudur. 15 farkli yanlis kod denenirse Agent 5 dakika kilitlenir.
echo  Kapatmak icin bu pencerenin en sonundaki komutu kullan.
echo.
choice /c EH /m "  Devam edilsin mi (E = evet, H = hayir)"
if errorlevel 2 exit /b
set "TS=%ProgramFiles%\Tailscale\tailscale.exe"
if not exist "%TS%" (
  echo  Once JARVIS-TELEFON-KUR.bat ile Tailscale'i kur.
  pause & exit /b 1
)
echo.
echo  [1/3] Yeni, uzun eslesme kodu olusturuluyor...
for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "$a='ABCDEFGHJKLMNPQRSTUVWXYZ23456789'.ToCharArray(); $r=[Security.Cryptography.RandomNumberGenerator]::Create(); $b=New-Object byte[] 20; $r.GetBytes($b); -join ($b | %% { $a[$_ %% $a.Length] })"`) do set "TOK=%%T"
powershell -NoProfile -Command "$p=Join-Path $env:APPDATA 'JARVIS\config.json'; $c=Get-Content -Raw $p | ConvertFrom-Json; try{Invoke-RestMethod -Method Post -Uri ('http://localhost:'+$c.port+'/quit') -Headers @{'X-Jarvis-Token'=$c.token} -TimeoutSec 3 | Out-Null}catch{}; Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'jarvis_agent\.py' -and $_.ProcessId -ne $PID } | %% { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; $c.token='%TOK%'; [IO.File]::WriteAllText($p, ($c | ConvertTo-Json -Depth 6))"
timeout /t 2 /nobreak >nul
start "" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS Agent.lnk"
echo  [2/3] Adres internete aciliyor (Funnel)...
echo        "Funnel is not enabled" yazarsa cikan linki ac, Enable de, bu pencereye don.
"%TS%" funnel --bg 8770
if errorlevel 1 (
  echo.
  echo  Funnel acilamadi. Yukaridaki linkten Funnel'i etkinlestirip bu dosyayi tekrar calistir.
  pause & exit /b 1
)
echo  [3/3] Adres aliniyor...
for /f "usebackq delims=" %%A in (`powershell -NoProfile -Command "$s=(& '%TS%' status --json | ConvertFrom-Json).Self.DNSName; $s.TrimEnd('.')"`) do set "DNS=%%A"
echo %TOK%| clip
echo.
echo  ======================================================
echo   HAZIR!  Telefonda uygulama gerekmez.
echo.
echo     Adres:          https://%DNS%
echo     Eslesme kodu:   %TOK%    (panoya kopyalandi)
echo  ======================================================
echo.
echo  1) iPhone'da Safari: https://duygusalbilal-cyber.github.io/J.A.R.V.I.S./
echo     Ayarlar ^> Telefon / uzak baglanti: adresi yaz, BU ADRESI KULLAN
echo     Ayarlar ^> Agent Core ^> Eslesme kodu: yeni kodu yaz
echo  2) BILGISAYARDAKI JARVIS'te de Eslesme kodu kutusuna bu YENI kodu yaz
echo     (eski kod artik calismaz).
echo.
echo  Internete acikligi kapatmak icin:  "%TS%" funnel --https=443 off
echo.
pause
