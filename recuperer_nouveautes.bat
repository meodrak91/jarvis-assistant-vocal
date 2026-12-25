@echo off
setlocal EnableExtensions
title Nouveautes de Jarvis
rem Recupere, seulement quand on le demande, les nouveautes du projet d'origine.
rem Montre d'abord la liste des changements et ne fusionne rien sans accord.
rem Rien n'est envoye sur GitHub. En cas de conflit, tout est remis comme avant.
rem Pour les bibliotheques Python, voir mettre_a_jour_jarvis.bat.
cd /d "%~dp0"
set "SOURCE=https://github.com/sosoj92/jarvis-assistant-vocal.git"

where git >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Git est introuvable.
    goto :echec
)

rem Une fusion par-dessus un travail non enregistre serait difficile a annuler.
git diff --quiet HEAD --
if errorlevel 1 (
    echo [ERREUR] Des modifications ne sont pas encore enregistrees dans Git.
    echo Enregistre-les avec un commit, puis relance ce fichier.
    goto :echec
)

echo Recherche des nouveautes...
git fetch --no-tags "%SOURCE%" main
if errorlevel 1 (
    echo [ERREUR] Projet d'origine injoignable. Verifie ta connexion Internet.
    goto :echec
)

set "NB="
for /f %%n in ('git rev-list --count HEAD..FETCH_HEAD') do set "NB=%%n"
if not defined NB goto :echec
if "%NB%"=="0" (
    echo Rien de nouveau : Jarvis est deja a jour.
    goto :fin
)

echo.
echo %NB% changement(s) disponible(s) :
git --no-pager log --oneline HEAD..FETCH_HEAD
echo.
choice /C ON /N /M "Les ajouter a ton Jarvis ? [O]ui/[N]on : "
if errorlevel 2 (
    echo Rien n'a ete modifie.
    goto :fin
)
if errorlevel 1 goto :fusion
goto :echec

:fusion
git merge --no-edit FETCH_HEAD
if errorlevel 1 (
    git merge --abort 2>nul
    echo.
    echo [ERREUR] Fusion impossible : voir le message ci-dessus.
    echo Ta version a ete remise comme avant.
    goto :echec
)
echo.
echo Nouveautes ajoutees. Relance Jarvis pour les utiliser.

:fin
echo.
pause
exit /b 0

:echec
echo.
pause
exit /b 1
