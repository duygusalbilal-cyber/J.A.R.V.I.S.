@echo off
chcp 65001 >nul
title JARVIS - Ollama kurulumu
echo JARVIS icin Ollama ayarlaniyor...
setx OLLAMA_ORIGINS "https://duygusalbilal-cyber.github.io" >nul
set OLLAMA_ORIGINS=https://duygusalbilal-cyber.github.io
taskkill /IM "ollama app.exe" /F >nul 2>&1
taskkill /IM ollama.exe /F >nul 2>&1
timeout /t 2 >nul
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe" (start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe") else (start "" ollama serve)
timeout /t 3 >nul
start "" "https://duygusalbilal-cyber.github.io/J.A.R.V.I.S./"
echo Tamam. JARVIS tarayicida aciliyor.
timeout /t 3 >nul
