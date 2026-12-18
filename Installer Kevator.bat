@echo off
rem Installe (ou reinstalle) les ajouts Kevator dans l'app FM27 Vanilla Enhanced Skin, puis ouvre la fenetre Kevator.
rem A relancer apres chaque mise a jour de l'app du skin.
chcp 65001 >nul
setlocal
set "APP=%LOCALAPPDATA%\Programs\FM27 Vanilla Enhanced Skin"
if not exist "%APP%\outils\moteur_rust" (
  echo L'app FM27 Vanilla Enhanced Skin est introuvable ici :
  echo   %APP%
  echo.
  set /p "APP=Colle le chemin du dossier de l'app (celui qui contient Lancer - Launch.bat) : "
)
if not exist "%APP%\outils\moteur_rust" (
  echo.
  echo Dossier non reconnu. Installe d'abord l'app FM27 Vanilla Enhanced Skin, puis relance ce fichier.
  pause
  exit /b 1
)
if not exist "%APP%\outils\kevator" mkdir "%APP%\outils\kevator"
copy /Y "%~dp0fichiers\outils\kevator\*.py" "%APP%\outils\kevator\" >nul || goto erreur
copy /Y "%~dp0fichiers\Kevator.bat" "%APP%\Kevator.bat" >nul || goto erreur
echo Kevator est installe dans l'app du skin.
echo.
echo Dans la fenetre qui s'ouvre :
echo   - coche les ajouts voulus puis clique sur Appliquer ;
echo   - apres une mise a jour ou une « Installation de tout le skin » dans l'app,
echo     clique sur « Remettre apres une mise a jour ».
echo Football Manager doit etre ferme.
call "%APP%\Kevator.bat"
timeout /t 5 >nul
exit /b 0

:erreur
echo.
echo La copie a echoue (l'app est peut-etre ouverte ou le dossier protege).
pause
exit /b 1
