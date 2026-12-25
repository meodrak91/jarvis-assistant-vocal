@echo off
title Jarvis
rem Lanceur de l'assistant vocal. Se place dans le dossier du projet, puis
rem demarre jarvis14.py via uv. uv est cherche par chemin absolu pour
rem fonctionner aussi au demarrage de Windows, ou le PATH peut differer.
rem Aucun code n'est telecharge ici : voir recuperer_nouveautes.bat.
cd /d "%~dp0"
call "%~dp0scripts\trouver_uv.bat"
if not defined UV (
    echo [ERREUR] uv est introuvable : lance d'abord INSTALLER_JARVIS.bat.
    goto :fin
)
"%UV%" run python jarvis14.py
:fin
echo.
echo Jarvis s'est arrete. Vous pouvez fermer cette fenetre.
pause
