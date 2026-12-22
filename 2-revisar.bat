@echo off
chcp 65001 >nul
echo ============================================
echo  Organizador de fotos - FASE 2: REVISAR
echo  Crea la interfaz visual verde/rojo en
echo  _informe\revision.html y la abre.
echo ============================================
set /p CARPETA="Arrastra aqui la carpeta de trabajo y pulsa Enter: "
python "%~dp0revisar.py" %CARPETA%
start "" %CARPETA%\_informe\revision.html
pause
