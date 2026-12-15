# TimeTaskTweak 6.8.1 beta

Kleines Always-on-top-Overlay für Windows, das **Maus-**, **Tastatur-** und **GPU-Latenz** anzeigt – plus Tweaks, mit denen man die Latenz direkt im Programm senken (und wieder zurücksetzen) kann.

**Coded by W-BABY**

## Installation

1. Auf der Seite **Releases** die Datei `TimeTaskTweak_Installer.exe` herunterladen.
2. Doppelklick, **Sprache wählen (Deutsch / English / Русский)**, den Haftungsausschluss lesen und akzeptieren – dann installiert sich das Programm und legt ein **TTT-Icon auf dem Desktop** an.
3. Entfernen: Windows-Einstellungen › Apps, oder Start-Menü › „TimeTaskTweak deinstallieren“. Auf Wunsch setzt der Deinstaller vorher die Tweaks zurück.
   (Alternativ gibt es dort auch die portable `TimeTaskTweak.exe`.)

Windows SmartScreen oder dein Virenscanner können bei neuen, unsignierten Programmen warnen. Das passiert häufig bei mit PyInstaller gebauten Programmen. Der komplette Quellcode liegt in `time_task_tweak.pyw`, du kannst ihn selbst prüfen und selbst bauen.

## Funktionen

- Willkommensbildschirm mit Windows-Benutzernamen
- Overlay mit Maus (ms/Hz), Tastatur (ms/Hz) und GPU (Name, Bildzeit, FPS)
- Internet-Latenz (Ping, Ø, Jitter, Verlust) für eine **ausgewählte Anwendung**, für das Internet allgemein oder für ein eigenes Ziel
- Start-Animation mit sanftem Übergang ins Programmfenster
- **Updates über GitHub**: sucht beim Start nach neuen Versionen, zeigt die Patch Notes und installiert auf Wunsch direkt
- **MSI Afterburner** (Schalter unter Tweaks › MSI Afterburner): läuft Afterburner, zeigt das Overlay zusätzlich GPU-Temperatur, -Auslastung, Takt, VRAM, Lüfter, Power, FPS und CPU-Werte (nur lesend; welche Werte es gibt, legst du in Afterburner unter Einstellungen › Überwachung fest). Über ⚙ lässt sich Afterburner mit TimeTaskTweak starten und bei jedem Start ein Afterburner-Profil (1–5) laden
- **Setting Locker** (Tweaks › 🔒 Setting Locker): Grafik-Einstellungen und Tastenbelegung für Fortnite, CS2, VALORANT und Warzone als Profile speichern und schnell wechseln. Profile liegen unter Dokumente\TimeTaskTweak\Setting Locker und bleiben auch nach einer Deinstallation erhalten.
- **Setting Locker** unterstützt außerdem Apex Legends, Overwatch 2 und Rainbow Six Siege; Profile lassen sich als Datei exportieren und importieren
- **Spielmodus** (Tweaks › Spielmodus, ⚙ für die Liste): senkt während eines Spiels die Priorität von Hintergrundprogrammen und setzt sie danach automatisch zurück
- **Latenz-Verlauf** (📈): Maus, Tastatur und Ping der letzten 5–60 Minuten als Diagramm, mit CSV-Export
- **Tweaks sichern/wiederherstellen** (💾 / ↺): alle Schalterstellungen in einer Datei unter Dokumente\TimeTaskTweak\Tweak-Backups
- **Ingame-Overlay** (⚙ › Ingame-Overlay): beim Spielstart wird das große Fenster ausgeblendet und ein kleines Overlay in einer Ecke eingeblendet (Standard oder Erweitert), ein/aus mit Strg+Umschalt+F9. Kein Eingriff ins Spiel; bei exklusivem Vollbild nicht sichtbar (dann randloses Fenster nutzen)
- **FPS und 1%-Lows** (aus RivaTuner/MSI Afterburner) mit Warnung bei Einbrüchen, **Temperatur-Warnung** für GPU/CPU
- **Hotkeys** für Fenster, Ingame-Overlay, Spielmodus und Setting-Locker-Profile
- **Werkzeuge** (🧰): Latenz-Verlauf, Netzwerk-Check (Ping/Verlust/Jitter zu Spiele-Rechenzentren), Sensitivity-Umrechner
- **Gaming-Einstellungen mit einem Klick** inkl. Rückgängig, **Overlay-Design** (Position, Größe, Farben, Werte), Profile als **Text-Code teilen**
- Läuft im Hintergrund mit Symbol im Infobereich; ✕ blendet das Overlay nur aus
- **Mit Windows starten** (⚙ Einstellungen › Allgemein oder Rechtsklick aufs Symbol im Infobereich): TimeTaskTweak startet beim Anmelden automatisch im Hintergrund. Der Installer bietet das als Häkchen an (Standard: aus)
- **Tweaks** (Knopf „Tweaks ▾“): jeder Tweak ist ein eigener Schalter – **rot = aus, grün = an** – mit Sicherung der Originalwerte; beim **Darüberfahren mit der Maus** erklärt ein Hover-Text genau, was der Schalter ändert und was „aus“ bewirkt; „Alle an“ / „Alle aus“ für alles auf einmal:
  - Mausbeschleunigung aus, schnellste Tastaturwiederholung, Spielmodus an, Game-DVR aus
  - Energieplan „Höchstleistung“, USB-Energiesparen aus
  - Timer-Auflösung 0,5 ms über einen unsichtbaren Hintergrundprozess (wie das Tool TimerResolution)
  - DirectX-Flip-Modell für Fensterspiele
  - Mit Administratorrechten: HAGS, Multimedia-Scheduler, hochauflösender System-Timer
  - Optional: NVIDIA-Einstellungen (Energieverwaltung, Low Latency) – **experimentell**
  - Optional: Boot-Wartezeit und Timer-Tick per bcdedit (Wirkung je nach PC umstritten)

## Sprachen

Deutsch, English und Русский. Der Installer fragt die Sprache ab; das Programm startet danach in dieser Sprache. Zum Testen: `TimeTaskTweak.exe --lang ru` (oder `en`, `de`).

## Hinweise

- Die Tweaks ändern Windows-Einstellungen. Nutzung auf eigene Verantwortung (siehe Lizenz). „Zurücksetzen“ stellt die gesicherten Originalwerte wieder her; die NVIDIA-Werte gehen zurück auf den Treiber-Standard.
- Der **Maus**-Wert ist der Abstand zwischen Bewegungsberichten (≈ Polling-Intervall), der **Tastatur**-Wert der Abstand zwischen Tastenereignissen beim Tippen. Der **GPU**-Wert stammt aus einer kleinen Testszene, nicht aus einem Spiel.
- Der NVIDIA-Teil nutzt nicht offiziell dokumentierte Treibereinstellungen. Bitte in der NVIDIA-Systemsteuerung prüfen, ob die Werte gesetzt wurden.

## Selbst bauen

```bat
build.bat
```

Erzeugt `dist\TimeTaskTweak.exe` und – falls [Inno Setup 6](https://jrsoftware.org/isdl.php) installiert ist – `installer_output\TimeTaskTweak_Installer.exe`.

Beim Pushen eines Tags wie `v6.5` baut GitHub Actions beides automatisch und legt es als Release ab.

## Lizenz

MIT – siehe [LICENSE](LICENSE). © 2026 W-BABY
