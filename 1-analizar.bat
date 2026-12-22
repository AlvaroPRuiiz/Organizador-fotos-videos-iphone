@echo off
chcp 65001 >nul
echo ============================================
echo  Organizador de fotos - FASE 1: ANALIZAR
echo  Solo lee. No mueve ni borra nada.
echo ============================================
set /p CARPETA="Arrastra aqui la carpeta con la copia de tus fotos y pulsa Enter: "
python "%~dp0analizar.py" %CARPETA%
pause
