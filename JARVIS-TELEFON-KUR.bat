@echo off
chcp 65001 >nul
title JARVIS - Telefon baglantisi kurulumu
echo.
echo  ==============================================
echo    JARVIS  ^|  TELEFON / DISARIDAN BAGLANTI
echo  ==============================================
echo.
echo  Bu kurulum Tailscale ile bilgisayarina sadece SENIN cihazlarinin
echo  ulasabildigi ozel, sifreli bir baglanti acar. Internete acik port yok.
echo.
set "TS=%ProgramFiles%\Tailscale\tailscale.exe"
if exist "%TS%" goto have
echo  [1/4] Tailscale kuruluyor...
winget install -e --id Tailscale.Tailscale --accept-package-agreements --accept-source-agreements
if not exist "%TS%" (
  echo.
  echo  Tailscale kurulamadi. https://tailscale.com/download adresinden kurup bu dosyayi tekrar calistir.
  pause & exit /b 1
)
:have
echo  [2/4] Tailscale hesabina giris (tarayici acilirsa giris yap; telefonda da AYNI hesabi kullan)...
"%TS%" up
if errorlevel 1 (
  echo  Giris tamamlanmadi. Tailscale'e giris yapip bu dosyayi tekrar calistir.
  pause & exit /b 1
)
echo  [3/4] JARVIS Agent ozel aga aciliyor (HTTPS)...
"%TS%" serve --bg 8770
if errorlevel 1 (
  echo.
  echo  HTTPS henuz acik degil. Yukarida bir link varsa ac ve "Enable HTTPS" de,
  echo  ya da https://login.tailscale.com/admin/dns adresinde MagicDNS ve HTTPS Certificates'i ac.
  echo  Sonra bu dosyayi tekrar calistir.
  pause & exit /b 1
)
echo  [4/4] Adres aliniyor...
for /f "usebackq delims=" %%A in (`powershell -NoProfile -Command "$s=(& '%TS%' status --json | ConvertFrom-Json).Self.DNSName; $s.TrimEnd('.')"`) do set "DNS=%%A"
set "URL=https://%DNS%"
echo %URL%| clip
for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "(Get-Content -Raw \"$env:APPDATA\JARVIS\config.json\" | ConvertFrom-Json).token"`) do set "TOK=%%T"
echo.
echo  ==============================================
echo   HAZIR!  Uzak adresin (panoya kopyalandi):
echo.
echo      %URL%
echo.
echo   Eslesme kodu:  %TOK%
echo  ==============================================
echo.
echo  iPhone'da:
echo   1) App Store'dan Tailscale'i kur, bu bilgisayardaki AYNI hesapla giris yap, VPN'i ac.
echo   2) Safari'de https://duygusalbilal-cyber.github.io/J.A.R.V.I.S./ ac.
echo   3) Ayarlar ^> Telefon / uzak baglanti: adresi yaz, BU ADRESI KULLAN.
echo   4) Ayarlar ^> Bilgisayar kontrolu: eslesme kodunu yaz.
echo.
echo  Bilgisayar acik ve Agent calisiyor oldugu surece disaridan da konusabilirsin.
echo  Kapatmak icin:  "%TS%" serve --https=443 off
echo.
pause
