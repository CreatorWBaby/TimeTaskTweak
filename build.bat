@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo === TimeTaskTweak: EXE + Installer bauen ===
echo Arbeitsordner: %CD%
echo.

echo %CD% | findstr /i /c:".zip" >nul
if not errorlevel 1 goto ZIPFEHLER

set "MISS="
for %%F in (requirements.txt time_task_tweak.pyw ttt.ico installer.iss HAFTUNG_de.txt HAFTUNG_en.txt HAFTUNG_ru.txt LICENSE) do if not exist "%%F" (echo FEHLT: %%F & set "MISS=1")
if defined MISS goto DATEIFEHLER

set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  where python >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY goto PYFEHLER
echo Python: %PY%

echo.
echo [1/3] Pakete installieren ...
%PY% -m pip install --upgrade -r requirements.txt pyinstaller
if errorlevel 1 goto PIPFEHLER

echo.
echo [2/3] TimeTaskTweak.exe bauen ...
%PY% -m PyInstaller --noconfirm --onefile --noconsole --name TimeTaskTweak --icon ttt.ico time_task_tweak.pyw
if errorlevel 1 goto EXEFEHLER
if not exist "dist\TimeTaskTweak.exe" goto EXEFEHLER
echo OK: dist\TimeTaskTweak.exe ist fertig.

echo.
echo [3/3] Installer bauen ...
set "ISCC="
for /d %%D in ("%ProgramFiles(x86)%\Inno Setup*" "%ProgramFiles%\Inno Setup*" "%LOCALAPPDATA%\Programs\Inno Setup*") do if exist "%%~D\ISCC.exe" set "ISCC=%%~D\ISCC.exe"
if not defined ISCC goto INNOFEHLER
echo Inno Setup gefunden: %ISCC%
"%ISCC%" installer.iss
if errorlevel 1 goto ISSFEHLER
if not exist "installer_output\TimeTaskTweak_Installer.exe" goto ISSFEHLER

echo.
echo ================================================
echo FERTIG - Dein Installer liegt hier:
echo %CD%\installer_output\TimeTaskTweak_Installer.exe
echo ================================================
explorer "%CD%\installer_output"
pause
exit /b 0

:DATEIFEHLER
echo.
echo FEHLER: Im Ordner %CD% fehlen die oben genannten Dateien.
echo Du hast vermutlich nur build.bat kopiert. Entpacke das komplette ZIP (Rechtsklick, "Alle extrahieren")
echo und starte build.bat in dem entpackten Ordner TimeTaskTweak-GitHub, in dem auch time_task_tweak.pyw liegt.
pause
exit /b 1

:ZIPFEHLER
echo FEHLER: build.bat wird noch aus dem ZIP gestartet.
echo Rechtsklick auf das ZIP, "Alle extrahieren", dann build.bat im entpackten Ordner starten.
pause
exit /b 1

:PYFEHLER
echo FEHLER: Python wurde nicht gefunden.
echo Bitte Python 3.12 von python.org installieren und "Add python.exe to PATH" anhaken.
pause
exit /b 1

:PIPFEHLER
echo FEHLER: Die Python-Pakete konnten nicht installiert werden. Internetverbindung pruefen.
pause
exit /b 1

:EXEFEHLER
echo FEHLER: TimeTaskTweak.exe konnte nicht gebaut werden. Fehlermeldung oben lesen.
echo Haeufige Ursache: Virenscanner blockiert PyInstaller, oder der Ordner liegt in OneDrive.
pause
exit /b 1

:INNOFEHLER
echo FEHLER: Inno Setup wurde nicht gefunden ^(gesucht in Program Files und LocalAppData^). Die EXE ist trotzdem fertig: dist\TimeTaskTweak.exe
echo Bitte Inno Setup von https://jrsoftware.org/isdl.php installieren und build.bat erneut starten.
pause
exit /b 1

:ISSFEHLER
echo FEHLER: Der Installer konnte nicht erstellt werden.
echo Lies die Fehlerzeile direkt oberhalb dieser Meldung (z. B. "Source file not found" oder "Unknown language").
pause
exit /b 1
