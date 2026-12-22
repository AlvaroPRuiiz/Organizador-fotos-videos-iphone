@echo off
chcp 65001 >nul
echo ============================================
echo  Organizador de fotos - FASE 3: SIMULACION
echo  Muestra lo que se moveria. No toca nada.
echo ============================================
set /p CARPETA="Arrastra aqui la carpeta de trabajo y pulsa Enter: "
python "%~dp0aplicar.py" %CARPETA%
pause
