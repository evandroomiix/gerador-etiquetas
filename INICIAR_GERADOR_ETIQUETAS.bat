@echo off
title Gerador de Etiquetas Promocionais - Lojas Nordestina
cd /d "%~dp0"

echo =====================================================================
echo    GERADOR DE ETIQUETAS PROMOCIONAIS - LOJAS NORDESTINA (iCOMPANY)
echo =====================================================================
echo.
echo Iniciando aplicacao...
echo.

py -3.11 app.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Tentando com python padrao...
    python app.py
)

pause
