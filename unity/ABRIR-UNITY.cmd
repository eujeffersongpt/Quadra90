@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "VERSION="
for /f "tokens=2" %%V in ('findstr /B /C:"m_EditorVersion:" "ProjectSettings\ProjectVersion.txt"') do set "VERSION=%%V"
if not defined VERSION (
  echo ProjectVersion.txt ausente ou invalido.
  popd
  exit /b 2
)
set "EDITOR=%ProgramFiles%\Unity\Hub\Editor\%VERSION%\Editor\Unity.exe"
if not "%~1"=="" set "EDITOR=%~1"
if not exist "%EDITOR%" (
  echo Unity %VERSION% nao encontrado. Instale pelo Unity Hub com Android Build Support.
  echo Se estiver em outra pasta, passe o caminho completo de Unity.exe como argumento.
  popd
  exit /b 3
)
for %%I in ("%EDITOR%") do set "EDITOR_DIR=%%~dpI"
if not exist "%EDITOR_DIR%Data\PlaybackEngines\AndroidPlayer\" (
  echo Android Build Support nao encontrado nesse editor.
  popd
  exit /b 4
)
if not exist "NativeEvidence\" mkdir "NativeEvidence"
echo Abrindo projeto para Android. O editor deve estar previamente licenciado.
echo Depois de preparar URP, Input System e cena, use Quadra 90 ^> Android ^> 4 - Smoke and export diagnostic APK.
start "" "%EDITOR%" -projectPath "%CD%" -buildTarget Android -logFile "%CD%\NativeEvidence\Editor.log"
popd
