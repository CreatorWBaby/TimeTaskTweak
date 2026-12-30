; Installer für TimeTaskTweak - Coded by W-BABY
; Ablauf: Doppelklick -> Sprache wählen (Deutsch / English / Русский) -> Warnung akzeptieren
;         -> Installation -> Desktop-Icon (TTT). Deinstaller ist automatisch dabei.
#ifndef MyAppVersion
  #define MyAppVersion "6.8.5 beta"
#endif
#define MyAppName "TimeTaskTweak"
#define MyAppExeName "TimeTaskTweak.exe"
; Windows merkt sich Icons pro Dateipfad. Bei einem neuen Logo diesen Namen ändern (z. B. ttt-logo3.ico),
; damit jeder PC das neue Bild lädt statt des alten aus dem Icon-Cache.
#define MyAppIcon "ttt-logo2.ico"

[Setup]
AppId={{B3F1C2D4-7A55-4E0B-9C1E-5D2A8F6E1A11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=W-BABY
DefaultDirName={autopf}\{#MyAppName}
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
ShowLanguageDialog=yes
SetupIconFile=ttt.ico
UninstallDisplayIcon={app}\{#MyAppIcon}
UninstallDisplayName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=TimeTaskTweak_Installer
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes
; Explorer nach der Installation anweisen, alle Icons neu zu laden
ChangesAssociations=yes

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"; LicenseFile: "HAFTUNG_de.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "HAFTUNG_en.txt"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "HAFTUNG_ru.txt"

[Messages]
german.WizardLicense=WARNUNG - Haftungsausschluss
german.LicenseLabel=Bitte lies diese Warnung, bevor du fortfährst.
german.LicenseLabel3=Bitte lies den folgenden Haftungsausschluss. Du musst ihm zustimmen, um TimeTaskTweak zu installieren.
german.LicenseAccepted=Ich habe die Warnung gelesen und &akzeptiere sie
german.LicenseNotAccepted=Ich &lehne ab (Installation abbrechen)
english.WizardLicense=WARNING - Disclaimer
english.LicenseLabel=Please read this warning before you continue.
english.LicenseLabel3=Please read the following disclaimer. You must accept it to install TimeTaskTweak.
english.LicenseAccepted=I have read the warning and &accept it
english.LicenseNotAccepted=I &decline (cancel installation)
russian.WizardLicense=ПРЕДУПРЕЖДЕНИЕ - Отказ от ответственности
russian.LicenseLabel=Пожалуйста, прочитайте это предупреждение, прежде чем продолжить.
russian.LicenseLabel3=Пожалуйста, прочитайте следующий отказ от ответственности. Чтобы установить TimeTaskTweak, необходимо его принять.
russian.LicenseAccepted=Я прочитал(а) предупреждение и &принимаю его
russian.LicenseNotAccepted=Я &отказываюсь (отменить установку)

[CustomMessages]
german.AbTask=MSI Afterburner + RivaTuner einrichten (kostenlos; öffnet die offizielle MSI-Seite, führt durch die Installation und richtet den automatischen Start ein – nötig für FPS, Temperaturen und GPU-Werte)
english.AbTask=Set up MSI Afterburner + RivaTuner (free; opens the official MSI page, guides you through the installation and sets up the automatic start – needed for FPS, temperatures and GPU values)
russian.AbTask=Установить MSI Afterburner + RivaTuner (бесплатно; открывает официальную страницу MSI, проводит через установку и настраивает автозапуск – нужно для FPS, температур и данных GPU)
german.AutostartTask=TimeTaskTweak mit Windows starten (startet beim Anmelden im Hintergrund im Infobereich; jederzeit im Programm abschaltbar)
english.AutostartTask=Start TimeTaskTweak with Windows (starts in the background in the system tray when you sign in; can be turned off in the program at any time)
russian.AutostartTask=Запускать TimeTaskTweak вместе с Windows (запускается в фоне в области уведомлений при входе; можно отключить в программе в любой момент)
german.UninstallName=deinstallieren
english.UninstallName=uninstall
russian.UninstallName=удалить
german.RevertAsk=Sollen die mit TimeTaskTweak geänderten Windows-Einstellungen vor dem Entfernen zurückgesetzt werden?%n%nHinweis: Tweaks, die Administratorrechte brauchen, kann der Deinstaller nicht zurücksetzen. Schalte sie vorher im Programm aus.
english.RevertAsk=Should the Windows settings changed by TimeTaskTweak be reset before removal?%n%nNote: tweaks that need administrator rights cannot be reset by the uninstaller. Turn them off in the program first.
russian.RevertAsk=Сбросить настройки Windows, изменённые TimeTaskTweak, перед удалением?%n%nПримечание: твики, требующие прав администратора, деинсталлятор сбросить не может. Сначала выключите их в программе.

[Tasks]
Name: "abtools"; Description: "{cm:AbTask}"
; V6.8: Autostart (Standard: aus; bei Updates bleibt die Einstellung aus dem Programm erhalten)
Name: "autostart"; Description: "{cm:AutostartTask}"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "ttt.ico"; DestDir: "{app}"; DestName: "{#MyAppIcon}"; Flags: ignoreversion
; Alter Name bleibt für bereits angeheftete Verknüpfungen (Taskleiste/Start) erhalten
Source: "ttt.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppIcon}"
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppIcon}"
Name: "{autoprograms}\{#MyAppName} ({cm:UninstallName})"; Filename: "{uninstallexe}"; IconFilename: "{app}\{#MyAppIcon}"

[Registry]
; (Der Schlüssel mit allen Einstellungen wird nur bei einer echten Deinstallation gelöscht, siehe [Code])
; Gewählte Sprache -> das Programm startet in derselben Sprache
Root: HKCU; Subkey: "Software\TimeTaskTweak"; ValueType: string; ValueName: "Language"; ValueData: "{language}"
; Autostart (nur wenn angehakt). Entfernt wird er beim Deinstallieren im [Code], außer bei einem Update.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "TimeTaskTweak"; ValueData: """{app}\{#MyAppExeName}"" --autostart"; Tasks: autostart

[Run]
; Icon-Cache von Windows auffrischen, damit überall das aktuelle Logo erscheint
Filename: "{sys}\ie4uinit.exe"; Parameters: "-show"; Flags: runhidden skipifdoesntexist
; Afterburner/RivaTuner: geführte Installation von der MSI-Seite + Start-Aufgaben (eine Windows-Abfrage für Adminrechte)
Filename: "{app}\{#MyAppExeName}"; Parameters: "--setup-tools"; Verb: "runas"; Flags: shellexec waituntilterminated skipifsilent; Tasks: abtools
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
; Nach einem Update aus dem Programm (/RELAUNCH=1) startet die neue Version automatisch wieder
Filename: "{app}\{#MyAppExeName}"; Flags: nowait runasoriginaluser; Check: RelaunchRequested

[Code]
// Alte Versionen (bis 6.8.3) vererben beim Update die PyInstaller-Variablen der laufenden EXE an den
// Installer. Ohne Bereinigung sucht die neu gestartete EXE ihre python312.dll im gelöschten Temp-Ordner
// der alten Instanz. Der Schalter gilt für alles, was dieser Installer startet.
function SetEnvironmentVariable(lpName, lpValue: String): BOOL;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';

function InitializeSetup: Boolean;
begin
  SetEnvironmentVariable('PYINSTALLER_RESET_ENVIRONMENT', '1');
  Result := True;
end;

function RelaunchRequested: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;

const
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
  RunApprovedKey = 'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run';
  UninstKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{B3F1C2D4-7A55-4E0B-9C1E-5D2A8F6E1A11}_is1';

  AppKey = 'Software\TimeTaskTweak';

var
  SavedNames, SavedValues: TArrayOfString;

// Alle Einstellungen des Programms merken. Die Deinstaller bis 6.8.4 löschen den ganzen Schlüssel auch bei
// einem Update; dadurch gingen Ingame-Overlay, Design, Hotkeys usw. jedes Mal verloren.
procedure SaveSettings;
var
  i: Integer;
begin
  if not RegGetValueNames(HKCU, AppKey, SavedNames) then
    SetArrayLength(SavedNames, 0);
  SetArrayLength(SavedValues, GetArrayLength(SavedNames));
  for i := 0 to GetArrayLength(SavedNames) - 1 do
    if not RegQueryStringValue(HKCU, AppKey, SavedNames[i], SavedValues[i]) then
      SavedNames[i] := '';
end;

// Nur fehlende Werte zurückschreiben (z. B. bleibt die im Installer gewählte Sprache erhalten)
procedure RestoreSettings;
var
  i: Integer;
begin
  for i := 0 to GetArrayLength(SavedNames) - 1 do
    if (SavedNames[i] <> '') and not RegValueExists(HKCU, AppKey, SavedNames[i]) then
      RegWriteStringValue(HKCU, AppKey, SavedNames[i], SavedValues[i]);
end;

// Uninstall-Befehl einer bereits installierten Version suchen (Benutzer- oder Systeminstallation)
function GetOldUninstaller(var Cmd: String): Boolean;
begin
  Cmd := '';
  if not RegQueryStringValue(HKCU, UninstKey, 'UninstallString', Cmd) then
    RegQueryStringValue(HKLM, UninstKey, 'UninstallString', Cmd);
  Cmd := RemoveQuotes(Cmd);
  Result := (Cmd <> '') and FileExists(Cmd);
end;

// Vor der Installation: vorhandene Version (älter, neuer oder gleich) zuerst deinstallieren
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Cmd: String;
  rc: Integer;
begin
  Result := '';
  if GetOldUninstaller(Cmd) then
  begin
    Exec('taskkill', '/IM {#MyAppExeName} /F /T', '', SW_HIDE, ewWaitUntilTerminated, rc);
    SaveSettings;
    Exec(Cmd, '/VERYSILENT /NORESTART /KEEPTWEAKS=1', '', SW_HIDE, ewWaitUntilTerminated, rc);
    RestoreSettings;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  // Noch einmal prüfen, falls der alte Deinstaller erst nach PrepareToInstall fertig wurde
  if CurStep = ssPostInstall then
    RestoreSettings;
  // Autostart gewählt: eine frühere Deaktivierung im Task-Manager aufheben
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('autostart') then
    RegDeleteValue(HKCU, RunApprovedKey, 'TimeTaskTweak');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  rc: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    // Beim automatischen Deinstallieren durch einen neuen Installer bleiben Tweaks und Sicherung erhalten
    if (ExpandConstant('{param:KEEPTWEAKS|0}') <> '1') and
       (MsgBox(CustomMessage('RevertAsk'), mbConfirmation, MB_YESNO) = IDYES) then
    begin
      Exec(ExpandConstant('{app}\{#MyAppExeName}'), '--revert-all', '', SW_HIDE, ewWaitUntilTerminated, rc);
      DelTree(ExpandConstant('{userappdata}\TimeTaskTweak'), True, True, True);
    end;
    Exec('taskkill', '/IM {#MyAppExeName} /F /T', '', SW_HIDE, ewWaitUntilTerminated, rc);
    // Einstellungen und Autostart-Eintrag nur bei einer echten Deinstallation entfernen, nicht bei einem Update
    if ExpandConstant('{param:KEEPTWEAKS|0}') <> '1' then
    begin
      RegDeleteKeyIncludingSubkeys(HKCU, AppKey);
      RegDeleteValue(HKCU, RunKey, 'TimeTaskTweak');
      RegDeleteValue(HKCU, RunApprovedKey, 'TimeTaskTweak');
    end;
  end;
end;
