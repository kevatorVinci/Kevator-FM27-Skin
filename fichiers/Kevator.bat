@echo off
rem Ajouts de Kevator au skin : fenetre avec une case a cocher par option (outils\kevator\kevator_app.py).
chcp 65001 >nul
cd /d "%~dp0outils"
set "PYTHONPATH=%~dp0outils\moteur_rust"
set "PYW="
where pyw >nul 2>nul && set "PYW=pyw -3"
if not defined PYW where pythonw >nul 2>nul && set "PYW=pythonw"
if not defined PYW (
  echo Python est introuvable sur ce PC.
  pause
  exit /b 1
)
start "" %PYW% "%~dp0outils\kevator\kevator_app.py"
