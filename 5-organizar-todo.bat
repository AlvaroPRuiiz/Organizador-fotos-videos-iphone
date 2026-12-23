@echo off
chcp 65001 >nul
echo ============================================
echo  Organizador de fotos - TODO EN UNO
echo  Analiza, genera la revision y la abre sola.
echo ============================================
set "PY=python"
if exist "%USERPROFILE%\miniconda3\python.exe" set "PY=%USERPROFILE%\miniconda3\python.exe"
if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
set /p CARPETA="Arrastra aqui la carpeta con la copia de tus fotos y pulsa Enter: "
%PY% "%~dp0organizar.py" %CARPETA%
pause
