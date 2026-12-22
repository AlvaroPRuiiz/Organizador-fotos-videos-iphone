@echo off
chcp 65001 >nul
echo ============================================
echo  Organizador de fotos - FASE 3: APLICAR
echo  Mueve archivos segun _informe\ordenes.csv
echo  (organizar a carpetas / descartes a
echo   _Cuarentena, nunca borra)
echo ============================================
set /p CONFIRMA="Escribe SI para aplicar de verdad: "
if not "%CONFIRMA%"=="SI" goto :fin
set /p CARPETA="Arrastra aqui la carpeta de trabajo y pulsa Enter: "
python "%~dp0aplicar.py" %CARPETA% --real
:fin
pause
