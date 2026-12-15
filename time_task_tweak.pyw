# -*- coding: utf-8 -*-
"""
TimeTaskTweak  (V1 Messung + V2 Latenz-Optimierung)
Coded by W-BABY

- Willkommensbildschirm mit Windows-Benutzernamen
- Always-on-top-Overlay: Maus-, Tastatur- und GPU-Messung
- V2: Latenz-Tweaks direkt im Programm (mit Zurücksetzen)

Benötigt: Windows 10/11, Python 3.10+, PySide6   (pip install pyside6)
Start:    Doppelklick auf die .pyw  (oder:  pythonw time_task_tweak.pyw)
"""
import sys
import os
import re
import json
import time
import uuid
import html
import socket
import struct
import ipaddress
import ctypes
import getpass
import tempfile
import threading
import subprocess
import statistics
import winreg
import hashlib
import urllib.request
import urllib.error
import urllib.parse
import ctypes.wintypes as wt
from collections import deque, Counter
import bisect

FROZEN = getattr(sys, "frozen", False)
APP_VERSION = "6.8.1"
APP_BETA = True         # Testversionen: True -> Anzeige "V6.7 beta"; für das Release auf False
VERSION_LABEL = APP_VERSION + (" beta" if APP_BETA else "")
AUTHOR = "W-BABY"
CREATE_NO_WINDOW = 0x08000000
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TimeTaskTweak")
BACKUP_FILE = os.path.join(APP_DIR, "backup.json")


# ---------------------------------------------------------------------------
# Sprache: Deutsch / English / Русский
# Der Installer schreibt die Wahl in die Registry; sonst gilt die Windows-Sprache.
# Zum Testen:  TimeTaskTweak.exe --lang ru
# ---------------------------------------------------------------------------
def _detect_lang():
    try:
        for i, a in enumerate(sys.argv):
            if a == "--lang" and i + 1 < len(sys.argv) and sys.argv[i + 1][:2].lower() in ("de", "en", "ru"):
                return sys.argv[i + 1][:2].lower()
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
                v = str(winreg.QueryValueEx(k, "Language")[0]).lower()
            for code, name in (("de", "german"), ("en", "english"), ("ru", "russian")):
                if v in (code, name):
                    return code
        except OSError:
            pass
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {0x07: "de", 0x19: "ru"}.get(primary, "en")
    except Exception:
        return "de"


LANG = _detect_lang()

TR = {
    # Gruppen
    "Maus & Tastatur": ("Mouse & Keyboard", "Мышь и клавиатура"),
    "Windows & Gaming": ("Windows & Gaming", "Windows и игры"),
    "msconfig / Boot (Admin)": ("msconfig / Boot (admin)", "msconfig / загрузка (админ)"),
    "System-Scheduler (Admin)": ("System scheduler (admin)", "Системный планировщик (админ)"),
    "NVIDIA-Systemsteuerung": ("NVIDIA Control Panel", "Панель управления NVIDIA"),
    # Tweaks
    "Mausbeschleunigung aus": ("Mouse acceleration off", "Ускорение мыши выключено"),
    "Zeigerbeschleunigung aus: 1:1-Mausbewegung": ("Pointer acceleration off: 1:1 mouse movement", "Ускорение указателя выключено: движение 1:1"),
    "Schnelle Tastenwiederholung": ("Fast key repeat", "Быстрый повтор клавиш"),
    "Kürzeste Verzögerung, höchste Wiederholrate": ("Shortest delay, highest repeat rate", "Минимальная задержка, максимальная скорость повтора"),
    "Einrast-/Filtertasten-Popups aus": ("Sticky/Filter keys popups off", "Окна залипания/фильтрации клавиш выключены"),
    "Kein Popup mehr bei 5× Shift oder Shift gedrückt halten": ("No popup when pressing Shift 5× or holding Shift", "Нет окна при 5× Shift или удержании Shift"),
    "Windows-Spielmodus an": ("Windows Game Mode on", "Игровой режим Windows включён"),
    "Spiele bekommen Vorrang vor Hintergrundaufgaben": ("Games get priority over background tasks", "У игр приоритет над фоновыми задачами"),
    "Game-DVR / Hintergrundaufnahme aus": ("Game DVR / background recording off", "Game DVR / фоновая запись выключены"),
    "Keine Hintergrundaufnahme der Xbox Game Bar": ("No background recording by Xbox Game Bar", "Без фоновой записи Xbox Game Bar"),
    "Energieplan Höchstleistung": ("High Performance power plan", "Схема питания «Высокая производительность»"),
    "Kein Takt-Drosseln durch Windows": ("No clock throttling by Windows", "Windows не снижает частоты"),
    "USB-Energiesparen aus": ("USB power saving off", "Энергосбережение USB выключено"),
    "Maus/Tastatur gehen nie in den USB-Ruhezustand": ("Mouse/keyboard never enter USB suspend", "Мышь и клавиатура не засыпают по USB"),
    "DirectX Flip-Modell (Fensterspiele)": ("DirectX flip model (windowed games)", "Flip-модель DirectX (оконные игры)"),
    "Weniger Latenz in Fenster-/Borderless-Spielen": ("Lower latency in windowed/borderless games", "Меньше задержка в оконных играх и играх без рамки"),
    "Timer-Auflösung 0,5 ms (TimerResolution, versteckt)": ("Timer resolution 0.5 ms (TimerResolution, hidden)", "Разрешение таймера 0,5 мс (TimerResolution, скрыто)"),
    "Unsichtbarer Hintergrundprozess, läuft auch nach Schließen des Fensters weiter": ("Invisible background process, keeps running after the window is closed", "Невидимый фоновый процесс, работает и после закрытия окна"),
    "Menüs & Fenster ohne Verzögerung": ("Menus & windows without delay", "Меню и окна без задержки"),
    "Menü-Verzögerung 0 ms, Fenster-Animation aus (nach Neuanmeldung)": ("Menu delay 0 ms, window animation off (after sign-in)", "Задержка меню 0 мс, анимация окон выкл. (после повторного входа)"),
    "Boot-Wartezeit 3 s": ("Boot timeout 3 s", "Время ожидания загрузки 3 с"),
    "Wie msconfig › Boot › Timeout": ("Like msconfig › Boot › Timeout", "Как в msconfig › Загрузка › Время ожидания"),
    "Dynamischer Timer-Tick aus": ("Dynamic timer tick off", "Динамический тик таймера выключен"),
    "bcdedit disabledynamictick – Wirkung je nach PC umstritten": ("bcdedit disabledynamictick – effect varies by PC, disputed", "bcdedit disabledynamictick – эффект зависит от ПК, спорный"),
    "GPU-Hardwareplanung (HAGS)": ("GPU hardware scheduling (HAGS)", "Аппаратное планирование GPU (HAGS)"),
    "Hardware-accelerated GPU Scheduling an": ("Hardware-accelerated GPU Scheduling on", "Hardware-accelerated GPU Scheduling включено"),
    "Multimedia-Scheduler für Spiele": ("Multimedia scheduler for games", "Мультимедийный планировщик для игр"),
    "Systemreaktion 0, keine Netzwerk-Drosselung, Spiele-Priorität hoch": ("System responsiveness 0, no network throttling, high game priority", "Отзывчивость системы 0, без сетевого ограничения, высокий приоритет игр"),
    "Hochauflösender System-Timer": ("High-resolution system timer", "Высокоточный системный таймер"),
    "Timer-Auflösung 0,5 ms (GlobalTimerResolutionRequests)": ("Timer resolution 0.5 ms (GlobalTimerResolutionRequests)", "Разрешение таймера 0,5 мс (GlobalTimerResolutionRequests)"),
    "Maximale Leistung bevorzugen": ("Prefer maximum performance", "Предпочитать максимальную производительность"),
    "3D-Einstellungen › Energieverwaltung (nur Änderungen aus diesem Programm werden angezeigt)": ("3D settings › Power management (only changes made by this program are shown)", "Параметры 3D › Управление электропитанием (показываются только изменения из этой программы)"),
    "Modus für niedrige Latenz: Ein": ("Low latency mode: On", "Режим низкой задержки: вкл."),
    "3D-Einstellungen › Low Latency Mode (nur Änderungen aus diesem Programm werden angezeigt)": ("3D settings › Low Latency Mode (only changes made by this program are shown)", "Параметры 3D › Low Latency Mode (показываются только изменения из этой программы)"),
    # Meldungen
    "Unbekannte GPU": ("Unknown GPU", "Неизвестный GPU"),
    "GPU wird erkannt …": ("Detecting GPU …", "Определение GPU …"),
    "Admin nötig": ("Admin required", "Нужен админ"),
    "keine NVIDIA": ("no NVIDIA", "нет NVIDIA"),
    "unbekannt": ("unknown", "неизвестно"),
    "unbekannter Fehler": ("unknown error", "неизвестная ошибка"),
    "Höchstleistung auf diesem PC nicht verfügbar": ("High Performance is not available on this PC", "«Высокая производительность» недоступна на этом ПК"),
    "Energieplan nicht umschaltbar": ("Power plan cannot be switched", "Не удаётся переключить схему питания"),
    "USB-Einstellung nicht änderbar": ("USB setting cannot be changed", "Не удаётся изменить настройку USB"),
    "bcdedit fehlgeschlagen": ("bcdedit failed", "bcdedit завершился с ошибкой"),
    "Hintergrundprozess konnte nicht starten": ("Background process could not start", "Фоновый процесс не запустился"),
    "System-Timer jetzt %.2f ms": ("System timer now %.2f ms", "Системный таймер сейчас %.2f мс"),
    "Ziel eingeben": ("Enter a target", "Введите адрес"),
    "Host nicht gefunden": ("Host not found", "Хост не найден"),
    "keine aktive Verbindung": ("no active connection", "нет активного соединения"),
    "Fehler: %s": ("Error: %s", "Ошибка: %s"),
    "Fehler": ("Error", "Ошибка"),
    "Herzlich Willkommen, %s": ("Welcome, %s", "Добро пожаловать, %s"),
    # Oberfläche
    "Maus:": ("Mouse:", "Мышь:"),
    "Tastatur:": ("Keyboard:", "Клавиатура:"),
    "Internet:": ("Internet:", "Интернет:"),
    "Internet": ("Internet", "Интернет"),
    "bewege die Maus …": ("move the mouse …", "двигайте мышь …"),
    "(Tippabstand · für Takt: 2 Tasten zugleich)": ("(typing gap · for polling: press 2 keys at once)", "(интервал набора · для частоты: 2 клавиши сразу)"),
    "tippe etwas …": ("type something …", "печатайте …"),
    "misst …": ("measuring …", "измерение …"),
    " · zuletzt": (" · last value", " · последнее"),
    "(%.0f FPS · Display)": ("(%.0f FPS · display)", "(%.0f FPS · дисплей)"),
    "Timeout": ("Timeout", "Таймаут"),
    "AN": ("ON", "ВКЛ"),
    "AUS": ("OFF", "ВЫКЛ"),
    "an": ("on", "вкл."),
    "aus": ("off", "выкл."),
    "Neu messen": ("Measure again", "Измерить заново"),
    "Alle an": ("All on", "Все вкл."),
    "Alle aus": ("All off", "Все выкл."),
    "msconfig öffnen": ("Open msconfig", "Открыть msconfig"),
    "Mit Windows starten": ("Start with Windows", "Запускать вместе с Windows"),
    "Allgemein": ("General", "Общие"),
    "Ist der Autostart an, startet TimeTaskTweak beim Anmelden ohne Intro im Hintergrund (Symbol im Infobereich, Doppelklick öffnet das Fenster). Die Änderung gilt sofort. Keine Administratorrechte nötig.":
        ("When autostart is on, TimeTaskTweak starts in the background without the intro when you sign in (tray icon, double-click opens the window). The change applies immediately. No administrator rights needed.",
         "Если автозапуск включён, TimeTaskTweak при входе запускается в фоне без заставки (значок в области уведомлений, двойной щелчок открывает окно). Изменение применяется сразу. Права администратора не нужны."),
    "Mit Windows starten: AN": ("Start with Windows: ON", "Запуск с Windows: ВКЛ"),
    "Mit Windows starten: AUS": ("Start with Windows: OFF", "Запуск с Windows: ВЫКЛ"),
    "TimeTaskTweak beim Windows-Start automatisch im Hintergrund (Infobereich) starten.":
        ("Start TimeTaskTweak automatically in the background (system tray) when Windows starts.",
         "Автоматически запускать TimeTaskTweak в фоне (область уведомлений) при старте Windows."),
    "Autostart ist an: TimeTaskTweak startet mit Windows im Hintergrund.":
        ("Autostart is on: TimeTaskTweak starts with Windows in the background.",
         "Автозапуск включён: TimeTaskTweak запускается вместе с Windows в фоне."),
    "Autostart ist aus: TimeTaskTweak startet nicht mehr mit Windows.":
        ("Autostart is off: TimeTaskTweak no longer starts with Windows.",
         "Автозапуск выключен: TimeTaskTweak больше не запускается вместе с Windows."),
    "Autostart konnte nicht geändert werden: Zugriff verweigert. Ein Sicherheitsprogramm oder eine Richtlinie blockiert den Autostart-Eintrag.":
        ("Autostart could not be changed: access denied. A security program or a policy is blocking the autostart entry.",
         "Не удалось изменить автозапуск: доступ запрещён. Запись автозапуска блокирует защитная программа или политика."),
    "Autostart konnte nicht geändert werden: %s": ("Autostart could not be changed: %s", "Не удалось изменить автозапуск: %s"),
    "Autostart konnte nicht geändert werden: Windows hat die Änderung nicht übernommen.":
        ("Autostart could not be changed: Windows did not apply the change.",
         "Не удалось изменить автозапуск: Windows не применила изменение."),
    "Autostart-Programme": ("Startup programs", "Автозагрузка"),
    "Als Administrator neu starten (für Admin-Tweaks)": ("Restart as administrator (for admin tweaks)", "Запуск от имени администратора"),
    "Maus bewegen bzw. tippen, damit gemessen wird.": ("Move the mouse or type to take measurements.", "Двигайте мышь или печатайте, чтобы шло измерение."),
    "Host oder IP eingeben, Enter drücken": ("Enter host or IP, press Enter", "Введите хост или IP и нажмите Enter"),
    "Internet allgemein (1.1.1.1)": ("Internet in general (1.1.1.1)", "Интернет в целом (1.1.1.1)"),
    "Eigenes Ziel …": ("Custom target …", "Свой адрес …"),
    "%s  ·  keine Verbindung": ("%s  ·  no connection", "%s  ·  нет соединения"),
    "(Ø %.1f · Jitter %.1f · Verlust %d %%)": ("(avg %.1f · jitter %.1f · loss %d %%)", "(сред. %.1f · джиттер %.1f · потери %d %%)"),
    "⟲ = wirkt erst nach Neustart/Neuanmeldung": ("⟲ = takes effect after restart/sign-in", "⟲ = вступает в силу после перезагрузки/повторного входа"),
    "  (Neustart nötig)": ("  (restart required)", "  (нужна перезагрузка)"),
    "Schaltet alle verfügbaren Tweaks ein (außer den umstrittenen).": ("Turns on all available tweaks (except the disputed ones).", "Включает все доступные твики (кроме спорных)."),
    "Schaltet alle aktiven Tweaks aus und stellt die Originalwerte wieder her.": ("Turns off all active tweaks and restores the original values.", "Выключает все активные твики и восстанавливает исходные значения."),
    "Zeit zwischen Maus-Bewegungsberichten (Median) ≈ Polling-Intervall.": ("Time between mouse movement reports (median) ≈ polling interval.", "Время между отчётами о движении мыши (медиана) ≈ интервал опроса."),
    "Zeit zwischen aufeinanderfolgenden Tastenereignissen (Median).\nDas ist der Tastenabstand beim Tippen, kein Hardware-Polling.": ("Time between consecutive key events (median).\nThis is the spacing between keystrokes while typing, not hardware polling.", "Время между последовательными событиями клавиш (медиана).\nЭто интервал между нажатиями при наборе, а не опрос оборудования."),
    "Ping zum Server der gewählten Anwendung (ICMP, sonst TCP-Verbindungsaufbau).\nICMP-Werte haben 1-ms-Auflösung.": ("Ping to the server of the selected application (ICMP, otherwise TCP connection time).\nICMP values have 1 ms resolution.", "Пинг до сервера выбранного приложения (ICMP, иначе время установки TCP-соединения).\nЗначения ICMP имеют точность 1 мс."),
    "Zeigt Anwendungen mit aktiver TCP-Verbindung (Browser, Launcher, Chat …).\nReine UDP-Spiele erscheinen nicht – nutze dafür „Eigenes Ziel“ mit der Server-IP.": ("Shows applications with an active TCP connection (browser, launcher, chat …).\nUDP-only games do not appear – use “Custom target” with the server IP instead.", "Показаны приложения с активным TCP-соединением (браузер, лаунчер, чат …).\nИгры только с UDP здесь не видны – используйте «Свой адрес» с IP сервера."),
    "Tweaks  –  <span style='color:#2ecc71'>grün = an</span>, <span style='color:#e5484d'>rot = aus</span>": ("Tweaks  –  <span style='color:#2ecc71'>green = on</span>, <span style='color:#e5484d'>red = off</span>", "Твики  –  <span style='color:#2ecc71'>зелёный = вкл.</span>, <span style='color:#e5484d'>красный = выкл.</span>"),
}


# Ausführliche Erklärungen für die Hover-Tooltips der Tweak-Schalter: (Deutsch, English, Русский)
DETAILS = {
    "mouse_accel": {
        "what": ("Schaltet die Windows-Zeigerbeschleunigung („Zeigerbeschleunigung verbessern“) ab. Der Zeiger bewegt sich dann bei gleicher Mausbewegung immer gleich weit – unabhängig von der Geschwindigkeit. Zielen wird gleichmäßiger und reproduzierbar.",
                 "Turns off Windows pointer acceleration (“Enhance pointer precision”). The pointer then always moves the same distance for the same mouse movement, regardless of speed. Aiming becomes more consistent and repeatable.",
                 "Отключает ускорение указателя Windows («Повышенная точность установки указателя»). Указатель всегда смещается на одно и то же расстояние при одинаковом движении мыши, независимо от скорости. Прицеливание становится стабильнее и предсказуемее."),
        "tech": ("Registry HKCU\\Control Panel\\Mouse: MouseSpeed=0, MouseThreshold1=0, MouseThreshold2=0. Wird sofort übernommen (SystemParametersInfo).",
                 "Registry HKCU\\Control Panel\\Mouse: MouseSpeed=0, MouseThreshold1=0, MouseThreshold2=0. Applied immediately (SystemParametersInfo).",
                 "Реестр HKCU\\Control Panel\\Mouse: MouseSpeed=0, MouseThreshold1=0, MouseThreshold2=0. Применяется сразу (SystemParametersInfo)."),
        "off": ("Stellt die gesicherten Originalwerte wieder her (Windows-Standard: 1 / 6 / 10).",
                "Restores the saved original values (Windows default: 1 / 6 / 10).",
                "Восстанавливает сохранённые исходные значения (по умолчанию в Windows: 1 / 6 / 10)."),
    },
    "afterburner": {
        "what": ("Zeigt im Overlay eine zusätzliche Zeile mit den Werten aus MSI Afterburner: GPU-Temperatur, Auslastung, Kerntakt, VRAM, Lüfter, Power, FPS und CPU. Afterburner muss dafür laufen. Welche Werte es gibt, legst du in Afterburner unter Einstellungen › Überwachung fest.",
                 "Adds a line to the overlay with values from MSI Afterburner: GPU temperature, usage, core clock, VRAM, fan, power, FPS and CPU. Afterburner must be running. Choose which values exist in Afterburner under Settings › Monitoring.",
                 "Добавляет в оверлей строку со значениями из MSI Afterburner: температура, загрузка и частота GPU, видеопамять, вентилятор, мощность, FPS и CPU. Afterburner должен быть запущен. Какие значения доступны, задаётся в Afterburner: Настройки › Мониторинг."),
        "tech": ("Liest nur den gemeinsamen Speicher „MAHMSharedMemory“ von Afterburner. Es wird nichts an Afterburner, Takt oder Lüfter verändert. Einstellung: HKCU\\Software\\TimeTaskTweak: ShowAfterburner=1.",
                 "Only reads Afterburner's shared memory “MAHMSharedMemory”. Nothing in Afterburner, clocks or fans is changed. Setting: HKCU\\Software\\TimeTaskTweak: ShowAfterburner=1.",
                 "Только читает общую память Afterburner «MAHMSharedMemory». В Afterburner, частотах и вентиляторах ничего не меняется. Настройка: HKCU\\Software\\TimeTaskTweak: ShowAfterburner=1."),
        "off": ("Blendet die Afterburner-Zeile im Overlay wieder aus.",
                "Hides the Afterburner line in the overlay again.",
                "Снова скрывает строку Afterburner в оверлее."),
    },
    "kb_repeat": {
        "what": ("Verkürzt die Wartezeit, bis sich eine gedrückt gehaltene Taste wiederholt, und stellt die Wiederholgeschwindigkeit auf das Maximum. Das ändert nicht die Hardware-Latenz der Tastatur, sondern nur das Wiederholverhalten.",
                 "Shortens the delay before a held-down key starts repeating and sets the repeat rate to the maximum. This does not change the keyboard's hardware latency, only its repeat behavior.",
                 "Сокращает задержку перед повтором удерживаемой клавиши и устанавливает максимальную скорость повтора. Это не меняет аппаратную задержку клавиатуры, а только поведение повтора."),
        "tech": ("Registry HKCU\\Control Panel\\Keyboard: KeyboardDelay=0 (kürzeste Verzögerung), KeyboardSpeed=31 (schnellste Rate). Sofort aktiv.",
                 "Registry HKCU\\Control Panel\\Keyboard: KeyboardDelay=0 (shortest delay), KeyboardSpeed=31 (fastest rate). Active immediately.",
                 "Реестр HKCU\\Control Panel\\Keyboard: KeyboardDelay=0 (минимальная задержка), KeyboardSpeed=31 (максимальная скорость). Действует сразу."),
        "off": ("Stellt die gesicherten Originalwerte wieder her (Standard: Verzögerung 1, Rate 31).",
                "Restores the saved original values (default: delay 1, rate 31).",
                "Восстанавливает сохранённые значения (по умолчанию: задержка 1, скорость 31)."),
    },
    "kb_popups": {
        "what": ("Verhindert, dass Windows beim fünfmaligen Drücken von Shift (Einrasttasten) oder beim langen Halten von Shift (Filtertasten) ein Fenster einblendet. Solche Popups können ein laufendes Spiel unterbrechen oder minimieren.",
                 "Prevents Windows from showing a dialog when you press Shift five times (Sticky Keys) or hold Shift for a long time (Filter Keys). Such popups can interrupt or minimize a running game.",
                 "Не позволяет Windows показывать окно при пятикратном нажатии Shift (залипание клавиш) или долгом удержании Shift (фильтрация ввода). Такие окна могут прервать или свернуть запущенную игру."),
        "tech": ("Registry HKCU\\Control Panel\\Accessibility\\StickyKeys: Flags=506 und …\\Keyboard Response: Flags=122 (Tastenkürzel deaktiviert).",
                 "Registry HKCU\\Control Panel\\Accessibility\\StickyKeys: Flags=506 and …\\Keyboard Response: Flags=122 (hotkeys disabled).",
                 "Реестр HKCU\\Control Panel\\Accessibility\\StickyKeys: Flags=506 и …\\Keyboard Response: Flags=122 (горячие клавиши отключены)."),
        "off": ("Stellt die gesicherten Originalwerte wieder her (Standard: 510 / 126).",
                "Restores the saved original values (default: 510 / 126).",
                "Восстанавливает сохранённые значения (по умолчанию: 510 / 126)."),
    },
    "game_mode": {
        "what": ("Aktiviert den Windows-Spielmodus. Windows gibt dem laufenden Spiel Vorrang und verhindert zum Beispiel, dass Windows-Update oder Treiberinstallationen währenddessen Ressourcen beanspruchen.",
                 "Turns on Windows Game Mode. Windows gives the running game priority and, for example, keeps Windows Update or driver installations from using resources while you play.",
                 "Включает игровой режим Windows. Windows отдаёт приоритет запущенной игре и, например, не даёт Центру обновления или установке драйверов занимать ресурсы во время игры."),
        "tech": ("Registry HKCU\\Software\\Microsoft\\GameBar: AutoGameModeEnabled=1 und AllowAutoGameMode=1. Auf Windows 11 ist der Spielmodus meist schon standardmäßig an – dann ändert sich spürbar nichts.",
                 "Registry HKCU\\Software\\Microsoft\\GameBar: AutoGameModeEnabled=1 and AllowAutoGameMode=1. On Windows 11 Game Mode is usually already on by default, so you may notice no change.",
                 "Реестр HKCU\\Software\\Microsoft\\GameBar: AutoGameModeEnabled=1 и AllowAutoGameMode=1. В Windows 11 игровой режим обычно уже включён по умолчанию, поэтому изменений можно не заметить."),
        "off": ("Entfernt den Wert bzw. stellt den gesicherten Originalwert wieder her.",
                "Removes the value or restores the saved original value.",
                "Удаляет значение или восстанавливает сохранённое исходное."),
    },
    "game_dvr": {
        "what": ("Schaltet die Hintergrundaufnahme der Xbox Game Bar (Game DVR) aus. Diese Aufnahme kann im Hintergrund CPU, GPU und Festplatte belasten und Ruckler verursachen.",
                 "Turns off background recording of the Xbox Game Bar (Game DVR). This recording can load the CPU, GPU and disk in the background and cause stutter.",
                 "Отключает фоновую запись Xbox Game Bar (Game DVR). Эта запись может нагружать процессор, видеокарту и диск в фоне и вызывать подтормаживания."),
        "tech": ("Registry HKCU\\System\\GameConfigStore: GameDVR_Enabled=0 und HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR: AppCaptureEnabled=0.",
                 "Registry HKCU\\System\\GameConfigStore: GameDVR_Enabled=0 and HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR: AppCaptureEnabled=0.",
                 "Реестр HKCU\\System\\GameConfigStore: GameDVR_Enabled=0 и HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR: AppCaptureEnabled=0."),
        "off": ("Entfernt die Werte bzw. stellt die gesicherten Originalwerte wieder her (Aufnahme wieder möglich).",
                "Removes the values or restores the saved originals (recording is possible again).",
                "Удаляет значения или восстанавливает исходные (запись снова возможна)."),
    },
    "power": {
        "what": ("Wechselt den Windows-Energieplan auf „Höchstleistung“. Der Prozessor taktet weniger herunter und reagiert schneller. Dafür steigen Stromverbrauch und Wärme – bei Laptops sinkt die Akkulaufzeit.",
                 "Switches the Windows power plan to “High performance”. The processor throttles down less and responds faster. In return, power consumption and heat increase – on laptops, battery life drops.",
                 "Переключает схему питания Windows на «Высокая производительность». Процессор реже снижает частоту и быстрее реагирует. Взамен растут энергопотребление и нагрев – у ноутбуков сокращается время работы от батареи."),
        "tech": ("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c. Gibt es den Plan nicht, wird er per powercfg /duplicatescheme angelegt.",
                 "powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c. If the plan does not exist, it is created with powercfg /duplicatescheme.",
                 "powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c. Если такой схемы нет, она создаётся командой powercfg /duplicatescheme."),
        "off": ("Aktiviert wieder den vorherigen Energieplan (falls unbekannt: „Ausbalanciert“).",
                "Re-activates the previous power plan (if unknown: “Balanced”).",
                "Снова включает прежнюю схему питания (если она неизвестна: «Сбалансированная»)."),
    },
    "usb": {
        "what": ("Verhindert, dass Windows USB-Geräte wie Maus, Tastatur oder Headset zum Stromsparen in den Ruhezustand schickt. So entfallen mögliche Aufwach-Verzögerungen und Aussetzer.",
                 "Stops Windows from putting USB devices such as mouse, keyboard or headset into a sleep state to save power. This avoids possible wake-up delays and dropouts.",
                 "Не позволяет Windows отправлять USB-устройства (мышь, клавиатуру, гарнитуру) в спящий режим ради экономии энергии. Так исключаются возможные задержки пробуждения и пропадания."),
        "tech": ("powercfg /setacvalueindex und /setdcvalueindex SCHEME_CURRENT 2a737441-… 48e6b7a6-… 0 (USB selective suspend deaktiviert) für den aktiven Energieplan.",
                 "powercfg /setacvalueindex and /setdcvalueindex SCHEME_CURRENT 2a737441-… 48e6b7a6-… 0 (USB selective suspend disabled) for the active power plan.",
                 "powercfg /setacvalueindex и /setdcvalueindex SCHEME_CURRENT 2a737441-… 48e6b7a6-… 0 (USB selective suspend отключён) для активной схемы питания."),
        "off": ("Setzt den Wert wieder auf 1 (Windows-Standard: aktiviert).",
                "Sets the value back to 1 (Windows default: enabled).",
                "Возвращает значение 1 (по умолчанию в Windows: включено)."),
    },
    "dx_flip": {
        "what": ("Lässt Windows Fenster- und Borderless-Spiele (DirectX 10/11) im modernen Flip-Modell darstellen. Das kann in solchen Spielen die Eingabeverzögerung senken und Tearing verringern.",
                 "Lets Windows present windowed and borderless games (DirectX 10/11) using the modern flip model. In such games this can reduce input delay and tearing.",
                 "Заставляет Windows выводить оконные игры и игры без рамки (DirectX 10/11) через современную flip-модель. В таких играх это может снизить задержку ввода и разрывы кадров."),
        "tech": ("Registry HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences, Wert DirectXUserGlobalSettings: SwapEffectUpgradeEnable=1; (vorhandene Einträge bleiben erhalten).",
                 "Registry HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences, value DirectXUserGlobalSettings: SwapEffectUpgradeEnable=1; (existing entries are kept).",
                 "Реестр HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences, значение DirectXUserGlobalSettings: SwapEffectUpgradeEnable=1; (существующие записи сохраняются)."),
        "off": ("Stellt den gesicherten Originalwert wieder her bzw. entfernt nur diesen Eintrag.",
                "Restores the saved original value or removes only this entry.",
                "Восстанавливает сохранённое исходное значение или удаляет только эту запись."),
    },
    "timer_hidden": {
        "what": ("Startet einen unsichtbaren Hintergrundprozess (ohne Fenster), der die Windows-Timer-Auflösung auf den besten Wert deines PCs setzt – meist 0,5 ms statt 15,6 ms. Das kann Zeitgenauigkeit und Frame-Pacing verbessern. Der Stromverbrauch steigt leicht.",
                 "Starts an invisible background process (no window) that sets the Windows timer resolution to the best value your PC supports – usually 0.5 ms instead of 15.6 ms. This can improve timing accuracy and frame pacing. Power consumption rises slightly.",
                 "Запускает невидимый фоновый процесс (без окна), который устанавливает для таймера Windows лучшее значение, поддерживаемое вашим ПК, – обычно 0,5 мс вместо 15,6 мс. Это может улучшить точность времени и равномерность кадров. Энергопотребление немного растёт."),
        "tech": ("Der Prozess „TimeTaskTweak.exe --timer-res“ ruft NtSetTimerResolution auf und läuft weiter, auch wenn das Fenster geschlossen wird. Ab Windows 11 wird die Anforderung je nach Situation unter Umständen nicht beachtet – dann hilft zusätzlich „Hochauflösender System-Timer“.",
                 "The process “TimeTaskTweak.exe --timer-res” calls NtSetTimerResolution and keeps running even if the window is closed. On Windows 11 the request may be ignored in some situations – in that case “High-resolution system timer” helps in addition.",
                 "Процесс «TimeTaskTweak.exe --timer-res» вызывает NtSetTimerResolution и продолжает работать, даже если окно закрыто. В Windows 11 запрос в некоторых ситуациях может игнорироваться – тогда дополнительно помогает «Высокоточный системный таймер»."),
        "off": ("Beendet den Hintergrundprozess; die Timer-Auflösung fällt auf den Standard zurück.",
                "Ends the background process; the timer resolution falls back to the default.",
                "Завершает фоновый процесс; разрешение таймера возвращается к значению по умолчанию."),
    },
    "ui_snappy": {
        "what": ("Menüs öffnen sich ohne künstliche Wartezeit, und Fenster werden ohne Animation minimiert bzw. maximiert. Die Oberfläche wirkt flotter; die Spieleleistung wird dadurch nicht direkt beeinflusst.",
                 "Menus open without the artificial delay and windows minimize/maximize without animation. The interface feels snappier; game performance is not directly affected.",
                 "Меню открываются без искусственной задержки, а окна сворачиваются и разворачиваются без анимации. Интерфейс работает отзывчивее; на производительность игр это напрямую не влияет."),
        "tech": ("Registry HKCU\\Control Panel\\Desktop: MenuShowDelay=0 und …\\WindowMetrics: MinAnimate=0. Wirkt erst nach Ab- und Anmeldung.",
                 "Registry HKCU\\Control Panel\\Desktop: MenuShowDelay=0 and …\\WindowMetrics: MinAnimate=0. Takes effect after signing out and in again.",
                 "Реестр HKCU\\Control Panel\\Desktop: MenuShowDelay=0 и …\\WindowMetrics: MinAnimate=0. Вступает в силу после выхода из системы и повторного входа."),
        "off": ("Stellt die gesicherten Originalwerte wieder her (Standard: 400 ms / Animation an).",
                "Restores the saved original values (default: 400 ms / animation on).",
                "Восстанавливает сохранённые значения (по умолчанию: 400 мс / анимация включена)."),
    },
    "boot_timeout": {
        "what": ("Verkürzt die Wartezeit im Windows-Bootmenü auf 3 Sekunden – dasselbe wie msconfig › Boot › Timeout. Spürbar ist das nur, wenn das Bootmenü angezeigt wird (z. B. bei mehreren Betriebssystemen).",
                 "Shortens the wait time in the Windows boot menu to 3 seconds – the same as msconfig › Boot › Timeout. You only notice it if the boot menu is shown (e.g. with several operating systems).",
                 "Сокращает время ожидания в меню загрузки Windows до 3 секунд – то же самое, что msconfig › Загрузка › Время ожидания. Заметно только если меню загрузки показывается (например, при нескольких операционных системах)."),
        "tech": ("bcdedit /timeout 3 (Administrator nötig).",
                 "bcdedit /timeout 3 (administrator required).",
                 "bcdedit /timeout 3 (нужны права администратора)."),
        "off": ("Setzt die ursprüngliche Wartezeit wieder (Standard: 30 Sekunden).",
                "Restores the original wait time (default: 30 seconds).",
                "Восстанавливает прежнее время ожидания (по умолчанию: 30 секунд)."),
    },
    "dyntick": {
        "what": ("Schaltet den dynamischen Timer-Tick des Windows-Kernels ab. Der Kernel tickt dann gleichmäßig statt Strom zu sparen, was Timer-Schwankungen verringern kann. Die Wirkung ist je nach PC umstritten: Manche merken Verbesserungen, bei anderen wird es schlechter oder der Verbrauch steigt.",
                 "Turns off the dynamic timer tick of the Windows kernel. The kernel then ticks evenly instead of saving power, which can reduce timer jitter. The effect is disputed and depends on the PC: some notice improvements, on others it gets worse or power use rises.",
                 "Отключает динамический тик таймера ядра Windows. Ядро тикает равномерно вместо экономии энергии, что может уменьшить разброс таймера. Эффект спорный и зависит от ПК: у одних заметно улучшение, у других становится хуже или растёт энергопотребление."),
        "tech": ("bcdedit /set disabledynamictick yes (Administrator und Neustart nötig).",
                 "bcdedit /set disabledynamictick yes (administrator and restart required).",
                 "bcdedit /set disabledynamictick yes (нужны права администратора и перезагрузка)."),
        "off": ("Stellt den ursprünglichen Wert wieder her bzw. löscht den Eintrag (bcdedit /deletevalue).",
                "Restores the original value or deletes the entry (bcdedit /deletevalue).",
                "Восстанавливает исходное значение или удаляет запись (bcdedit /deletevalue)."),
    },
    "hags": {
        "what": ("Aktiviert die hardwarebeschleunigte GPU-Planung: Die Grafikkarte verwaltet ihre Aufgabenwarteschlange selbst, statt dass die CPU das übernimmt. Je nach Spiel und GPU kann das die Latenz senken oder nichts ändern; Probleme sind selten.",
                 "Turns on hardware-accelerated GPU scheduling: the graphics card manages its own task queue instead of the CPU doing it. Depending on game and GPU this can lower latency or change nothing; problems are rare.",
                 "Включает аппаратное планирование GPU: видеокарта сама управляет своей очередью задач вместо процессора. В зависимости от игры и видеокарты это может снизить задержку или ничего не изменить; проблемы возникают редко."),
        "tech": ("Registry HKLM\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers: HwSchMode=2 (Administrator und Neustart nötig; der Grafiktreiber muss es unterstützen).",
                 "Registry HKLM\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers: HwSchMode=2 (administrator and restart required; the graphics driver must support it).",
                 "Реестр HKLM\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers: HwSchMode=2 (нужны права администратора и перезагрузка; драйвер видеокарты должен это поддерживать)."),
        "off": ("Stellt den gesicherten Originalwert wieder her bzw. entfernt den Eintrag.",
                "Restores the saved original value or removes the entry.",
                "Восстанавливает сохранённое исходное значение или удаляет запись."),
    },
    "mmcss": {
        "what": ("Gibt Spielen im Windows-Multimedia-Scheduler mehr Priorität: Die Systemreaktion für Hintergrundaufgaben wird auf 0 % gesenkt, die Netzwerk-Drosselung abgeschaltet und die Aufgabe „Games“ erhält höhere CPU-/GPU-Priorität.",
                 "Gives games more priority in the Windows multimedia scheduler: system responsiveness for background tasks is lowered to 0 %, network throttling is switched off and the “Games” task gets higher CPU/GPU priority.",
                 "Повышает приоритет игр в мультимедийном планировщике Windows: отзывчивость системы для фоновых задач снижается до 0 %, сетевое ограничение отключается, а задача «Games» получает более высокий приоритет CPU/GPU."),
        "tech": ("Registry HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile: SystemResponsiveness=0, NetworkThrottlingIndex=0xFFFFFFFF; unter …\\Tasks\\Games: GPU Priority=8, Priority=6, Scheduling Category=High, SFIO Priority=High (Administrator nötig).",
                 "Registry HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile: SystemResponsiveness=0, NetworkThrottlingIndex=0xFFFFFFFF; under …\\Tasks\\Games: GPU Priority=8, Priority=6, Scheduling Category=High, SFIO Priority=High (administrator required).",
                 "Реестр HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile: SystemResponsiveness=0, NetworkThrottlingIndex=0xFFFFFFFF; в …\\Tasks\\Games: GPU Priority=8, Priority=6, Scheduling Category=High, SFIO Priority=High (нужны права администратора)."),
        "off": ("Stellt die gesicherten Originalwerte wieder her (Windows-Standard: 20 / 10 / 8 / 2 / Medium / Normal).",
                "Restores the saved original values (Windows default: 20 / 10 / 8 / 2 / Medium / Normal).",
                "Восстанавливает сохранённые значения (по умолчанию в Windows: 20 / 10 / 8 / 2 / Medium / Normal)."),
    },
    "timer_res": {
        "what": ("Stellt das frühere Windows-Verhalten wieder her: Eine Timer-Auflösungs-Anforderung eines Programms gilt wieder für das gesamte System (und wird nicht ignoriert, wenn dessen Fenster verdeckt ist). Dadurch wirkt die 0,5-ms-Timer-Auflösung zuverlässiger.",
                 "Restores the old Windows behavior in which a timer-resolution request from one program applies to the whole system (and is not ignored when its window is hidden). This makes the 0.5 ms timer resolution work more reliably.",
                 "Возвращает прежнее поведение Windows, при котором запрос разрешения таймера от одной программы действует на всю систему (и не игнорируется, если её окно скрыто). Благодаря этому разрешение таймера 0,5 мс работает надёжнее."),
        "tech": ("Registry HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\kernel: GlobalTimerResolutionRequests=1 (Administrator und Neustart nötig).",
                 "Registry HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\kernel: GlobalTimerResolutionRequests=1 (administrator and restart required).",
                 "Реестр HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\kernel: GlobalTimerResolutionRequests=1 (нужны права администратора и перезагрузка)."),
        "off": ("Entfernt den Eintrag (Windows-Standard).",
                "Removes the entry (Windows default).",
                "Удаляет запись (поведение Windows по умолчанию)."),
    },
    "nv_pstate": {
        "what": ("Setzt in den globalen NVIDIA-3D-Einstellungen die Energieverwaltung auf „Maximale Leistung bevorzugen“: Die GPU taktet nicht mehr herunter, was Latenzspitzen durch Taktwechsel vermeidet. Dafür steigen Stromverbrauch und Wärme im Leerlauf.",
                 "Sets the global NVIDIA 3D setting “Power management mode” to “Prefer maximum performance”: the GPU no longer clocks down, which avoids latency spikes caused by clock changes. In return, power use and heat at idle increase.",
                 "Устанавливает в глобальных параметрах 3D NVIDIA «Режим управления электропитанием» в значение «Предпочтителен режим максимальной производительности»: видеокарта не снижает частоты, что исключает скачки задержки из-за смены частот. Взамен растут энергопотребление и нагрев в простое."),
        "tech": ("NVIDIA-Treiberprofil (global) über NVAPI: Einstellung 0x1057EB71 (PREFERRED_PSTATE) = 1. Die Anzeige zeigt nur Änderungen aus diesem Programm.",
                 "NVIDIA driver profile (global) via NVAPI: setting 0x1057EB71 (PREFERRED_PSTATE) = 1. The display only shows changes made by this program.",
                 "Профиль драйвера NVIDIA (глобальный) через NVAPI: параметр 0x1057EB71 (PREFERRED_PSTATE) = 1. Индикатор показывает только изменения, сделанные этой программой."),
        "off": ("Setzt die Einstellung auf den Treiber-Standard zurück.",
                "Resets the setting to the driver default.",
                "Сбрасывает параметр к значению драйвера по умолчанию."),
    },
    "nv_lowlat": {
        "what": ("Aktiviert den NVIDIA-„Modus für niedrige Latenz“ (Ein): Der Treiber begrenzt die Zahl vorgerenderter Frames, wodurch die Eingabeverzögerung in Spielen ohne NVIDIA Reflex sinkt. Die FPS können minimal sinken.",
                 "Turns on NVIDIA “Low Latency Mode” (On): the driver limits the number of pre-rendered frames, which lowers input delay in games without NVIDIA Reflex. FPS may drop slightly.",
                 "Включает «Режим низкой задержки» NVIDIA (Вкл.): драйвер ограничивает число заранее отрисованных кадров, что снижает задержку ввода в играх без NVIDIA Reflex. FPS может немного снизиться."),
        "tech": ("NVIDIA-Treiberprofil (global) über NVAPI: „Maximum Pre-Rendered Frames“ (0x007BA09E) = 1 – das entspricht technisch dem Modus „Ein“ – und zusätzlich 0x0005F543 = 1 (Anzeige in der NVIDIA-Systemsteuerung). Nimmt der Treiber den zweiten Wert nicht an, wirkt die Einstellung trotzdem, die Systemsteuerung zeigt dann aber evtl. weiter „Aus“. „Ultra“ lässt sich so nicht zuverlässig setzen – dafür die NVIDIA-Systemsteuerung nutzen. Die Anzeige hier zeigt nur Änderungen aus diesem Programm.",
                 "NVIDIA driver profile (global) via NVAPI: “Maximum Pre-Rendered Frames” (0x007BA09E) = 1 – technically this is what mode “On” means – plus 0x0005F543 = 1 (the display in the NVIDIA Control Panel). If the driver rejects the second value, the setting still works, but the Control Panel may keep showing “Off”. “Ultra” cannot be set reliably this way – use the NVIDIA Control Panel for that. The indicator here only shows changes made by this program.",
                 "Профиль драйвера NVIDIA (глобальный) через NVAPI: «Maximum Pre-Rendered Frames» (0x007BA09E) = 1 – технически это и есть режим «Вкл.» – плюс 0x0005F543 = 1 (отображение в панели управления NVIDIA). Если драйвер не принимает второе значение, настройка всё равно работает, но панель управления может по-прежнему показывать «Выкл.». «Ultra» таким способом надёжно не установить – используйте панель управления NVIDIA. Индикатор здесь показывает только изменения, сделанные этой программой."),
        "off": ("Setzt die Einstellung auf den Treiber-Standard zurück.",
                "Resets the setting to the driver default.",
                "Сбрасывает параметр к значению драйвера по умолчанию."),
    },
}

TR.update({
    "Was passiert": ("What it does", "Что делает"),
    "Technisch": ("Technical details", "Технические детали"),
    "Ausschalten": ("Turning it off", "Если выключить"),
    "Hinweise": ("Notes", "Примечания"),
    "Braucht Administratorrechte (Programm als Administrator starten).": ("Needs administrator rights (start the program as administrator).", "Нужны права администратора (запустите программу от имени администратора)."),
    "Wirkt erst nach Neustart bzw. Neuanmeldung.": ("Takes effect only after a restart or sign-in.", "Вступает в силу только после перезагрузки или повторного входа."),
    "Wirkung je nach PC umstritten – ausprobieren und mit „Neu messen“ vergleichen.": ("Effect is disputed and depends on the PC – try it and compare using “Measure again”.", "Эффект спорный и зависит от ПК – попробуйте и сравните через «Измерить заново»."),
    "Experimentell: bitte in der NVIDIA-Systemsteuerung prüfen, ob der Wert gesetzt wurde.": ("Experimental: please check in the NVIDIA Control Panel that the value was set.", "Экспериментально: проверьте в панели управления NVIDIA, что значение установлено."),
})


def _pick(triple):
    return triple[{"de": 0, "en": 1, "ru": 2}[LANG]]


TR.update({
    "NVCP-Anzeige nicht gesetzt (NVAPI %d) – die Einstellung wirkt trotzdem.": ("NVCP display value not set (NVAPI %d) – the setting still takes effect.", "Значение для панели NVCP не установлено (NVAPI %d) – настройка всё равно действует."),
})


TR.update({
    "Maus-Diagnose (10 s)": ("Mouse diagnostics (10 s)", "Диагностика мыши (10 с)"),
    "Bewege die Maus und klicke jetzt 10 Sekunden lang.": ("Move the mouse and click for 10 seconds now.", "Двигайте мышь и кликайте 10 секунд."),
    "Sensor: %s": ("Sensor: %s", "Сенсор: %s"),
    "%d Geräte aktiv": ("%d devices active", "активных устройств: %d"),
    "Nach Updates suchen": ("Check for updates", "Проверить обновления"),
    "Patch Notes anzeigen": ("Show patch notes", "Показать список изменений"),
    "Update verfügbar: V%s": ("Update available: V%s", "Доступно обновление: V%s"),
    "Jetzt aktualisieren": ("Update now", "Обновить сейчас"),
    "Später": ("Later", "Позже"),
    "Lade … %d %%": ("Downloading … %d %%", "Загрузка … %d %%"),
    "Du hast die neueste Version (V%s).": ("You have the latest version (V%s).", "У вас последняя версия (V%s)."),
    "GitHub hat zu viele Anfragen von deiner Internetverbindung gezählt. Bitte später noch einmal versuchen.": ("GitHub counted too many requests from your internet connection. Please try again later.", "GitHub зафиксировал слишком много запросов с вашего подключения. Попробуйте позже."),
    "Sichere Verbindung zu GitHub nicht möglich (Zertifikat). Uhrzeit/Datum des PCs prüfen oder Antivirus-Webschutz kurz deaktivieren.": ("Secure connection to GitHub failed (certificate). Check the PC's date/time or briefly disable your antivirus web protection.", "Не удалось установить защищённое соединение с GitHub (сертификат). Проверьте дату/время ПК или временно отключите веб-защиту антивируса."),
    "Der Virenschutz hat den Installer blockiert.": ("Your antivirus blocked the installer.", "Антивирус заблокировал установщик."),
    "GitHub nicht erreichbar (kein Internet, Proxy oder Firewall).": ("GitHub unreachable (no internet, proxy or firewall).", "GitHub недоступен (нет интернета, прокси или брандмауэр)."),
    "unvollständiger Download": ("incomplete download", "загрузка не завершена"),
    "Prüfsumme stimmt nicht": ("checksum mismatch", "контрольная сумма не совпадает"),
    "Lade …": ("Downloading …", "Загрузка …"),
    "Update-Prüfung fehlgeschlagen (kein Internet oder GitHub nicht erreichbar).": ("Update check failed (no internet or GitHub unreachable).", "Не удалось проверить обновления (нет интернета или GitHub недоступен)."),
    "Update fehlgeschlagen: %s": ("Update failed: %s", "Не удалось обновить: %s"),
    "Neu in Version V%s": ("What's new in V%s", "Что нового в V%s"),
    "Patch Notes": ("Patch notes", "Список изменений"),
    "Schließen": ("Close", "Закрыть"),
    "Für diese Version gibt es keine Patch Notes.": ("There are no patch notes for this version.", "Для этой версии нет списка изменений."),
    "Verbindung: %s · Abfrage-Verzögerung Ø %s · max %s": ("Connection: %s · polling delay avg %s · max %s", "Подключение: %s · задержка опроса в среднем %s · макс. %s"),
    "unbekannt": ("unknown", "неизвестно"),
    "intern / PS/2": ("internal / PS/2", "встроенная / PS/2"),
    "halte 2 Tasten zugleich …": ("hold 2 keys at once …", "зажмите 2 клавиши сразу …"),
    " · laut Gerät": (" · from device", " · по данным устройства"),
    " · gemessen": (" · measured", " · измерено"),
    "Overlay anzeigen": ("Show overlay", "Показать оверлей"),
    "Overlay ausblenden": ("Hide overlay", "Скрыть оверлей"),
    "Beenden": ("Quit", "Выход"),
    "TimeTaskTweak läuft im Hintergrund. Rechtsklick auf das Symbol: Anzeigen oder Beenden.": ("TimeTaskTweak keeps running in the background. Right-click the icon: show or quit.", "TimeTaskTweak работает в фоне. Правый клик по значку: показать или выйти."),
    "In den Hintergrund (Infobereich)": ("To background (system tray)", "В фон (область уведомлений)"),
})

TR.update({
    "Afterburner:": ("Afterburner:", "Afterburner:"),
    "Lüfter": ("Fan", "Вент."),
    "nicht gestartet": ("not running", "не запущен"),
    "Diese Einstellungen werden bei jedem Start von TimeTaskTweak angewendet.": ("These settings are applied every time TimeTaskTweak starts.", "Эти настройки применяются при каждом запуске TimeTaskTweak."),
    "Afterburner-Programm:": ("Afterburner program:", "Программа Afterburner:"),
    "nicht gefunden – bitte auswählen": ("not found – please select", "не найдено – выберите файл"),
    "Durchsuchen …": ("Browse …", "Обзор …"),
    "Afterburner-Werte im Overlay anzeigen": ("Show Afterburner values in overlay", "Показывать значения Afterburner в оверлее"),
    "Afterburner mit TimeTaskTweak starten": ("Start Afterburner with TimeTaskTweak", "Запускать Afterburner вместе с TimeTaskTweak"),
    "Profil beim Start anwenden:": ("Apply profile on start:", "Применять профиль при запуске:"),
    "keins": ("none", "нет"),
    "Profil %d": ("Profile %d", "Профиль %d"),
    "Takt, Power-Limit und Lüfterkurve stellst du in Afterburner ein und speicherst sie dort als Profil 1–5. TimeTaskTweak lädt dieses Profil dann bei jedem Start.\nAfterburner braucht Administratorrechte: Windows fragt deshalb beim Start nach, außer TimeTaskTweak läuft selbst als Administrator.":
        ("Set clocks, power limit and fan curve in Afterburner and save them there as profile 1–5. TimeTaskTweak then loads that profile on every start.\nAfterburner needs administrator rights, so Windows asks on start unless TimeTaskTweak itself runs as administrator.",
         "Частоты, лимит мощности и кривую вентилятора настройте в Afterburner и сохраните там как профиль 1–5. TimeTaskTweak будет загружать этот профиль при каждом запуске.\nAfterburner требует прав администратора, поэтому Windows спросит при запуске, если TimeTaskTweak не запущен от имени администратора."),
    "Jetzt anwenden": ("Apply now", "Применить сейчас"),
    "Speichern": ("Save", "Сохранить"),
    "Abbrechen": ("Cancel", "Отмена"),
    "Status: Afterburner läuft ✓": ("Status: Afterburner is running ✓", "Статус: Afterburner запущен ✓"),
    "Status: Afterburner ist installiert, läuft aber nicht": ("Status: Afterburner is installed but not running", "Статус: Afterburner установлен, но не запущен"),
    "Status: Afterburner nicht gefunden": ("Status: Afterburner not found", "Статус: Afterburner не найден"),
    "Afterburner-Einstellungen (werden bei jedem Start angewendet)": ("Afterburner settings (applied on every start)", "Настройки Afterburner (применяются при каждом запуске)"),
    "MSI Afterburner konnte nicht gestartet werden.": ("MSI Afterburner could not be started.", "Не удалось запустить MSI Afterburner."),
    "Afterburner-Werte im Overlay": ("Afterburner values in overlay", "Значения Afterburner в оверлее"),
    "GPU-Temperatur, Auslastung, Takt, VRAM, Lüfter, FPS aus MSI Afterburner anzeigen":
        ("Show GPU temperature, usage, clock, VRAM, fan, FPS from MSI Afterburner",
         "Показывать температуру, загрузку, частоту GPU, видеопамять, вентилятор, FPS из MSI Afterburner"),
    "Werte aus MSI Afterburner.\nStarte Afterburner, dann erscheinen hier Temperatur, Auslastung, Takt usw.\n"
    "Welche Werte es gibt, legst du in Afterburner unter Einstellungen › Überwachung fest.":
        ("Values from MSI Afterburner.\nStart Afterburner and temperature, usage, clock etc. appear here.\n"
         "Choose which values exist in Afterburner under Settings › Monitoring.",
         "Значения из MSI Afterburner.\nЗапустите Afterburner, и здесь появятся температура, загрузка, частота и т. д.\n"
         "Какие значения доступны, задаётся в Afterburner: Настройки › Мониторинг."),
})

TR.update({
    'Grafik wird lokal gespeichert. Tastenbelegungen speichert Fortnite zusätzlich in deinem Epic-Konto (Cloud) – sie können beim Start überschrieben werden.': ('Graphics are stored locally. Fortnite also stores keybinds in your Epic account (cloud) – they may be overwritten on start.', 'Графика хранится локально. Раскладку клавиш Fortnite также хранит в аккаунте Epic (облако) – она может быть перезаписана при запуске.'),
    'Gesichert werden Video-Einstellungen, Tastenbelegung und Konsolenwerte aller Steam-Konten. Steam-Cloud kann ältere Werte zurückspielen – ggf. Steam-Cloud für CS2 ausschalten.': ('Saves video settings, keybinds and console values of all Steam accounts. Steam Cloud may restore older values – turn off Steam Cloud for CS2 if needed.', 'Сохраняются настройки видео, раскладка и консольные значения всех аккаунтов Steam. Steam Cloud может вернуть старые значения – при необходимости отключите Steam Cloud для CS2.'),
    'Grafik wird lokal gespeichert. Tastenbelegung und Fadenkreuz speichert Riot im Konto (Cloud) – diese können beim Login überschrieben werden.': ('Graphics are stored locally. Riot stores keybinds and crosshair in your account (cloud) – they may be overwritten on login.', 'Графика хранится локально. Раскладку и прицел Riot хранит в аккаунте (облако) – они могут быть перезаписаны при входе.'),
    'Gesichert wird der Ordner „players“ (Grafik, Steuerung, Tastenbelegung). Ein Teil der Einstellungen liegt bei Activision im Konto.': ('Saves the “players” folder (graphics, controls, keybinds). Some settings are stored in your Activision account.', 'Сохраняется папка «players» (графика, управление, раскладка). Часть настроек хранится в аккаунте Activision.'),
    'Bitte einen Profilnamen eingeben.': ('Please enter a profile name.', 'Введите имя профиля.'),
    'Keine Einstellungsdateien gefunden. Starte das Spiel einmal und ändere eine Einstellung.': ('No settings files found. Start the game once and change a setting.', 'Файлы настроек не найдены. Запустите игру и измените какую-нибудь настройку.'),
    'Bitte zuerst das Spiel schließen.': ('Please close the game first.', 'Сначала закройте игру.'),
    'Profil nicht gefunden.': ('Profile not found.', 'Профиль не найден.'),
    'Das Profil passt nicht zu den Ordnern auf diesem PC.': ('This profile does not match the folders on this PC.', 'Профиль не подходит к папкам на этом ПК.'),
    'Grafik-Einstellungen und Tastenbelegung als Profil speichern und mit einem Klick wechseln.': ('Save graphics settings and keybinds as a profile and switch with one click.', 'Сохраняйте настройки графики и раскладку как профиль и переключайтесь одним кликом.'),
    'Spiel:': ('Game:', 'Игра:'),
    'Profile:': ('Profiles:', 'Профили:'),
    'Anwenden': ('Apply', 'Применить'),
    'Löschen': ('Delete', 'Удалить'),
    'Ordner öffnen': ('Open folder', 'Открыть папку'),
    'Profilname, z. B. Turnier oder Max FPS': ('Profile name, e.g. Tournament or Max FPS', 'Имя профиля, напр. Турнир или Макс FPS'),
    'Aktuelle Einstellungen speichern': ('Save current settings', 'Сохранить текущие настройки'),
    'Einstellungen gefunden ✓': ('Settings found ✓', 'Настройки найдены ✓'),
    'Keine Einstellungsdateien gefunden – Spiel installiert und einmal gestartet?': ('No settings files found – is the game installed and started once?', 'Файлы настроек не найдены – игра установлена и запускалась?'),
    '↺ Stand vor dem letzten Anwenden': ('↺ State before last apply', '↺ Состояние до последнего применения'),
    'Profil „%s“ gespeichert (%d Dateien).': ('Profile “%s” saved (%d files).', 'Профиль «%s» сохранён (%d файлов).'),
    'Bitte ein Profil auswählen.': ('Please select a profile.', 'Выберите профиль.'),
    'Profil angewendet (%d Dateien). Starte jetzt das Spiel.': ('Profile applied (%d files). Now start the game.', 'Профиль применён (%d файлов). Теперь запустите игру.'),
    'Profil gelöscht.': ('Profile deleted.', 'Профиль удалён.'),
    'Grafik-Einstellungen und Tastenbelegung für Fortnite, CS2, VALORANT und Warzone als Profile speichern und wechseln.': ('Save and switch graphics settings and keybinds for Fortnite, CS2, VALORANT and Warzone as profiles.', 'Сохранение и переключение настроек графики и раскладки для Fortnite, CS2, VALORANT и Warzone в виде профилей.'),
})

TR.update({
    'unbegrenzt': ('unlimited', 'без ограничения'),
    'Vollbild': ('Fullscreen', 'Полный экран'),
    'Fenster-Vollbild': ('Windowed fullscreen', 'Оконный полноэкранный'),
    'Fenster': ('Windowed', 'Оконный'),
    'Aus': ('Off', 'Выкл.'),
    'An': ('On', 'Вкл.'),
    'Niedrig': ('Low', 'Низкое'),
    'Mittel': ('Medium', 'Среднее'),
    'Hoch': ('High', 'Высокое'),
    'Episch': ('Epic', 'Эпическое'),
    'Auflösung': ('Resolution', 'Разрешение'),
    'Anzeigemodus': ('Display mode', 'Режим экрана'),
    'FPS-Limit': ('FPS limit', 'Лимит FPS'),
    '3D-Auflösung %': ('3D resolution %', '3D-разрешение %'),
    'Sichtweite': ('View distance', 'Дальность прорисовки'),
    'Schatten': ('Shadows', 'Тени'),
    'Texturen': ('Textures', 'Текстуры'),
    'Effekte': ('Effects', 'Эффекты'),
    'Nachbearbeitung': ('Post processing', 'Постобработка'),
    'Kantenglättung': ('Anti-aliasing', 'Сглаживание'),
    'Vegetation': ('Foliage', 'Растительность'),
    'Rendering': ('Rendering', 'Рендеринг'),
    'Shader-Qualität': ('Shader quality', 'Качество шейдеров'),
    'Texturfilter': ('Texture filtering', 'Фильтрация текстур'),
    'Mausempfindlichkeit': ('Mouse sensitivity', 'Чувствительность мыши'),
    'Zoom-Empfindlichkeit': ('Zoom sensitivity', 'Чувствительность в прицеле'),
    'Lautstärke': ('Volume', 'Громкость'),
    'Fadenkreuz-Stil': ('Crosshair style', 'Стиль прицела'),
    'Fadenkreuz-Farbe': ('Crosshair color', 'Цвет прицела'),
    'Tastenbelegungen': ('Keybinds', 'Назначения клавиш'),
    'Grafik': ('Graphics', 'Графика'),
    'Steuerung': ('Controls', 'Управление'),
    'Maus & Spiel': ('Mouse & game', 'Мышь и игра'),
    'Tastenbelegung': ('Keybinds', 'Раскладка'),
    'Grafik & Steuerung': ('Graphics & controls', 'Графика и управление'),
    'Maus': ('Mouse', 'Мышь'),
    'Experiment: Fortnite-Maus/Tasten nach dem Anwenden sperren (schreibgeschützt)': ('Experiment: lock Fortnite mouse/keys after applying (read-only)', 'Эксперимент: заблокировать мышь/клавиши Fortnite после применения (только чтение)'),
    'Sperre aufheben': ('Unlock', 'Снять блокировку'),
    'Fortnite-Einstellungen nach dem Anwenden sperren (schreibgeschützt, Experiment)': ('Lock Fortnite settings after applying (read-only, experiment)', 'Блокировать настройки Fortnite после применения (только чтение, эксперимент)'),
    'Fortnite-Einstellungen sind gesperrt': ('Fortnite settings are locked', 'Настройки Fortnite заблокированы'),
    'Fortnite konnte neuere Einstellungen wegen der Sperre nicht speichern. „Aktuelle Einstellungen speichern“ übernimmt automatisch diesen neuesten Stand.': ('Fortnite could not save newer settings because of the lock. "Save current settings" automatically uses this newest state.', 'Fortnite не смог сохранить более новые настройки из-за блокировки. «Сохранить текущие настройки» автоматически возьмёт это последнее состояние.'),
    'Fortnite-Einstellungen wurden gesperrt (Experiment). Starte jetzt Fortnite und prüfe Grafik, Maus und Tasten.': ('Fortnite settings were locked (experiment). Now start Fortnite and check graphics, mouse and keys.', 'Настройки Fortnite заблокированы (эксперимент). Запустите Fortnite и проверьте графику, мышь и клавиши.'),
    'Hinweis: Ohne Sperre übernimmt Fortnite beim Login Maus, Tasten und einen Teil der Grafik aus deinem Epic-Konto.': ('Note: Without the lock, Fortnite takes mouse, keys and part of the graphics from your Epic account at login.', 'Примечание: без блокировки Fortnite при входе берёт мышь, клавиши и часть графики из аккаунта Epic.'),
    'Setzt ClientSettings.Sav (Maus/Tasten) und GameUserSettings.ini (Grafik) schreibgeschützt, damit Fortnite sie beim Start nicht mit den Werten aus dem Epic-Konto überschreibt.\nSolange gesperrt, speichert Fortnite Änderungen im Spiel nicht dauerhaft. Mit „Sperre aufheben“ jederzeit rückgängig.': ('Makes ClientSettings.Sav (mouse/keys) and GameUserSettings.ini (graphics) read-only so Fortnite does not overwrite them with your Epic account values at startup.\nWhile locked, Fortnite does not keep in-game changes. Undo any time with "Unlock".', 'Делает ClientSettings.Sav (мышь/клавиши) и GameUserSettings.ini (графика) доступными только для чтения, чтобы Fortnite при запуске не перезаписал их значениями из аккаунта Epic.\nПока блокировка включена, Fortnite не сохраняет изменения в игре. Отменить можно кнопкой «Снять блокировку».'),
    'ClientSettings.Sav ist gesperrt': ('ClientSettings.Sav is locked', 'ClientSettings.Sav заблокирован'),
    'ClientSettings.Sav wurde gesperrt (Experiment). Starte jetzt Fortnite und prüfe Maus und Tasten.': ('ClientSettings.Sav was locked (experiment). Now start Fortnite and check mouse and keys.', 'ClientSettings.Sav заблокирован (эксперимент). Запустите Fortnite и проверьте мышь и клавиши.'),
    'Sperre aufgehoben – Fortnite kann die Datei wieder speichern.': ('Unlocked – Fortnite can save the file again.', 'Блокировка снята – Fortnite снова может сохранять файл.'),
    'Hinweis: Maus und Tasten übernimmt Fortnite aus deinem Epic-Konto, nicht aus dem Profil.': ('Note: Fortnite takes mouse and keybinds from your Epic account, not from the profile.', 'Примечание: мышь и клавиши Fortnite берёт из аккаунта Epic, а не из профиля.'),
    'Hinweis: Die Tastenbelegung übernimmt VALORANT aus deinem Riot-Konto.': ('Note: VALORANT takes keybinds from your Riot account.', 'Примечание: раскладку VALORANT берёт из аккаунта Riot.'),
    'Bei CS2 auch Steam komplett beenden.': ('For CS2, also quit Steam completely.', 'Для CS2 также полностью закройте Steam.'),
    'Datei konnte nicht geschrieben werden: %s': ('Could not write file: %s', 'Не удалось записать файл: %s'),
    'Bitte zuerst das Spiel schließen.': ('Please close the game first.', 'Сначала закройте игру.'),
    'Sehr hoch': ('Very high', 'Очень высокое'),
    'Sichtfeld (FOV)': ('Field of view (FOV)', 'Поле зрения (FOV)'),
    'Fahrzeug-Empfindlichkeit': ('Vehicle sensitivity', 'Чувствительность в транспорте'),
    'Gesichert in Binärdateien': ('Saved in binary files', 'Сохранено в двоичных файлах'),
    'Mausbeschleunigung': ('Mouse acceleration', 'Ускорение мыши'),
    'Empfindlichkeit X': ('Sensitivity X', 'Чувствительность X'),
    'Empfindlichkeit Y': ('Sensitivity Y', 'Чувствительность Y'),
    'Zielen (ADS)': ('Targeting (ADS)', 'Прицеливание (ADS)'),
    'Zielfernrohr': ('Scoped', 'Оптика'),
    'Maus invertiert': ('Invert mouse', 'Инверсия мыши'),
    'Empfindlichkeit beim Zielen': ('ADS sensitivity', 'Чувствительность при прицеливании'),
    'Empfindlichkeit Zoom': ('Zoomed sensitivity', 'Чувствительность в зуме'),
    'Tastenbelegung (lokale Kopie)': ('Keybinds (local copy)', 'Раскладка (локальная копия)'),
    'Dateien': ('Files', 'Файлы'),
    'Gefundene Einstellungsdateien': ('Settings files found', 'Найдено файлов настроек'),
    'Fehler': ('Error', 'Ошибка'),
    'nicht gefunden': ('not found', 'не найдено'),
    'Im Profil gespeichert:': ('Saved in profile:', 'Сохранено в профиле:'),
    'Aktuelle Einstellungen (automatisch ausgelesen):': ('Current settings (detected automatically):', 'Текущие настройки (определены автоматически):'),
    'Aktuelle anzeigen': ('Show current', 'Показать текущие'),
})

TR.update({
    'Grafik wird zuverlässig angewendet. Maus und Tasten lädt Fortnite beim Login aus deinem Epic-Konto (Cloud) – sie werden gesichert und angezeigt, aber Fortnite überschreibt sie beim Start mit den Werten deines Kontos.': ("Graphics are applied reliably. Fortnite loads mouse and keybinds from your Epic account (cloud) on login – they are backed up and shown, but Fortnite overwrites them on start with your account's values.", 'Графика применяется надёжно. Мышь и клавиши Fortnite загружает при входе из аккаунта Epic (облако) – они сохраняются и показываются, но Fortnite перезаписывает их при запуске значениями аккаунта.'),
    'Grafik, Maus und Tastenbelegung werden lokal gesichert (ClientSettings.Sav). Fortnite gleicht diese Datei zusätzlich mit deinem Epic-Konto ab – falls nach dem Anwenden alte Tasten auftauchen, im Spiel einmal speichern.': ('Graphics, mouse and keybinds are backed up locally (ClientSettings.Sav). Fortnite also syncs this file with your Epic account – if old keys show up after applying, save once in the game.', 'Графика, мышь и раскладка сохраняются локально (ClientSettings.Sav). Fortnite также синхронизирует этот файл с аккаунтом Epic – если после применения появятся старые клавиши, сохраните настройки в игре.'),
    'Grafik und Mausempfindlichkeit werden lokal gesichert. Die Tastenbelegung speichert Riot im Konto (Cloud); lokal liegt nur eine Kopie (BackupKeybinds.json) – sie wird angezeigt und gesichert, beim Login kann Riot sie aber überschreiben.': ('Graphics and mouse sensitivity are backed up locally. Riot stores keybinds in your account (cloud); only a local copy exists (BackupKeybinds.json) – it is shown and backed up, but Riot may overwrite it on login.', 'Графика и чувствительность мыши сохраняются локально. Раскладку Riot хранит в аккаунте (облако); локально есть только копия (BackupKeybinds.json) – она показывается и сохраняется, но Riot может перезаписать её при входе.'),
    'Gesichert wird der komplette Ordner „players“ (Grafik, Maus, Tastenbelegung – auch die nicht lesbaren Binärdateien). Activision gleicht einen Teil zusätzlich mit deinem Konto ab.': ('The complete “players” folder is backed up (graphics, mouse, keybinds – including the unreadable binary files). Activision also syncs part of it with your account.', 'Сохраняется вся папка «players» (графика, мышь, раскладка – включая нечитаемые двоичные файлы). Часть Activision также синхронизирует с аккаунтом.'),
})

TR.update({
    'Aktiv: %s läuft – gedrosselt: %s': ('Active: %s is running – throttled: %s', 'Активно: запущен %s – замедлены: %s'),
    'Als CSV speichern …': ('Save as CSV …', 'Сохранить как CSV …'),
    'Ausgewähltes Profil als Datei speichern, z. B. um es mit Freunden zu teilen.': ('Save the selected profile as a file, e.g. to share it with friends.', 'Сохранить выбранный профиль в файл, например чтобы поделиться с друзьями.'),
    'Das ist keine TimeTaskTweak-Profildatei.': ('This is not a TimeTaskTweak profile file.', 'Это не файл профиля TimeTaskTweak.'),
    'Das ist keine TimeTaskTweak-Sicherung.': ('This is not a TimeTaskTweak backup.', 'Это не резервная копия TimeTaskTweak.'),
    'Die Profildatei enthält keine Einstellungen.': ('The profile file contains no settings.', 'Файл профиля не содержит настроек.'),
    'Exportieren …': ('Export …', 'Экспорт …'),
    'Gerade läuft kein Spiel – nichts gedrosselt.': ('No game running – nothing throttled.', 'Игра не запущена – ничего не замедлено.'),
    'Importieren …': ('Import …', 'Импорт …'),
    'Latenz-Verlauf': ('Latency history', 'История задержки'),
    'Latenz-Verlauf (Maus, Tastatur, Ping) als Diagramm': ('Latency history (mouse, keyboard, ping) as a chart', 'История задержки (мышь, клавиатура, пинг) в виде графика'),
    'Lädt eine Sicherung und schaltet die Tweaks genau so wie damals.': ('Loads a backup and switches the tweaks exactly as they were.', 'Загружает копию и включает твики точно как тогда.'),
    'Maus & Tasten liegen im Battle.net-Konto (Cloud)': ('Mouse & keys are stored in the Battle.net account (cloud)', 'Мышь и клавиши хранятся в аккаунте Battle.net (облако)'),
    'Profil exportiert: %s': ('Profile exported: %s', 'Профиль экспортирован: %s'),
    'Profil „%s“ importiert.': ('Profile “%s” imported.', 'Профиль «%s» импортирован.'),
    'Profil-Datei (*.tttprofile) von einem Freund laden.': ('Load a profile file (*.tttprofile) from a friend.', 'Загрузить файл профиля (*.tttprofile) от друга.'),
    'Rote Punkte = Spitzen (mehr als doppelt so hoch wie der Durchschnitt). Aufgezeichnet wird, solange TimeTaskTweak läuft.': ('Red dots = spikes (more than twice the average). Recorded while TimeTaskTweak is running.', 'Красные точки = пики (более чем вдвое выше среднего). Запись идёт, пока работает TimeTaskTweak.'),
    'Setzt ClientSettings.Sav schreibgeschützt, damit Fortnite sie nicht mit den Werten aus dem Epic-Konto überschreibt.\nKann Fortnite-Speicherfehler auslösen. Mit „Sperre aufheben“ jederzeit rückgängig.': ('Makes ClientSettings.Sav read-only so Fortnite does not overwrite it with your Epic account values.\nMay cause Fortnite save errors. Undo anytime with “Unlock”.', 'Делает ClientSettings.Sav только для чтения, чтобы Fortnite не перезаписал его значениями аккаунта Epic.\nМожет вызвать ошибки сохранения. Отменить: «Снять блокировку».'),
    'Sichern': ('Back up', 'Сохранить'),
    'Sicherung gespeichert: %s': ('Backup saved: %s', 'Копия сохранена: %s'),
    'Sicherung vom %s wird angewendet …': ('Applying backup from %s …', 'Применяется копия от %s …'),
    'Sobald ein Spiel läuft, bekommen diese Programme die Priorität „Niedriger als normal“. Nach dem Spiel (oder beim Beenden von TimeTaskTweak) wird alles zurückgesetzt. Nichts wird beendet. Ein Programm pro Zeile.': ('While a game is running, these programs get “Below normal” priority. After the game (or when TimeTaskTweak quits) everything is restored. Nothing is closed. One program per line.', 'Пока запущена игра, эти программы получают приоритет «Ниже среднего». После игры (или при выходе из TimeTaskTweak) всё восстанавливается. Ничего не закрывается. Одна программа на строку.'),
    'Speichert, welche Tweaks gerade an sind, als Datei (Dokumente\\TimeTaskTweak\\Tweak-Backups).': ('Saves which tweaks are on as a file (Documents\\TimeTaskTweak\\Tweak-Backups).', 'Сохраняет, какие твики включены, в файл (Документы\\TimeTaskTweak\\Tweak-Backups).'),
    'Spielmodus': ('Game mode', 'Игровой режим'),
    'Spitzen': ('spikes', 'пики'),
    'Standardliste': ('Default list', 'Стандартный список'),
    'Tastatur': ('Keyboard', 'Клавиатура'),
    'Tweaks sichern': ('Back up tweaks', 'Сохранить твики'),
    'Unbekanntes Spiel in der Profildatei.': ('Unknown game in the profile file.', 'Неизвестная игра в файле профиля.'),
    'Welche Programme gedrosselt werden': ('Which programs get throttled', 'Какие программы замедлять'),
    'Wiederherstellen': ('Restore', 'Восстановить'),
    'jetzt': ('now', 'сейчас'),
    'letzte %d min': ('last %d min', 'последние %d мин'),
    'noch keine Werte': ('no values yet', 'пока нет значений'),
    'vor %d min': ('%d min ago', '%d мин назад'),
    'Spielmodus: Hintergrundprogramme drosseln': ('Game mode: throttle background programs', 'Игровой режим: замедлять фоновые программы'),
    'Solange ein Spiel läuft, bekommen Browser, Launcher usw. weniger CPU-Vorrang': ('While a game runs, browsers, launchers etc. get lower CPU priority', 'Пока идёт игра, браузеры, лаунчеры и т. п. получают меньший приоритет CPU'),
    'Grafik, Maus und Tastenbelegung liegen lokal und werden vollständig gesichert. Steam/EA-Cloud kann die Datei profile.cfg zurückspielen – dann im Spiel einmal speichern.': ('Graphics, mouse and keybinds are stored locally and fully backed up. Steam/EA cloud may restore profile.cfg – then save once in the game.', 'Графика, мышь и раскладка хранятся локально и сохраняются полностью. Облако Steam/EA может вернуть profile.cfg – тогда сохраните настройки в игре.'),
    'Grafik wird lokal gesichert und angewendet. Maus, Tasten und Steuerung speichert Blizzard in deinem Battle.net-Konto (Cloud) – die kann kein Programm lokal umstellen.': ('Graphics are backed up and applied locally. Blizzard stores mouse, keys and controls in your Battle.net account (cloud) – no program can change them locally.', 'Графика сохраняется и применяется локально. Мышь, клавиши и управление Blizzard хранит в аккаунте Battle.net (облако) – их нельзя изменить локально.'),
    'Grafik, Maus und Tastenbelegung liegen lokal (GameSettings.ini pro Konto). Ubisoft Connect kann sie per Cloud-Sync überschreiben – ggf. Cloud-Sync für Siege ausschalten.': ('Graphics, mouse and keybinds are stored locally (GameSettings.ini per account). Ubisoft Connect may overwrite them via cloud sync – turn off cloud sync for Siege if needed.', 'Графика, мышь и раскладка хранятся локально (GameSettings.ini для каждого аккаунта). Ubisoft Connect может перезаписать их облачной синхронизацией – при необходимости отключите её для Siege.'),
    'Bildwiederholrate': ('Refresh rate', 'Частота обновления'),
    'Multiplikator': ('Multiplier', 'Множитель'),
    'Grafikstufe': ('Graphics preset', 'Пресет графики'),
    'Pro-Zielfernrohr-Empfindlichkeit': ('Per-scope sensitivity', 'Чувствительность для каждого прицела'),
    'Gamma': ('Gamma', 'Гамма'),
    'Hinweis': ('Note', 'Примечание'),
})

TR.update({
    '%s erkannt – großes Fenster ausgeblendet. Ingame-Overlay ein/aus: %s': ('%s detected – main window hidden. In-game overlay on/off: %s', '%s обнаружена – главное окно скрыто. Игровой оверлей вкл/выкл: %s'),
    'Akzentfarbe:': ('Accent color:', 'Цвет акцента:'),
    'Als Code teilen': ('Share as code', 'Поделиться кодом'),
    'Angezeigte Werte:': ('Shown values:', 'Показываемые значения:'),
    'Bei FPS-Einbrüchen warnen (unter 60 % des Durchschnitts)': ('Warn on FPS drops (below 60 % of average)', 'Предупреждать о просадках FPS (ниже 60 % от среднего)'),
    'Bei zu hoher Temperatur warnen (Overlay wird rot + Hinweis)': ('Warn on high temperature (overlay turns red + notification)', 'Предупреждать о перегреве (оверлей краснеет + уведомление)'),
    'Bewertung': ('Rating', 'Оценка'),
    'Bildrate des Spiels im Vordergrund aus RivaTuner Statistics Server (kommt mit MSI Afterburner).\n1% Low = so niedrig sind die FPS in den schlechtesten 1 % der Zeit (letzte 60 s, aus Stichproben).\nEin Einbruch wird gemeldet, wenn die FPS unter 60 % des Durchschnitts fallen.': ('Frame rate of the game in the foreground from RivaTuner Statistics Server (comes with MSI Afterburner).\n1% low = how low the FPS are in the worst 1 % of the time (last 60 s, sampled).\nA drop is reported when FPS fall below 60 % of the average.', 'Частота кадров игры на переднем плане из RivaTuner Statistics Server (входит в MSI Afterburner).\n1% low = насколько низок FPS в худший 1 % времени (последние 60 с, по выборке).\nПросадка отмечается, когда FPS падает ниже 60 % от среднего.'),
    'CPU-Grenze:': ('CPU limit:', 'Порог CPU:'),
    'Code einfügen': ('Paste code', 'Вставить код'),
    'Code kopiert (%d Zeichen).': ('Code copied (%d characters).', 'Код скопирован (%d символов).'),
    'Das Profil ist zu groß für einen Code (%d KB). Nutze „Exportieren …“ und schicke die Datei.': ('The profile is too big for a code (%d KB). Use "Export …" and send the file.', 'Профиль слишком большой для кода (%d КБ). Используйте «Экспорт …» и отправьте файл.'),
    'Das ist kein TimeTaskTweak-Code (er beginnt mit TTT1:).': ('This is not a TimeTaskTweak code (it starts with TTT1:).', 'Это не код TimeTaskTweak (он начинается с TTT1:).'),
    'Deckkraft Hintergrund:': ('Background opacity:', 'Непрозрачность фона:'),
    'Deine Sensitivity:': ('Your sensitivity:', 'Ваша чувствительность:'),
    'Der Code ist beschädigt oder unvollständig.': ('The code is damaged or incomplete.', 'Код повреждён или неполон.'),
    'Der Code ist zu groß.': ('The code is too big.', 'Код слишком большой.'),
    'Design': ('Design', 'Оформление'),
    'Design auf Standard zurücksetzen': ('Reset design to default', 'Сбросить оформление'),
    'Dieser Code enthält das komplette Profil. Er ist in die Zwischenablage kopiert – einfach in Discord, WhatsApp usw. einfügen. Dein Freund fügt ihn im Setting Locker über „Code einfügen“ ein.': ('This code contains the whole profile. It has been copied to the clipboard – just paste it into Discord, WhatsApp etc. Your friend pastes it in the Setting Locker via "Paste code".', 'Этот код содержит весь профиль. Он скопирован в буфер обмена – просто вставьте его в Discord, WhatsApp и т. п. Друг вставляет его в Setting Locker через «Вставить код».'),
    'Ecke:': ('Corner:', 'Угол:'),
    'Eigene Ziele, mit Komma getrennt (z. B. Server-IP aus dem Spiel)': ('Own targets, comma separated (e.g. server IP from the game)', 'Свои цели через запятую (например, IP сервера из игры)'),
    'Ein Profil kann nur angewendet werden, solange das Spiel geschlossen ist (sonst überschreibt es das Spiel).': ('A profile can only be applied while the game is closed (otherwise the game overwrites it).', 'Профиль можно применить только при закрытой игре (иначе игра его перезапишет).'),
    'Ein- und ausschalten im Spiel mit dem Hotkey (Standard: Strg+Umschalt+F9). Das Overlay ist ein eigenes Fenster über dem Spiel, es greift nicht ins Spiel ein (kein Anti-Cheat-Risiko). Es funktioniert bei Fenster- und randlosem Vollbild. Bei exklusivem Vollbild verdeckt das Spiel jedes fremde Fenster – dann im Spiel auf „Randloses Fenster“ umstellen. FPS kommen aus RivaTuner (wird mit MSI Afterburner installiert).': ('Turn on and off in game with the hotkey (default: Ctrl+Shift+F9). The overlay is a separate window above the game and does not touch the game (no anti-cheat risk). It works in windowed and borderless fullscreen. In exclusive fullscreen the game covers every other window – switch the game to "Borderless window". FPS come from RivaTuner (installed with MSI Afterburner).', 'Включение и выключение в игре горячей клавишей (по умолчанию Ctrl+Shift+F9). Оверлей – отдельное окно поверх игры и не вмешивается в неё (без риска для античита). Работает в оконном и безрамочном режиме. В эксклюзивном полноэкранном режиме игра перекрывает все окна – переключите игру в «Окно без рамки». FPS берутся из RivaTuner (ставится вместе с MSI Afterburner).'),
    'Einbruch': ('Drop', 'Просадка'),
    'Einstellungen': ('Settings', 'Настройки'),
    'Einstellungen: Autostart, Ingame-Overlay, Design, Hotkeys, Warnungen': ('Settings: autostart, in-game overlay, design, hotkeys, warnings', 'Настройки: автозапуск, игровой оверлей, оформление, горячие клавиши, предупреждения'),
    'Erweitert (alle gewählten Werte inkl. Afterburner)': ('Extended (all chosen values incl. Afterburner)', 'Расширенный (все выбранные значения, вкл. Afterburner)'),
    'Es gibt nichts rückgängig zu machen.': ('There is nothing to undo.', 'Нечего отменять.'),
    'FPS und 1%-Lows': ('FPS and 1% lows', 'FPS и 1% low'),
    'Farbe der Beschriftung:': ('Label color:', 'Цвет подписей:'),
    'Farbe der Werte:': ('Value color:', 'Цвет значений:'),
    'Farbe wählen': ('Choose color', 'Выбрать цвет'),
    'Fertig. Grün = gut, Gelb = ok, Rot = schlecht. Wähle im Spiel die Region mit dem niedrigsten Ping.': ('Done. Green = good, yellow = ok, red = bad. Pick the region with the lowest ping in the game.', 'Готово. Зелёный = хорошо, жёлтый = нормально, красный = плохо. Выберите в игре регион с наименьшим пингом.'),
    'Füge hier den Code ein, den du bekommen hast (er beginnt mit TTT1:).': ('Paste the code you received here (it starts with TTT1:).', 'Вставьте сюда полученный код (он начинается с TTT1:).'),
    'GPU-/CPU-Temperatur. Grenzen einstellbar unter ⚙ › Warnungen.': ('GPU/CPU temperature. Limits under ⚙ › Warnings.', 'Температура GPU/CPU. Пороги в ⚙ › Предупреждения.'),
    'GPU-Grenze:': ('GPU limit:', 'Порог GPU:'),
    'Gaming-Einstellungen (1 Klick)': ('Gaming settings (1 click)', 'Игровые настройки (1 клик)'),
    'Gaming-Einstellungen aktiv (%d geändert). Mit „Rückgängig“ zurück.': ('Gaming settings active (%d changed). "Undo" goes back.', 'Игровые настройки включены (изменено: %d). «Отменить» вернёт всё.'),
    'Großes Fenster beim Spielstart automatisch ausblenden': ('Hide the main window automatically when a game starts', 'Скрывать главное окно при запуске игры'),
    'Großes Fenster ein/aus:': ('Main window on/off:', 'Главное окно вкл/выкл:'),
    'Größe:': ('Size:', 'Размер:'),
    'Hotkey schon von einem anderen Programm belegt: %s': ('Hotkey already used by another program: %s', 'Горячая клавиша уже занята другой программой: %s'),
    'Hotkeys': ('Hotkeys', 'Горячие клавиши'),
    'Importieren': ('Import', 'Импорт'),
    'Ingame-Overlay': ('In-game overlay', 'Игровой оверлей'),
    'Ingame-Overlay ein/aus:': ('In-game overlay on/off:', 'Игровой оверлей вкл/выкл:'),
    'Internet / Ping': ('Internet / ping', 'Интернет / пинг'),
    'Jitter': ('Jitter', 'Джиттер'),
    'Klick ins Feld und drück die Tastenkombination. Leer lassen = kein Hotkey. Die Hotkeys funktionieren auch im Spiel.': ('Click into the field and press the key combination. Empty = no hotkey. Hotkeys also work in game.', 'Щёлкните в поле и нажмите сочетание клавиш. Пусто = без клавиши. Работает и в игре.'),
    'Läuft … (ca. %d s)': ('Running … (about %d s)', 'Выполняется … (около %d с)'),
    'Misst je Ziel 20× Ping, Paketverlust und Jitter. Fortnite, VALORANT, Apex und viele andere Spiele laufen in diesen AWS-Rechenzentren. Die Spielserver selbst antworten nicht auf Ping, darum ist das ein guter Näherungswert. Wenn ICMP blockiert ist, wird der Verbindungsaufbau (TCP) gemessen – der ist etwas höher.': ('Measures ping, packet loss and jitter 20× per target. Fortnite, VALORANT, Apex and many other games run in these AWS data centers. The game servers themselves do not answer pings, so this is a good approximation. If ICMP is blocked, the connection setup (TCP) is measured – slightly higher.', 'Измеряет пинг, потери и джиттер 20 раз для каждой цели. Fortnite, VALORANT, Apex и многие другие игры работают в этих дата-центрах AWS. Сами игровые серверы не отвечают на пинг, поэтому это хорошее приближение. Если ICMP заблокирован, измеряется установка соединения (TCP) – чуть выше.'),
    'Netzwerk-Check': ('Network check', 'Проверка сети'),
    'Position (großes Fenster):': ('Position (main window):', 'Положение (главное окно):'),
    'Profil als Text-Code in die Zwischenablage kopieren (zum Einfügen in Discord, WhatsApp …).': ('Copy the profile as a text code to the clipboard (to paste into Discord, WhatsApp …).', 'Скопировать профиль как текстовый код (для вставки в Discord, WhatsApp …).'),
    'Profil aus einem Code laden, den dir ein Freund geschickt hat.': ('Load a profile from a code a friend sent you.', 'Загрузить профиль из кода, присланного другом.'),
    'Profil nicht angewendet: %s': ('Profile not applied: %s', 'Профиль не применён: %s'),
    'Profil „%s“ für %s angewendet (%d Dateien).': ('Profile "%s" for %s applied (%d files).', 'Профиль «%s» для %s применён (файлов: %d).'),
    'Profil-Code': ('Profile code', 'Код профиля'),
    'RivaTuner/Afterburner nicht gestartet': ('RivaTuner/Afterburner not running', 'RivaTuner/Afterburner не запущен'),
    'Rückgängig': ('Undo', 'Отменить'),
    'Schaltet Windows-Spielmodus, Höchstleistung, Game-DVR aus, Hintergrund-Apps aus und den TimeTaskTweak-Spielmodus ein. Der vorherige Zustand wird gesichert.': ('Turns on Windows Game Mode, high performance, Game DVR off, background apps off and the TimeTaskTweak game mode. The previous state is backed up.', 'Включает игровой режим Windows, высокую производительность, отключает Game DVR и фоновые приложения, включает игровой режим TimeTaskTweak. Прежнее состояние сохраняется.'),
    'Sensitivity-Umrechner': ('Sensitivity converter', 'Конвертер чувствительности'),
    'Setting-Locker-Profil %d:': ('Setting Locker profile %d:', 'Профиль Setting Locker %d:'),
    'Spiel: %s · Einbrüche: %d': ('Game: %s · drops: %d', 'Игра: %s · просадки: %d'),
    'Spielmodus ein/aus:': ('Game mode on/off:', 'Игровой режим вкл/выкл:'),
    'Spielmodus: %s': ('Game mode: %s', 'Игровой режим: %s'),
    'Standard': ('Default', 'По умолчанию'),
    'Standard (Programm, FPS, Ping, Maus, Tastatur)': ('Standard (program, FPS, ping, mouse, keyboard)', 'Стандартный (программа, FPS, пинг, мышь, клавиатура)'),
    'Stattdessen Ingame-Overlay einblenden': ('Show the in-game overlay instead', 'Вместо него показывать игровой оверлей'),
    'Stellt den Zustand von vor dem Klick auf Gaming-Einstellungen wieder her.': ('Restores the state from before clicking Gaming settings.', 'Восстанавливает состояние до нажатия «Игровые настройки».'),
    'Temperatur': ('Temperature', 'Температура'),
    'Temperatur-Warnung: %s': ('Temperature warning: %s', 'Предупреждение о температуре: %s'),
    'Temperatur:': ('Temperature:', 'Температура:'),
    'Temperaturen kommen aus MSI Afterburner. Ohne Afterburner wird bei NVIDIA-Karten die GPU-Temperatur über den Treiber gelesen.': ('Temperatures come from MSI Afterburner. Without Afterburner, the GPU temperature of NVIDIA cards is read from the driver.', 'Температуры берутся из MSI Afterburner. Без Afterburner температура видеокарт NVIDIA читается из драйвера.'),
    'Test starten': ('Start test', 'Начать тест'),
    'Umfang:': ('Content:', 'Объём:'),
    'Umgerechnet wird die Hüftfeuer-Empfindlichkeit (ohne Zielen/Scope), bei gleicher DPI. Fortnite: Wert des Sensitivity-Sliders in %. Rainbow Six Siege: mit Standard-Multiplikator 0,02.': ('Converts hip-fire sensitivity (no aiming/scope) at the same DPI. Fortnite: value of the sensitivity slider in %. Rainbow Six Siege: with default multiplier 0.02.', 'Пересчитывается чувствительность от бедра (без прицела) при том же DPI. Fortnite: значение ползунка в %. Rainbow Six Siege: со стандартным множителем 0,02.'),
    'Verlust': ('Loss', 'Потери'),
    'Von Spiel:': ('From game:', 'Из игры:'),
    'Vorheriger Zustand wiederhergestellt (%d geändert).': ('Previous state restored (%d changed).', 'Прежнее состояние восстановлено (изменено: %d).'),
    'Warnungen': ('Warnings', 'Предупреждения'),
    'Werkzeuge: Latenz-Verlauf, Netzwerk-Check, Sensitivity-Umrechner': ('Tools: latency history, network check, sensitivity converter', 'Инструменты: история задержек, проверка сети, конвертер чувствительности'),
    'Ziel': ('Target', 'Цель'),
    'Zu heiß! Lüftung/Staub prüfen oder Grafik runterdrehen.': ('Too hot! Check airflow/dust or lower the graphics.', 'Слишком горячо! Проверьте охлаждение/пыль или снизьте графику.'),
    'cm pro 360°:': ('cm per 360°:', 'см на 360°:'),
    'frei (wo du es hinziehst)': ('free (where you drag it)', 'свободно (куда перетащите)'),
    'gut': ('good', 'хорошо'),
    'kein Spiel erkannt': ('no game detected', 'игра не обнаружена'),
    'keine Daten (MSI Afterburner starten)': ('no data (start MSI Afterburner)', 'нет данных (запустите MSI Afterburner)'),
    'nicht erreichbar': ('unreachable', 'недоступно'),
    'oben links': ('top left', 'сверху слева'),
    'oben rechts': ('top right', 'сверху справа'),
    'ok': ('ok', 'нормально'),
    'schlecht': ('bad', 'плохо'),
    'unten links': ('bottom left', 'снизу слева'),
    'unten rechts': ('bottom right', 'снизу справа'),
    'kein 3D-Programm': ('no 3D program', 'нет 3D-программы'),
    'RivaTuner nicht gestartet': ('RivaTuner not running', 'RivaTuner не запущен'),
    'Verzögerung Ø %.1f ms': ('delay avg %.1f ms', 'задержка ср. %.1f мс'),
    '%s: keine TCP-Verbindung → Internet': ('%s: no TCP connection → internet', '%s: нет TCP-соединения → интернет'),
    'Automatisch: Programm im Vordergrund': ('Automatic: program in the foreground', 'Автоматически: программа на переднем плане'),
    'Afterburner und RivaTuner mit TimeTaskTweak starten': ('Start Afterburner and RivaTuner with TimeTaskTweak', 'Запускать Afterburner и RivaTuner вместе с TimeTaskTweak'),
    'Fertig! MSI Afterburner: %s · RivaTuner: %s.': ('Done! MSI Afterburner: %s · RivaTuner: %s.', 'Готово! MSI Afterburner: %s · RivaTuner: %s.'),
    'Fertig.': ('Done.', 'Готово.'),
    'Für FPS, 1%-Lows, Temperaturen und GPU-Werte braucht TimeTaskTweak MSI Afterburner und RivaTuner (kostenlos). Jetzt einrichten? TimeTaskTweak öffnet die offizielle MSI-Seite und führt dich Schritt für Schritt durch.': ('For FPS, 1% lows, temperatures and GPU values TimeTaskTweak needs MSI Afterburner and RivaTuner (free). Set up now? TimeTaskTweak opens the official MSI page and guides you step by step.', 'Для FPS, 1% low, температур и данных GPU TimeTaskTweak нужны MSI Afterburner и RivaTuner (бесплатно). Установить сейчас? TimeTaskTweak откроет официальную страницу MSI и проведёт вас по шагам.'),
    'Hinweis: Der automatische Start ohne Windows-Abfrage konnte nicht vollständig eingerichtet werden.': ('Note: automatic start without the Windows prompt could not be fully set up.', 'Примечание: автозапуск без запроса Windows настроить полностью не удалось.'),
    'Jetzt einrichten': ('Set up now', 'Установить сейчас'),
    'MSI Afterburner + RivaTuner einrichten': ('Set up MSI Afterburner + RivaTuner', 'Установка MSI Afterburner + RivaTuner'),
    'Nicht mehr fragen': ("Don't ask again", 'Больше не спрашивать'),
    'Richte automatischen Start ein …': ('Setting up automatic start …', 'Настройка автозапуска …'),
    'Takt, Power-Limit und Lüfterkurve stellst du in Afterburner ein und speicherst sie dort als Profil 1–5. TimeTaskTweak lädt dieses Profil dann bei jedem Start.\nNach „einrichten“ starten Afterburner und RivaTuner ohne Windows-Abfrage. Nur das Laden eines Profils fragt Windows weiterhin nach (Afterburner braucht Adminrechte).': ('Set clock, power limit and fan curve in Afterburner and save them there as profile 1–5. TimeTaskTweak then loads this profile on every start.\nAfter "set up", Afterburner and RivaTuner start without the Windows prompt. Only loading a profile still asks Windows (Afterburner needs admin rights).', 'Частоты, лимит мощности и кривую вентилятора задайте в Afterburner и сохраните как профиль 1–5. TimeTaskTweak загружает этот профиль при каждом запуске.\nПосле «установки» Afterburner и RivaTuner запускаются без запроса Windows. Только загрузка профиля по-прежнему вызывает запрос (Afterburner нужны права администратора).'),
    'fehlt': ('missing', 'отсутствует'),
    'installiert': ('installed', 'установлен'),
    'Afterburner + RivaTuner einrichten': ('Set up Afterburner + RivaTuner', 'Установить Afterburner + RivaTuner'),
    'Führt durch die Installation von der offiziellen MSI-Seite (falls nötig) und richtet den Start ohne Windows-Abfrage ein.': ('Guides you through installing from the official MSI page (if needed) and sets up starting without the Windows prompt.', 'Проводит через установку с официальной страницы MSI (при необходимости) и настраивает запуск без запроса Windows.'),
    'TimeTaskTweak braucht MSI Afterburner und RivaTuner für FPS, 1%-Lows, Temperaturen und GPU-Werte. Beide sind kostenlos und kommen direkt von MSI.': ('TimeTaskTweak needs MSI Afterburner and RivaTuner for FPS, 1% lows, temperatures and GPU values. Both are free and come directly from MSI.', 'TimeTaskTweak нужны MSI Afterburner и RivaTuner для FPS, 1% low, температур и данных GPU. Оба бесплатны и загружаются напрямую с сайта MSI.'),
    'Offizielle MSI-Seite öffnen': ('Open official MSI page', 'Открыть официальную страницу MSI'),
    'Ohne RivaTuner fertigstellen': ('Finish without RivaTuner', 'Завершить без RivaTuner'),
    'Auf der MSI-Seite „Download Afterburner“ klicken und die ZIP-Datei speichern.': ('On the MSI page click "Download Afterburner" and save the ZIP file.', 'На странице MSI нажмите «Download Afterburner» и сохраните ZIP-файл.'),
    'ZIP öffnen und <b>MSIAfterburnerSetup.exe</b> starten, Windows-Abfrage mit „Ja“ bestätigen.': ('Open the ZIP and run <b>MSIAfterburnerSetup.exe</b>, confirm the Windows prompt with "Yes".', 'Откройте ZIP и запустите <b>MSIAfterburnerSetup.exe</b>, подтвердите запрос Windows кнопкой «Да».'),
    'Im Setup immer „Weiter“ klicken. <b>Wichtig: „RivaTuner Statistics Server“ angehakt lassen</b> – danach startet das RivaTuner-Setup, auch dort „Weiter“.': ('Click "Next" throughout the setup. <b>Important: keep "RivaTuner Statistics Server" ticked</b> – then the RivaTuner setup starts, click "Next" there too.', 'В установщике нажимайте «Далее». <b>Важно: оставьте отмеченным «RivaTuner Statistics Server»</b> – затем запустится установщик RivaTuner, там тоже «Далее».'),
    'Fertig – TimeTaskTweak erkennt die Installation von selbst und richtet den automatischen Start ein.': ('Done – TimeTaskTweak detects the installation by itself and sets up the automatic start.', 'Готово – TimeTaskTweak сам обнаружит установку и настроит автозапуск.'),
    'Warte auf die Installation …': ('Waiting for the installation …', 'Ожидание установки …'),
    'Afterburner ist installiert, RivaTuner fehlt noch. Falls du es im Setup abgewählt hast: Afterburner-Setup noch einmal starten und „RivaTuner Statistics Server“ anhaken.': ('Afterburner is installed, RivaTuner is still missing. If you unticked it in the setup: run the Afterburner setup again and tick "RivaTuner Statistics Server".', 'Afterburner установлен, RivaTuner пока нет. Если вы сняли отметку в установщике: запустите установщик Afterburner ещё раз и отметьте «RivaTuner Statistics Server».'),
    'Beide starten ab jetzt automatisch mit TimeTaskTweak.': ('Both now start automatically with TimeTaskTweak.', 'Теперь оба запускаются автоматически вместе с TimeTaskTweak.'),
    'Afterburner startet ab jetzt automatisch mit TimeTaskTweak. Ohne RivaTuner gibt es keine FPS-Werte.': (
        'Afterburner now starts automatically with TimeTaskTweak. Without RivaTuner there are no FPS values.',
        'Теперь Afterburner запускается автоматически вместе с TimeTaskTweak. Без RivaTuner значений FPS не будет.'),
    'Ingame-Overlay: %s': ('In-game overlay: %s', 'Игровой оверлей: %s'),
    '– kein Profil –': ('– no profile –', '– без профиля –'),
    'Hintergrund-Apps aus': ('Background apps off', 'Фоновые приложения выкл.'),
    'Store-Apps dürfen nicht im Hintergrund laufen (Windows-Einstellung)': ('Store apps may not run in the background (Windows setting)', 'Приложениям Store запрещено работать в фоне (настройка Windows)'),
    'Fortnite (Slider in %)': ('Fortnite (slider in %)', 'Fortnite (ползунок в %)'),
    'Rainbow Six Siege (Multiplikator 0,02)': ('Rainbow Six Siege (multiplier 0.02)', 'Rainbow Six Siege (множитель 0,02)'),
})

def tr(text):
    """Übersetzt einen deutschen Text in die gewählte Sprache (Fallback: Deutsch)."""
    if LANG == "de":
        return text
    pair = TR.get(text)
    if not pair:
        return text
    return pair[0] if LANG == "en" else pair[1]


def _conn_label(name, count):
    if LANG == "ru":
        return "%s  ·  соединений: %d" % (name, count)
    if LANG == "en":
        return "%s  ·  %d connection%s" % (name, count, "" if count == 1 else "s")
    return "%s  ·  %d Verbindung%s" % (name, count, "" if count == 1 else "en")

# ---------------------------------------------------------------------------
# WinAPI-Grundlagen
# ---------------------------------------------------------------------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
        ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
        ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR),
    ]


user32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
user32.CreateWindowExW.restype = wt.HWND
user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wt.ATOM
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.PeekMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT]
user32.PeekMessageW.restype = wt.BOOL
user32.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
user32.DispatchMessageW.restype = LRESULT
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostMessageW.restype = wt.BOOL
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.DestroyWindow.argtypes = [wt.HWND]
user32.SystemParametersInfoW.argtypes = [wt.UINT, wt.UINT, ctypes.c_void_p, wt.UINT]
user32.SystemParametersInfoW.restype = wt.BOOL
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HINSTANCE

WM_INPUT = 0x00FF
WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
RIDEV_INPUTSINK = 0x00000100
RID_INPUT = 0x10000003
WS_POPUP = 0x80000000


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [("usUsagePage", wt.USHORT), ("usUsage", wt.USHORT),
                ("dwFlags", wt.DWORD), ("hwndTarget", wt.HWND)]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [("dwType", wt.DWORD), ("dwSize", wt.DWORD),
                ("hDevice", wt.HANDLE), ("wParam", wt.WPARAM)]


class RAWMOUSE(ctypes.Structure):
    _fields_ = [("usFlags", wt.USHORT), ("ulButtons", wt.ULONG),
                ("ulRawButtons", wt.ULONG), ("lLastX", wt.LONG),
                ("lLastY", wt.LONG), ("ulExtraInformation", wt.ULONG)]


class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [("MakeCode", wt.USHORT), ("Flags", wt.USHORT),
                ("Reserved", wt.USHORT), ("VKey", wt.USHORT),
                ("Message", wt.UINT), ("ExtraInformation", wt.ULONG)]


class _RAWDATA(ctypes.Union):
    _fields_ = [("mouse", RAWMOUSE), ("keyboard", RAWKEYBOARD)]


class RAWINPUT(ctypes.Structure):
    _fields_ = [("header", RAWINPUTHEADER), ("data", _RAWDATA)]


user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), wt.UINT, wt.UINT]
user32.RegisterRawInputDevices.restype = wt.BOOL
user32.GetRawInputData.argtypes = [ctypes.c_void_p, wt.UINT, ctypes.c_void_p,
                                   ctypes.POINTER(wt.UINT), wt.UINT]
user32.GetRawInputData.restype = wt.UINT


# ---------------------------------------------------------------------------
# Maus-/Tastatur-Messung (Raw Input)
# ---------------------------------------------------------------------------
def _device_vidpid(hdev):
    """'046D:C08B' aus dem Gerätepfad (leer, wenn nicht ermittelbar)."""
    return _vidpid_from_path(_device_path(hdev))


def _vidpid_from_path(path):
    # USB: ...VID_046D&PID_C08B...  Bluetooth LE: ..._VID&02046D_PID&B023... (02/01 = Herkunft der ID)
    m = re.search(r"VID_([0-9A-F]{4}).*?PID_([0-9A-F]{4})", path) or \
        re.search(r"VID&(?:0[0-9A-F])?([0-9A-F]{4})(?![0-9A-F]).*?PID&([0-9A-F]{4})", path)
    return "%s:%s" % (m.group(1), m.group(2)) if m else ""


# Übliche Abfrageraten von Mäusen. Liegt die Messung nah dran, wird auf diesen Wert gerundet.
_MOUSE_RATES = (125, 250, 500, 1000, 2000, 4000, 8000)


def _snap_rate(hz):
    for r in _MOUSE_RATES:
        if abs(hz - r) <= r * 0.1:
            return float(r)
    return None


def _estimate_poll_hz(ts):
    """Abfragerate (Hz) aus den Zeitstempeln (ns, aufsteigend) der Bewegungsberichte EINER Maus.

    Zwei Messungen werden kombiniert:
    - Zählung: wie viele Berichte fallen in ein Zeitfenster. Stimmt immer, auch wenn Windows/
      Python die Nachrichten verzögert oder gebündelt verarbeitet (langsamere/ausgelastete PCs).
      Bei langsamer Bewegung meldet die Maus aber nicht bei jeder Abfrage -> eher zu niedrig.
    - Abstände (wie bis V6.6): die schnellsten Abstände zwischen zwei Berichten. Genau, solange
      die Verarbeitung pünktlich ist; schwankt sie, kommen zu hohe Werte heraus (z. B. 1346 Hz
      statt 1000 Hz). Das war der Fehler auf anderen PCs.
    Der Abstandswert gilt nur, wenn er eine übliche Rate trifft und die Zählung dazu passt."""
    hz_c = _count_poll_hz(ts)
    if not hz_c:
        return None
    tail = ts[-2000:]
    d = sorted(x for x in ((b - a) / 1e6 for a, b in zip(tail, tail[1:])) if 0.1 < x <= 50.0)
    if len(d) >= 8:
        fast = statistics.median(d[:max(4, len(d) // 3)])
        s_i = _snap_rate(1000.0 / fast) if fast > 0 else None
        if s_i and s_i * 0.85 <= hz_c <= s_i * 1.15:
            return s_i
        if s_i and s_i * 0.25 <= hz_c < s_i * 0.85:
            # Zählung deutlich niedriger: langsame Bewegung (Maus lässt Abfragen aus) oder
            # unpünktliche Verarbeitung? Bei langsamer Bewegung liegen die Abstände sauber auf
            # Vielfachen des Takts, bei Verarbeitungs-Schwankungen sind sie zufällig verteilt.
            p = 1000.0 / s_i
            near = [x for x in d if x <= 10 * p]
            hit = sum(1 for x in near if round(x / p) >= 1 and abs(x - round(x / p) * p) <= 0.2 * p)
            if len(near) >= 8 and hit >= 0.7 * len(near):
                return s_i
    return _snap_rate(hz_c) or _round_up_rate(hz_c) or hz_c


def _round_up_rate(hz):
    """V6.7.3: Bei 4000/8000 Hz lässt der Sensor bei normaler Bewegung viele Abfragen aus, die Zählung
    landet dann zwischen zwei üblichen Raten (z. B. 5700 Hz). Mehr Berichte, als die Maus abgefragt
    wird, kann es nicht geben: liegt die Zählung deutlich über einer Rate, ist es die nächsthöhere."""
    lower = 0.0
    for r in _MOUSE_RATES:
        if hz <= r:
            return float(r) if hz > lower * 1.15 else None
        lower = r
    return None


def _count_poll_hz(ts, win_ns=200_000_000, step_ns=20_000_000):
    """Berichte pro Sekunde aus Zeitfenstern; Fenster mit Pausen (langsame Bewegung) liefern
    weniger, daher ein oberes Quantil der Fenster (nicht das Maximum)."""
    n = len(ts)
    if n < 8:
        return None
    rates = []
    for win in (win_ns, win_ns // 2):           # kurzer Wisch: zur Not 100-ms-Fenster
        need = int(win * 0.9)
        s = ts[0]
        last_start = ts[-1] - need
        while s <= last_start:
            i = bisect.bisect_left(ts, s)
            j = bisect.bisect_right(ts, ts[i] + win) - 1
            span = ts[j] - ts[i]
            if j - i >= 6 and span >= need:
                rates.append((j - i) * 1e9 / span)
            s = ts[i] + step_ns
        if len(rates) >= 3:
            break
    if not rates:
        return None
    rates.sort()
    return rates[min(len(rates) - 1, int(len(rates) * 0.7))]


def _estimate_key_hz(d):
    """Abfragerate einer Tastatur aus den Abständen (ms) zwischen echten Tastenereignissen
    (Drücken/Loslassen verschiedener Tasten, ohne automatische Wiederholung).

    V6.7: Eine Tastatur meldet nur bei Änderungen. Die Abstände zwischen zwei Ereignissen sind daher
    Vielfache des Abfragetakts, der Rest ist Zufall (wann man die Tasten drückt). Bis V6.6 wurde der
    Median der kürzeren Hälfte genommen, das maß vor allem die eigene Tipp-Geschwindigkeit und
    schwankte von PC zu PC. Jetzt wird der Takt gesucht, auf dessen Vielfache die Abstände fallen:
    die niedrigste übliche Rate, bei der das für die meisten Abstände stimmt.
    Gelingt das nicht (stark schwankende Verarbeitung, zu wenige knappe Abstände), dient der kürzeste
    sichere Abstand als Untergrenze: zwei Berichte können nie näher beieinander liegen als ein Takt.
    Rückgabe: (Hz, sicher) bzw. (None, False)."""
    d = sorted(x for x in d if 0.3 < x <= 40.0)
    if len(d) < 10:
        return None, False
    # Zwei Berichte liegen nie näher als ein Takt: der (fast) kürzeste Abstand begrenzt die Rate nach unten.
    low = d[int(len(d) * 0.1)]
    lb = 1000.0 / (low * 1.3)
    for r in _MOUSE_RATES:
        if r < lb:
            continue
        p = 1000.0 / r
        k = [x for x in d if x <= 12 * p + 0.5]
        if len(k) < 10:
            continue
        hit = sum(1 for x in k if round(x / p) >= 1 and abs(x - round(x / p) * p) <= 0.2 * p)
        if hit >= 0.75 * len(k):
            return float(r), True
    for r in _MOUSE_RATES:                            # kein klarer Takt: Untergrenze ("mindestens")
        if r >= 1000.0 / low * 0.9:
            return float(r), False
    return float(_MOUSE_RATES[-1]), False


def _device_path(hdev):
    try:
        RIDI_DEVICENAME = 0x20000007
        n = wt.UINT(0)
        h = ctypes.c_void_p(hdev)
        user32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, None, ctypes.byref(n))
        if not n.value:
            return ""
        buf = ctypes.create_unicode_buffer(n.value + 2)
        user32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, buf, ctypes.byref(n))
        return buf.value.upper()
    except Exception:
        return ""


def _device_conn_type(hdev):
    """Verbindungsart eines Raw-Input-Geräts aus dem Gerätepfad (USB / Bluetooth / intern)."""
    return _conn_from_path(_device_path(hdev))


def _conn_from_path(path):
    path = (path or "").upper()
    if "BTHENUM" in path or "BTHLE" in path or "00001124-0000-1000-8000-00805F9B34FB" in path \
            or "{00001812-" in path:
        return "Bluetooth"
    if "VID_" in path or "VID&" in path:
        return "USB"
    if "ACPI" in path or "PNP0303" in path or "I8042" in path:
        return tr("intern / PS/2")
    return ""


# ---------------------------------------------------------------------------
# V6.7.2: Abfragerate direkt aus dem USB-Gerät
# ---------------------------------------------------------------------------
# Eine Tastatur meldet nur, wenn sich etwas ändert. Den Takt aus Tipp-Abständen zu schätzen klappt nur,
# wenn man mehrere Tasten fast gleichzeitig drückt, und hängt von PC, Tippweise und Tastatur ab.
# Bei USB-Geräten (auch Funk-Empfängern) steht der Takt, mit dem Windows das Gerät abfragt, im
# Endpunkt-Deskriptor (bInterval). Den liest TimeTaskTweak ohne Adminrechte über den USB-Hub aus:
# genau, sofort und ohne dass man tippen muss.
_cm = ctypes.WinDLL("cfgmgr32")
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_cm.CM_Locate_DevNodeW.argtypes = [ctypes.POINTER(wt.DWORD), wt.LPCWSTR, wt.ULONG]
_cm.CM_Get_Parent.argtypes = [ctypes.POINTER(wt.DWORD), wt.DWORD, wt.ULONG]
_cm.CM_Get_Device_IDW.argtypes = [wt.DWORD, wt.LPWSTR, wt.ULONG, wt.ULONG]
_cm.CM_Get_DevNode_Registry_PropertyW.argtypes = [wt.DWORD, wt.ULONG, ctypes.POINTER(wt.ULONG), ctypes.c_void_p,
                                                   ctypes.POINTER(wt.ULONG), wt.ULONG]
_cm.CM_Get_Device_Interface_List_SizeW.argtypes = [ctypes.POINTER(wt.ULONG), ctypes.c_void_p, wt.LPCWSTR, wt.ULONG]
_cm.CM_Get_Device_Interface_ListW.argtypes = [ctypes.c_void_p, wt.LPCWSTR, wt.LPWSTR, wt.ULONG, wt.ULONG]
_k32.CreateFileW.restype = ctypes.c_void_p
_k32.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.c_void_p]
_k32.DeviceIoControl.argtypes = [ctypes.c_void_p, wt.DWORD, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p, wt.DWORD,
                                 ctypes.POINTER(wt.DWORD), ctypes.c_void_p]
_k32.CloseHandle.argtypes = [ctypes.c_void_p]
_GUID_USB_HUB = (ctypes.c_ubyte * 16).from_buffer_copy(
    struct.pack("<IHH8B", 0xF18A0E88, 0xC30C, 0x11D0, 0x88, 0x15, 0x00, 0xA0, 0xC9, 0x06, 0xBE, 0xD8))
_USB_SPEED = {0: "Low-Speed", 1: "Full-Speed", 2: "High-Speed", 3: "SuperSpeed"}
_usb_cache = {}
_usb_lock = threading.Lock()


def _instance_id_from_path(path):
    r"""'\\?\HID#VID_1B1C&PID_2B07&MI_00&COL01#9&15DBEFDF&0&0000#{GUID}' -> 'HID\VID_...\9&15DBEFDF&0&0000'"""
    p = path[4:] if path.startswith("\\\\?\\") or path.startswith("\\??\\") else path
    parts = p.split("#")
    return "\\".join(parts[:3]) if len(parts) >= 3 else ""


def _cm_node(iid):
    d = wt.DWORD()
    return d.value if iid and _cm.CM_Locate_DevNodeW(ctypes.byref(d), iid, 0) == 0 else None


def _cm_parent(dn):
    p = wt.DWORD()
    return p.value if _cm.CM_Get_Parent(ctypes.byref(p), dn, 0) == 0 else None


def _cm_id(dn):
    b = ctypes.create_unicode_buffer(512)
    return b.value.upper() if _cm.CM_Get_Device_IDW(dn, b, 512, 0) == 0 else ""


def _device_group(path):
    """Ein physisches Gerät meldet sich oft über mehrere HID-Kanäle (z. B. 6-Tasten- und N-Tasten-Kanal
    einer Gaming-Tastatur). Schlüssel = gemeinsames übergeordnetes Gerät, damit alle Kanäle zusammen zählen."""
    try:
        dn = _cm_node(_instance_id_from_path(path))
        par = _cm_parent(dn) if dn else None
        if par:
            pid = _cm_id(par)
            if pid and not pid.startswith("HTREE"):
                return pid
    except Exception:
        pass
    return re.sub(r"&COL[0-9A-F]{2}", "", path.upper())


def _usb_poll_info(path):
    """{'hz', 'speed', 'boot_kb'} aus dem USB-Deskriptor des Geräts zu einem Raw-Input-Pfad, sonst None
    (Bluetooth, PS/2, virtuelle Geräte, Hub nicht lesbar). Ergebnis wird je Pfad gemerkt."""
    with _usb_lock:
        if path in _usb_cache:
            return _usb_cache[path]
    info = None
    try:
        info = _usb_poll_info_uncached(path)
    except Exception:
        info = None
    with _usb_lock:
        _usb_cache[path] = info
    return info


def _usb_poll_info_uncached(path):
    iid = _instance_id_from_path(path)
    m = re.search(r"MI_([0-9A-F]{2})", iid.upper())
    want_if = int(m.group(1), 16) if m else None
    dn = _cm_node(iid)
    usbdev = hub = None
    while dn:
        did = _cm_id(dn)
        if did.startswith("USB\\") and "MI_" not in did:
            usbdev, hub = dn, _cm_parent(dn)
            break
        dn = _cm_parent(dn)
    if not usbdev or not hub:
        return None
    port = wt.DWORD()
    n = wt.ULONG(4)
    if _cm.CM_Get_DevNode_Registry_PropertyW(usbdev, 0x1D, None, ctypes.byref(port), ctypes.byref(n), 0) != 0:
        return None                                   # CM_DRP_ADDRESS = Anschluss am Hub
    hub_id = _cm_id(hub)
    sz = wt.ULONG()
    if _cm.CM_Get_Device_Interface_List_SizeW(ctypes.byref(sz), _GUID_USB_HUB, hub_id, 0) != 0 or sz.value < 2:
        return None
    lst = ctypes.create_unicode_buffer(sz.value + 1)
    if _cm.CM_Get_Device_Interface_ListW(_GUID_USB_HUB, hub_id, lst, sz.value, 0) != 0 or not lst.value:
        return None
    h = _k32.CreateFileW(lst.value, 0x40000000, 0x2, None, 3, 0, None)
    if not h or h == ctypes.c_void_p(-1).value:
        return None
    try:
        ret = wt.DWORD()
        ci = ctypes.create_string_buffer(2048)
        struct.pack_into("<I", ci, 0, port.value)
        if not _k32.DeviceIoControl(h, 0x220448, ci, len(ci), ci, len(ci), ctypes.byref(ret), None):
            return None                               # IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX
        speed = ci.raw[23]
        req = ctypes.create_string_buffer(12 + 4096)
        struct.pack_into("<IBBHHH", req, 0, port.value, 0x80, 6, 0x0200, 0, 4096)
        ret2 = wt.DWORD()
        if not _k32.DeviceIoControl(h, 0x220410, req, len(req), req, len(req), ctypes.byref(ret2), None):
            return None                               # IOCTL_USB_GET_DESCRIPTOR_FROM_NODE_CONNECTION
        cfg = req.raw[12:ret2.value]
    finally:
        _k32.CloseHandle(h)
    # Konfigurations-Deskriptor durchgehen: Schnittstellen (Typ 4) und ihre Endpunkte (Typ 5)
    ifaces = {}
    cur = None
    i = 0
    while i + 2 <= len(cfg):
        ln, typ = cfg[i], cfg[i + 1]
        if ln < 2:
            break
        if typ == 4 and ln >= 9:
            cur = (cfg[i + 2], cfg[i + 3])            # Nummer, Alternative
            ifaces.setdefault(cur, {"cls": cfg[i + 5], "sub": cfg[i + 6], "proto": cfg[i + 7], "ep": []})
        elif typ == 5 and ln >= 7 and cur is not None:
            addr, attr, bint = cfg[i + 2], cfg[i + 3], cfg[i + 6]
            if addr & 0x80 and attr & 3 == 3:         # Interrupt-IN
                ifaces[cur]["ep"].append(bint)
        i += ln
    cands = [(k, v) for k, v in ifaces.items() if k[1] == 0 and v["ep"] and v["cls"] == 3]
    if want_if is not None:
        cands = [(k, v) for k, v in cands if k[0] == want_if] or cands
    if not cands:
        return None
    _, iface = cands[0]
    bint = max(1, iface["ep"][0])
    if speed >= 2:                                    # High/SuperSpeed: 2^(b-1) x 125 µs
        hz = 8000.0 / (1 << min(15, bint - 1))
    else:                                             # Low/Full-Speed: ms, Windows rundet auf 2er-Potenz ab
        p = 1
        while p * 2 <= min(bint, 32):
            p *= 2
        if speed == 0:
            p = max(p, 8)
        hz = 1000.0 / p
    return {"hz": hz, "speed": _USB_SPEED.get(speed, ""),
            "boot_kb": iface["sub"] == 1 and iface["proto"] == 1}


def _raw_keyboards():
    """Pfade aller Raw-Input-Tastaturen (ohne virtuelle Geräte ohne Hersteller-ID)."""
    class RIDL(ctypes.Structure):
        _fields_ = [("h", ctypes.c_void_p), ("t", wt.DWORD)]
    out = []
    try:
        n = wt.UINT(0)
        user32.GetRawInputDeviceList(None, ctypes.byref(n), ctypes.sizeof(RIDL))
        arr = (RIDL * (n.value + 4))()
        n = wt.UINT(n.value + 4)
        cnt = user32.GetRawInputDeviceList(arr, ctypes.byref(n), ctypes.sizeof(RIDL))
        for d in arr[:max(0, cnt)]:
            if d.t == 1:
                p = _device_path(d.h or 0)
                if "VID_" in p or "VID&" in p:
                    out.append(p)
    except Exception:
        pass
    return out


_unpack_from = struct.unpack_from


def _fmt_ms(ms, digits):
    """V6.7.3: Bei 4000/8000 Hz (0,25/0,125 ms) reichen zwei Nachkommastellen nicht mehr."""
    if ms < 0.5:
        return "%.3f ms" % ms
    if ms < 1:
        return "%.2f ms" % ms
    return ("%%.%df ms" % digits) % ms


class InputMonitor:
    """Misst per Raw Input die Abstände zwischen Maus-Bewegungsberichten
    (≈ Polling-Intervall) und zwischen Tastenereignissen."""

    def __init__(self):
        self.lock = threading.Lock()
        self.mouse = {}                  # hDevice -> deque[zeitstempel_ns der Bewegungsberichte]
        self.keys = deque(maxlen=300)    # Takt: Abstände < 20 ms (mehrere Tasten zugleich)
        self.downs = deque(maxlen=300)   # Tipp-Abstände nur zwischen Tastendrücken
        self._last_down = None
        self._last = {}
        self._last_mouse = {}            # hDevice -> Zeit der letzten Bewegung
        self._last_key = None
        self.kdev = {}                   # hDevice -> deque[(zeit_ns, abstand_ms)]
        self._last_kt = {}               # hDevice -> Zeit des letzten Tastenereignisses
        self._kconn = {}                 # hDevice -> Verbindungsart
        self._kheld = {}                 # Gerät -> gerade gedrückte Tasten (Wiederholungen erkennen)
        self._kgrp = {}                  # hDevice -> physisches Gerät (alle HID-Kanäle einer Tastatur)
        self._kpath = {}                 # physisches Gerät -> Gerätepfad (für den USB-Deskriptor)
        self._kb_list = (0.0, [])        # (Zeit, Pfade) der angeschlossenen Tastaturen
        self._mconn = {}                 # hDevice -> (Verbindungsart, VID:PID)
        self._sensor = None              # hDevice der Maus, die gerade gemessen wird
        self._mhist = deque()            # (zeit_ns, schätzwert_ms) der letzten 10 s
        self._btn = 0                    # Maske der gerade gedrückten Maustasten
        self._btn_time = 0               # Zeit des letzten Tastenereignisses
        self.evlog = deque(maxlen=100000) # (t, dev, flags, dx, dy, btn) für die Diagnose (10 s bei 8000 Hz)
        self._hwnd = None
        self._thread = None
        self.error = None
        self._buf = ctypes.create_string_buffer(512)
        self._raw = memoryview(self._buf).cast("B")
        self._size = wt.UINT(512)
        self._psize = ctypes.byref(self._size)
        self._getrid = user32.GetRawInputData
        self._mask = (1 << (ctypes.sizeof(ctypes.c_void_p) * 8)) - 1
        self._proc = WNDPROC(self._wndproc)

    def start(self):
        # Python wechselt sonst nur alle 5 ms zwischen Threads: auf ausgelasteten PCs stauen sich
        # die Mausberichte in der Zeit und kommen gebündelt an. 1 ms hält den Mess-Thread nah dran.
        try:
            if sys.getswitchinterval() > 0.001:
                sys.setswitchinterval(0.001)
        except Exception:
            pass
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        if self._hwnd:
            user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)

    def reset(self):
        with self.lock:
            self.mouse = {}
            self._mhist.clear()
            self._btn = 0
            self.keys.clear()
            self.downs.clear()
            self._last_down = None
            self._last_mouse = {}
            self._last_key = None
            self.kdev = {}
            self._kheld = {}
            self._last_kt = {}
            self._last = {}

    def mouse_stat(self):
        """Nur der Sensor zählt: das Maus-Gerät, das gerade die Bewegungsberichte liefert.
        Bei jedem Aufruf (mehrmals pro Sekunde) wird neu geprüft, ob ein anderes Gerät
        ('andere Instanz') jetzt der aktive Sensor ist; erst bei klarem Vorsprung wird gewechselt.
        Rückgabe: (ms, Hz, Anzahl, live, Verbindung, VID:PID, aktive_Geräte) oder None."""
        now = time.perf_counter_ns()
        self._check_stuck_buttons(now)
        cutoff = now - int(2.0 * 1e9)
        with self.lock:
            # Geräte, die länger als 10 s nichts gemeldet haben, vergessen
            for dev in [d for d, dq in self.mouse.items() if not dq or dq[-1] < now - int(10e9)]:
                del self.mouse[dev]
                self._last_mouse.pop(dev, None)
            counts = {}
            for dev, dq in self.mouse.items():
                while dq and dq[0] < now - int(3e9):    # nur die letzten 3 s rechnen
                    dq.popleft()
                counts[dev] = len(dq) - bisect.bisect_left(dq, cutoff) if dq else 0
            live = [d for d, c in counts.items() if c >= 8]
            best = None
            if live:
                best = max(live, key=lambda d: counts[d])
                cur = self._sensor
                if cur in live and counts[cur] * 2 >= counts[best]:
                    best = cur                  # aktueller Sensor bleibt, solange er mithält
                ts = list(self.mouse[best])
            mconn = dict(self._mconn)
        if live:
            self._sensor = best
            hz = _estimate_poll_hz(ts)
            if hz:
                hist = self._mhist
                hist.append((now, 1000.0 / hz))
            hist = self._mhist
            while hist and hist[0][0] < now - int(10e9):
                hist.popleft()
            if hist:
                # Bester (kleinster) Wert der letzten 10 s: kurzes schnelles Bewegen reicht,
                # danach bleibt der Wert stabil stehen.
                med = min(e for (_, e) in hist)
                conn, vp = mconn.get(best, ("", ""))
                res = (med, 1000.0 / med if med > 0 else 0.0, counts[best], True, conn, vp, len(live))
                self._last["mouse"] = res
                return res
        last = self._last.get("mouse")
        return (last[0], last[1], last[2], False, last[4], last[5], last[6]) if last else None

    def _check_stuck_buttons(self, now):
        """Fehlt das Loslassen einer Maustaste (z. B. losgelassen über einem Fenster mit
        Admin-Rechten, im UAC-Dialog oder beim Sperrbildschirm), bliebe die Messung sonst für
        immer angehalten. Nach 1 s ohne Tastenereignis wird der echte Zustand nachgesehen."""
        if not self._btn or now - self._btn_time < 1e9:
            return
        try:
            held = any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (1, 2, 4, 5, 6))
        except Exception:
            held = False
        if not held:
            self._btn = 0

    def diag_report(self, seconds=10):
        """Textbericht über die letzten Sekunden Mausberichte (für die Fehlersuche)."""
        now = time.perf_counter_ns()
        cutoff = now - int(seconds * 1e9)
        ev = [e for e in list(self.evlog) if e[0] >= cutoff]
        lines = ["TimeTaskTweak V%s - Maus-Diagnose (%d s)" % (VERSION_LABEL, seconds), ""]
        devs = sorted({e[1] for e in ev})
        if not devs:
            lines.append("Keine Mausberichte empfangen.")
        for d in devs:
            de = [e for e in ev if e[1] == d]
            moves = [e for e in de if e[3] or e[4]]
            btns = [e for e in de if e[2] & 0x3FF]
            conn, vp = self._mconn.get(d, ("", ""))
            lines.append("Gerät %s  (%s %s)" % (hex(d), conn or "?", vp or "?"))
            lines.append("  Berichte gesamt: %d, mit Bewegung: %d, mit Tastenänderung: %d"
                         % (len(de), len(moves), len(btns)))
            absn = sum(1 for e in moves if len(e) > 6 and e[6] & 0x01)
            if not d or absn:
                lines.append("  -> nicht gemessen (%s)" % ("künstliche Eingabe, hDevice 0" if not d
                             else "absolute Koordinaten: %d Berichte" % absn))
            est = _estimate_poll_hz([e[0] for e in moves if not e[5]])
            lines.append("  Abfragerate (Zählung pro Zeitfenster): %s"
                         % ("%.0f Hz" % est if est else "zu wenig Bewegung"))
            free, held = [], []
            for a, b in zip(moves, moves[1:]):
                dt = (b[0] - a[0]) / 1e6
                if 0.1 < dt <= 50.0:
                    (held if b[5] else free).append(dt)
            for name, data in (("ohne gedrückte Taste", free), ("mit gedrückter Taste", held)):
                if data:
                    sd = sorted(data)
                    lines.append("  Abstände %-22s n=%d  Median %.2f ms  schnellstes Drittel %.2f ms (%.0f Hz)"
                                 % (name + ":", len(sd), statistics.median(sd),
                                    statistics.median(sd[:max(1, len(sd) // 3)]),
                                    1000.0 / max(0.05, statistics.median(sd[:max(1, len(sd) // 3)]))))
                else:
                    lines.append("  Abstände %-22s keine Daten" % (name + ":"))
            lines.append("")
        return "\n".join(lines)

    def _keyboards(self):
        """Angeschlossene Tastaturen (Pfade), alle 10 s neu gelesen."""
        t, lst = self._kb_list
        if time.monotonic() - t > 10.0:
            lst = _raw_keyboards()
            self._kb_list = (time.monotonic(), lst)
        return lst

    def key_stat(self):
        """Tastatur als Ganzes.
        V6.7.2: Bei USB-Tastaturen (auch Funk-Empfängern) kommt die Abfragerate aus dem USB-Gerät selbst
        (Endpunkt-Deskriptor), genau und ohne Tippen. Gemessen (siehe _estimate_key_hz) wird nur noch bei
        Bluetooth/PS/2 oder wenn die Tastatur nachweislich langsamer sendet, als Windows sie abfragt.
        Es zählt das Gerät, auf dem zuletzt getippt wurde, sonst die angeschlossene Tastatur.
        Rückgabe: (ms, Hz, Anzahl, live, Verbindung, sicher, Quelle) oder None. sicher=False: nur Untergrenze.
        Quelle: "usb" (Gerät) oder "mess" (Messung)."""
        cutoff = time.perf_counter_ns() - int(60.0 * 1e9)
        with self.lock:
            streams = [(g, [dt for (t, dt) in dq if t >= cutoff]) for g, dq in self.kdev.items()]
            conns = dict(self._kconn)
            paths = dict(self._kpath)
            lastkt = dict(self._last_kt)
        g = None
        data = []
        live = [(g2, d2) for g2, d2 in streams if d2]
        if live:
            g, data = max(live, key=lambda x: len(x[1]))
        elif lastkt:
            g = max(lastkt, key=lastkt.get)                 # zuletzt benutzte Tastatur
        path = paths.get(g) if g else None
        if path is None:
            path = self._pick_keyboard()
        usb = _usb_poll_info(path) if path else None
        conn = conns.get(g, "") if g else (_conn_from_path(path) if path else "")
        meas = _estimate_key_hz(data) if len(data) >= 8 else (None, False)
        best = None
        if usb:
            hz, src = usb["hz"], "usb"
            conn = "USB" + (" " + usb["speed"] if usb["speed"] else "")
            if meas[0] and meas[1] and len(data) >= 20 and meas[0] < hz * 0.9:
                hz, src = meas[0], "mess"                     # Tastatur sendet seltener als abgefragt
            best = (1000.0 / hz, hz, len(data), True, conn, True, src)
        elif meas[0]:
            best = (1000.0 / meas[0], meas[0], len(data), True, conn, meas[1], "mess")
            prev = self._last.get("key")
            if not meas[1] and prev and prev[5] and prev[4] == best[4] and prev[6] == "mess":
                best = prev[:3] + (True,) + prev[4:]       # sicherer Wert von vorhin bleibt stehen
        if best:
            self._last["key"] = best
            return best
        last = self._last.get("key")
        return (last[0], last[1], last[2], False) + tuple(last[4:]) if last else None

    def _pick_keyboard(self):
        """Noch nichts getippt: die angeschlossene USB-Tastatur wählen. Bevorzugt Geräte mit
        Tastatur-Schnittstelle nach USB-Standard und mehreren Tastatur-Kanälen; die Maus, die gerade
        gemessen wird, nur, wenn es sonst keine gibt (viele Mäuse melden sich auch als Tastatur)."""
        kbs = self._keyboards()
        if not kbs:
            return None
        mouse_ids = set()
        with self.lock:
            for dev, (_, vp) in self._mconn.items():
                if vp and dev == self._sensor:
                    mouse_ids.add(vp)
        groups = {}
        for p in kbs:
            groups.setdefault(_device_group(p), []).append(p)
        def rank(item):
            g, ps = item
            info = _usb_poll_info(ps[0])
            return (bool(info), _vidpid_from_path(ps[0]) not in mouse_ids,
                    bool(info and info["boot_kb"]), len(ps))
        g, ps = max(groups.items(), key=rank)
        return ps[0]

    def _stat(self, dq, window_s, min_n, key):
        """(median_ms, Hz, Anzahl, live). live=False: keine neuen Daten, letzter Wert."""
        cutoff = time.perf_counter_ns() - int(window_s * 1e9)
        with self.lock:
            data = [dt for (t, dt) in dq if t >= cutoff]
        if len(data) >= min_n:
            med = statistics.median(data)
            res = (med, (1000.0 / med if med > 0 else 0.0), len(data), True)
            self._last[key] = res
            return res
        last = self._last.get(key)
        return (last[0], last[1], last[2], False) if last else None

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_INPUT:
            t = time.perf_counter_ns()
            try:
                self._on_input(lparam, t)
            except Exception:
                pass
        elif msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    # V6.7.3: Mäuse mit 4000/8000 Hz schicken bis zu 8000 Berichte pro Sekunde. Der Mausbericht wird
    # deshalb ohne ctypes-Strukturen direkt aus dem Puffer gelesen (struct), das ist etwa doppelt so schnell.
    _OFF_DEV = RAWINPUTHEADER.hDevice.offset
    _OFF_M = RAWINPUT.data.offset
    _M_FMT = "<H2xI4xii"          # usFlags, ulButtons, (ulRawButtons), lLastX, lLastY
    _HDR_SIZE = ctypes.sizeof(RAWINPUTHEADER)
    _DEV_FMT = "<Q" if ctypes.sizeof(ctypes.c_void_p) == 8 else "<I"

    def _on_input(self, lparam, t):
        size = self._size
        size.value = 512
        res = self._getrid(lparam & self._mask, RID_INPUT, self._buf, self._psize, self._HDR_SIZE)
        if res == 0 or res == 0xFFFFFFFF:
            return
        raw = self._raw
        if raw[0] == 0 and raw[1] == 0 and raw[2] == 0 and raw[3] == 0:  # dwType 0: Maus
            dev = _unpack_from(self._DEV_FMT, raw, self._OFF_DEV)[0]
            usflags, buttons, lx, ly = _unpack_from(self._M_FMT, raw, self._OFF_M)
            flags = buttons & 0xFFFF                # usButtonFlags
            if flags & 0x3FF:
                down = flags & 0x155                # LEFT/RIGHT/MIDDLE/BTN4/BTN5 gedrückt
                up = (flags & 0x2AA) >> 1           # ... losgelassen
                self._btn = (self._btn | down) & ~up
                self._btn_time = t
            moved = bool(lx or ly)
            self.evlog.append((t, dev, flags, lx, ly, self._btn, usflags))
            # Nicht gemessen werden:
            # - absolute Koordinaten (Grafiktablett, Touchscreen, Remote-Desktop/TeamViewer/Parsec,
            #   virtuelle Maschinen): das ist kein Sensor-Takt
            # - hDevice 0: künstlich erzeugte Eingaben (Makros/Maus-Software, Steam Input,
            #   AutoHotkey, Fernsteuerung)
            if moved and dev and not (usflags & 0x01):
                if dev not in self._mconn:
                    self._mconn[dev] = (_device_conn_type(dev), _device_vidpid(dev))
                # Solange eine Maustaste gedrückt ist (und kurz danach) wird nicht gemessen:
                # der letzte gute Wert bleibt stehen, Tastendrücke können ihn nicht verfälschen.
                clean = self._btn == 0 and (t - self._btn_time) > 150e6
                with self.lock:
                    if clean:
                        dq = self.mouse.get(dev)
                        if dq is None:
                            dq = self.mouse[dev] = deque(maxlen=60000)   # > 3 s bei 8000 Hz
                        dq.append(t)
                    self._last_mouse[dev] = t
            return
        ri = RAWINPUT.from_buffer(self._buf)
        if ri.header.dwType == 1:  # Tastatur
            k = ri.data.keyboard
            dev = ri.header.hDevice or 0
            # V6.7: nicht gemessen werden künstliche Eingaben (hDevice 0: Makros, Fernsteuerung,
            # Bildschirmtastatur), Hilfs-Ereignisse ohne echte Taste (VKey 255, z. B. die "Fake-Shifts"
            # mancher Laptops/Layouts) und die automatische Wiederholung beim Gedrückthalten.
            if not dev or k.VKey in (0, 0xFF):
                return
            key = (k.MakeCode, k.Flags & 0x06)               # Scancode + E0/E1-Präfix
            up = bool(k.Flags & 0x01)
            g = self._kgrp.get(dev)
            if g is None:
                # V6.7.2: Gaming-Tastaturen melden über mehrere HID-Kanäle (z. B. 6-Tasten- und
                # N-Tasten-Kanal). Bisher zählte jeder Kanal einzeln und die Abstände waren falsch.
                path = _device_path(dev)
                if not ("VID_" in path or "VID&" in path) and "BTH" not in path and "ACPI" not in path \
                        and "I8042" not in path and "PNP03" not in path:
                    self._kgrp[dev] = ""                     # virtuelle Tastatur (Software)
                    return
                g = self._kgrp[dev] = _device_group(path) or str(dev)
                self._kpath[g] = path
                self._kconn[g] = _device_conn_type(dev)
            if not g:
                return
            dev = g
            held = self._kheld.setdefault(dev, {})           # Taste -> Zeit des letzten Ereignisses
            if up:
                held.pop(key, None)
            elif key in held and t - held[key] < 1e9:
                held[key] = t
                return                                       # Wiederholung, kein neuer Bericht
            else:                                            # (fehlte das Loslassen, gilt sie nach 1 s neu)
                held[key] = t
            with self.lock:
                last = self._last_kt.get(dev)
                if last is not None:
                    dt = (t - last) / 1e6
                    if 0.3 < dt <= 40.0:
                        dq = self.kdev.get(dev)
                        if dq is None:
                            dq = self.kdev[dev] = deque(maxlen=600)
                        dq.append((t, dt))
                self._last_kt[dev] = t

    def _run(self):
        try:
            hinst = kernel32.GetModuleHandleW(None)
            cls = "TTTRawInputWindow"
            wc = WNDCLASSW()
            wc.lpfnWndProc = self._proc
            wc.hInstance = hinst
            wc.lpszClassName = cls
            user32.RegisterClassW(ctypes.byref(wc))
            hwnd = user32.CreateWindowExW(0, cls, "TTT", WS_POPUP, 0, 0, 0, 0,
                                          None, None, hinst, None)
            if not hwnd:
                raise OSError("Fenster konnte nicht erstellt werden")
            self._hwnd = hwnd
            devs = (RAWINPUTDEVICE * 2)()
            devs[0] = RAWINPUTDEVICE(1, 2, RIDEV_INPUTSINK, hwnd)  # Maus
            devs[1] = RAWINPUTDEVICE(1, 6, RIDEV_INPUTSINK, hwnd)  # Tastatur
            if not user32.RegisterRawInputDevices(devs, 2, ctypes.sizeof(RAWINPUTDEVICE)):
                raise OSError("Raw Input konnte nicht registriert werden")
            msg = wt.MSG()
            pmsg = ctypes.byref(msg)
            getmsg, now, on_input = user32.GetMessageW, time.perf_counter_ns, self._on_input
            while True:
                r = getmsg(pmsg, None, 0, 0)
                if r <= 0:
                    break
                if msg.message == WM_INPUT:
                    # V6.7.3: Rohdaten sofort lesen, ohne Umweg über DispatchMessage und den Python-
                    # Fensterrückruf (bei 8000 Hz zählt jede Mikrosekunde). DefWindowProc räumt auf.
                    t = now()
                    try:
                        on_input(msg.lParam or 0, t)
                    except Exception:
                        pass
                    user32.DefWindowProcW(msg.hWnd, msg.message, msg.wParam, msg.lParam)
                    continue
                user32.TranslateMessage(pmsg)
                user32.DispatchMessageW(pmsg)
        except Exception as e:  # pragma: no cover
            self.error = str(e)


# ---------------------------------------------------------------------------
# GPU-Messung (D3D11 per ctypes, läuft in eigenem Prozess -> App bleibt stabil)
# ---------------------------------------------------------------------------
class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]


def make_guid(s):
    return GUID.from_buffer_copy(uuid.UUID(s).bytes_le)


class DXGI_RATIONAL(ctypes.Structure):
    _fields_ = [("Numerator", ctypes.c_uint), ("Denominator", ctypes.c_uint)]


class DXGI_MODE_DESC(ctypes.Structure):
    _fields_ = [("Width", ctypes.c_uint), ("Height", ctypes.c_uint),
                ("RefreshRate", DXGI_RATIONAL), ("Format", ctypes.c_uint),
                ("ScanlineOrdering", ctypes.c_uint), ("Scaling", ctypes.c_uint)]


class DXGI_SAMPLE_DESC(ctypes.Structure):
    _fields_ = [("Count", ctypes.c_uint), ("Quality", ctypes.c_uint)]


class DXGI_SWAP_CHAIN_DESC(ctypes.Structure):
    _fields_ = [("BufferDesc", DXGI_MODE_DESC), ("SampleDesc", DXGI_SAMPLE_DESC),
                ("BufferUsage", ctypes.c_uint), ("BufferCount", ctypes.c_uint),
                ("OutputWindow", wt.HWND), ("Windowed", wt.BOOL),
                ("SwapEffect", ctypes.c_uint), ("Flags", ctypes.c_uint)]


def _vfunc(obj, index, restype, *argtypes):
    """Holt Funktion `index` aus der vtable eines COM-Objekts."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0]
    addr = ctypes.cast(vtbl, ctypes.POINTER(ctypes.c_void_p))[index]
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(addr)


def gpu_bench():
    """Rendert eine Testszene (Clear + Present ohne VSync) und misst die Bildzeit."""
    d3d = ctypes.WinDLL("d3d11")
    d3d.D3D11CreateDeviceAndSwapChain.argtypes = [
        ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint,
        ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
        ctypes.POINTER(DXGI_SWAP_CHAIN_DESC), ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_void_p)]
    d3d.D3D11CreateDeviceAndSwapChain.restype = ctypes.c_long

    hwnd = user32.CreateWindowExW(0x80 | 0x08000000, "STATIC", "TTT_GPU", WS_POPUP,
                                  -32000, -32000, 1280, 720, None, None, None, None)
    if not hwnd:
        raise OSError("Testfenster fehlgeschlagen")
    user32.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE

    desc = DXGI_SWAP_CHAIN_DESC()
    desc.BufferDesc.Width, desc.BufferDesc.Height = 1280, 720
    desc.BufferDesc.Format = 87  # DXGI_FORMAT_B8G8R8A8_UNORM
    desc.SampleDesc.Count = 1
    desc.BufferUsage = 0x20  # RENDER_TARGET_OUTPUT
    desc.BufferCount = 1
    desc.OutputWindow = hwnd
    desc.Windowed = 1
    desc.SwapEffect = 0  # DISCARD

    sc, dev, ctx = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    level = ctypes.c_uint()
    hr = d3d.D3D11CreateDeviceAndSwapChain(None, 1, None, 0, None, 0, 7, ctypes.byref(desc),
                                           ctypes.byref(sc), ctypes.byref(dev),
                                           ctypes.byref(level), ctypes.byref(ctx))
    if hr < 0 or not sc or not dev or not ctx:
        raise OSError("D3D11 Gerät konnte nicht erstellt werden (0x%08X)" % (hr & 0xFFFFFFFF))

    iid = make_guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c")  # ID3D11Texture2D
    tex = ctypes.c_void_p()
    # IDXGISwapChain::GetBuffer = vtable 9, Present = vtable 8
    hr = _vfunc(sc, 9, ctypes.c_long, ctypes.c_uint, ctypes.POINTER(GUID),
                ctypes.POINTER(ctypes.c_void_p))(sc, 0, ctypes.byref(iid), ctypes.byref(tex))
    if hr < 0:
        raise OSError("GetBuffer fehlgeschlagen")
    rtv = ctypes.c_void_p()
    # ID3D11Device::CreateRenderTargetView = vtable 9
    hr = _vfunc(dev, 9, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p))(dev, tex, None, ctypes.byref(rtv))
    if hr < 0:
        raise OSError("CreateRenderTargetView fehlgeschlagen")
    # ID3D11DeviceContext::OMSetRenderTargets = 33, ClearRenderTargetView = 50
    _vfunc(ctx, 33, None, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p),
           ctypes.c_void_p)(ctx, 1, ctypes.byref(rtv), None)
    clear = _vfunc(ctx, 50, None, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))
    present = _vfunc(sc, 8, ctypes.c_long, ctypes.c_uint, ctypes.c_uint)

    warmup, measure = 60, 300
    stamps = []
    msg = wt.MSG()
    for i in range(warmup + measure):
        color = (ctypes.c_float * 4)((i % 7) / 7.0, (i % 5) / 5.0, (i % 3) / 3.0, 1.0)
        clear(ctx, rtv, color)
        hr = present(sc, 0, 0)
        if hr < 0:
            raise OSError("Present fehlgeschlagen (0x%08X)" % (hr & 0xFFFFFFFF))
        stamps.append(time.perf_counter_ns())
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    deltas = [(stamps[i + 1] - stamps[i]) / 1e6 for i in range(warmup, len(stamps) - 1)]
    med = statistics.median(deltas)
    return {"ok": True, "frame_ms": med, "fps": 1000.0 / med if med > 0 else 0.0}


def gpu_bench_main(outfile):
    try:
        result = gpu_bench()
    except Exception as e:
        result = {"ok": False, "error": str(e)}
    try:
        with open(outfile, "w", encoding="utf-8") as f:
            json.dump(result, f)
    except Exception:
        pass


# --- NVIDIA-Treibereinstellungen (wie NVIDIA-Systemsteuerung > 3D-Einstellungen) ---
NV_SETTINGS = [
    ("NVIDIA: Energieverwaltung = Maximale Leistung bevorzugen", 0x1057EB71, 1),
    ("NVIDIA: Maximale vorgerenderte Frames = 1", 0x007BA09E, 1),
    ("NVIDIA: Modus für niedrige Latenz = Ein", 0x0005F543, 1),
]


class NVDRS_SETTING(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("settingName", ctypes.c_uint16 * 2048),
                ("settingId", ctypes.c_uint32), ("settingType", ctypes.c_uint32),
                ("settingLocation", ctypes.c_uint32), ("isCurrentPredefined", ctypes.c_uint32),
                ("isPredefinedValid", ctypes.c_uint32),
                ("predefined", ctypes.c_ubyte * 4100), ("current", ctypes.c_ubyte * 4100)]


def nvapi_run(mode, only=None):
    """mode: 'apply' oder 'revert' (zurück auf Treiber-Standard)."""
    try:
        nv = ctypes.WinDLL("nvapi64.dll")
    except OSError:
        return {"ok": False, "error": "Keine NVIDIA-GPU bzw. kein NVIDIA-Treiber gefunden", "lines": []}
    qi = nv.nvapi_QueryInterface
    qi.restype = ctypes.c_void_p
    qi.argtypes = [ctypes.c_uint]

    def fn(fid, *argtypes):
        addr = qi(fid)
        if not addr:
            raise OSError("NVAPI-Funktion 0x%08X nicht verfügbar" % fid)
        return ctypes.CFUNCTYPE(ctypes.c_int, *argtypes)(addr)

    def chk(code, what):
        if code != 0:
            raise OSError("%s fehlgeschlagen (NVAPI %d)" % (what, code))

    vp = ctypes.c_void_p
    chk(fn(0x0150E828)(), "Initialize")
    session, profile = vp(), vp()
    chk(fn(0x0694D52E, ctypes.POINTER(vp))(ctypes.byref(session)), "CreateSession")
    lines = []
    codes = {}
    try:
        chk(fn(0x375DBD6B, vp)(session), "LoadSettings")
        chk(fn(0x617BFF9F, vp, ctypes.POINTER(vp))(session, ctypes.byref(profile)), "GlobalProfile")
        set_setting = fn(0x577DD202, vp, vp, ctypes.POINTER(NVDRS_SETTING))
        restore = fn(0x53F0381E, vp, vp, ctypes.c_uint32)
        if ctypes.sizeof(NVDRS_SETTING) != 12320:
            raise OSError("Interne Strukturgröße stimmt nicht")
        for label, sid, value in NV_SETTINGS:
            if only and sid not in only:
                continue
            if mode == "apply":
                st = NVDRS_SETTING()
                st.version = ctypes.sizeof(NVDRS_SETTING) | (1 << 16)
                st.settingId = sid
                st.settingType = 0          # DWORD
                st.settingLocation = 0      # aktuelles Profil
                st.current[0:4] = list(value.to_bytes(4, "little"))
                code = set_setting(session, profile, ctypes.byref(st))
            else:
                code = restore(session, profile, sid)
            codes["%X" % sid] = code
            lines.append(("✔ " if code == 0 else "✘ ") + label + ("" if code == 0 else " (NVAPI %d)" % code))
        chk(fn(0xFCBC7E14, vp)(session), "SaveSettings")
        return {"ok": True, "lines": lines, "codes": codes}
    finally:
        try:
            fn(0xDAD9CFF8, vp)(session)
        except Exception:
            pass


def nvapi_main(mode, outfile, only=None):
    try:
        result = nvapi_run(mode, only)
    except Exception as e:
        result = {"ok": False, "error": str(e), "lines": []}
    try:
        with open(outfile, "w", encoding="utf-8") as f:
            json.dump(result, f)
    except Exception:
        pass


if __name__ == "__main__" and "--gpu-bench" in sys.argv:
    gpu_bench_main(sys.argv[sys.argv.index("--gpu-bench") + 1])
    sys.exit(0)
if __name__ == "__main__" and "--nvapi" in sys.argv:
    i = sys.argv.index("--nvapi")
    only = [int(x, 16) for x in sys.argv[i + 3].split(",")] if len(sys.argv) > i + 3 else None
    nvapi_main(sys.argv[i + 1], sys.argv[i + 2], only)
    sys.exit(0)


def run_nvapi(mode, ids=None):
    """NVAPI in eigenem Unterprozess, damit ein Fehler die App nicht beendet."""
    out = os.path.join(tempfile.gettempdir(), "ttt_nv_%d.json" % os.getpid())
    cmd = [sys.executable] if FROZEN else [sys.executable, os.path.abspath(__file__)]
    cmd += ["--nvapi", mode, out]
    if ids:
        cmd.append(",".join("%X" % i for i in ids))
    try:
        if os.path.exists(out):
            os.remove(out)
        subprocess.run(cmd, timeout=60, creationflags=CREATE_NO_WINDOW,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        with open(out, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"ok": False, "error": "NVIDIA-Teil nicht ausgeführt: %s" % e, "lines": []}
    finally:
        try:
            os.remove(out)
        except OSError:
            pass


def run_gpu_bench():
    """Startet die GPU-Messung als Unterprozess und liest das Ergebnis."""
    out = os.path.join(tempfile.gettempdir(), "ttt_gpu_%d.json" % os.getpid())
    cmd = [sys.executable] if FROZEN else [sys.executable, os.path.abspath(__file__)]
    cmd += ["--gpu-bench", out]
    try:
        if os.path.exists(out):
            os.remove(out)
        subprocess.run(cmd, timeout=60, creationflags=CREATE_NO_WINDOW,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        with open(out, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"ok": False, "error": str(e)}
    finally:
        try:
            os.remove(out)
        except OSError:
            pass


def detect_gpu_name():
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "(Get-CimInstance Win32_VideoController).Name -join '|'"],
            capture_output=True, text=True, errors="replace", timeout=25,
            creationflags=CREATE_NO_WINDOW)
        names = [n.strip() for n in r.stdout.strip().split("|") if n.strip()]
    except Exception:
        names = []
    if not names:
        return tr("Unbekannte GPU")
    for key in ("nvidia", "geforce", "rtx", "gtx", "radeon", "amd", "arc"):
        for n in names:
            if key in n.lower():
                return n
    return names[0]


# ---------------------------------------------------------------------------
# V2: Latenz-Tweaks – jeder Tweak einzeln schaltbar (mit Sicherung)
# ---------------------------------------------------------------------------
HIVES = {"HKCU": winreg.HKEY_CURRENT_USER, "HKLM": winreg.HKEY_LOCAL_MACHINE}
HIGH_PERF = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"
SUB_USB = "2a737441-1930-4402-8d77-b2bebba308a3"
USB_SUSPEND = "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"
GUID_RE = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
SZ, DW = winreg.REG_SZ, winreg.REG_DWORD
BK_LOCK = threading.Lock()


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def nvidia_present():
    return os.path.exists(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                       "System32", "nvapi64.dll"))


def reg_get(hive, path, name):
    try:
        with winreg.OpenKey(HIVES[hive], path, 0, winreg.KEY_READ) as k:
            return winreg.QueryValueEx(k, name)
    except OSError:
        return None


def reg_set(hive, path, name, value, typ):
    with winreg.CreateKeyEx(HIVES[hive], path, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, typ, value)


def reg_del(hive, path, name):
    try:
        with winreg.OpenKey(HIVES[hive], path, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass


def load_backup():
    try:
        with open(BACKUP_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_backup(bk):
    os.makedirs(APP_DIR, exist_ok=True)
    with open(BACKUP_FILE, "w", encoding="utf-8") as f:
        json.dump(bk, f, indent=1)


# V6.7: Konsolenprogramme schreiben in der OEM-Codepage (z. B. cp850/cp866). Vorher wurde mit der
# ANSI-Codepage gelesen: Umlaute/kyrillische Plan-Namen und Werte kamen verstümmelt an.
_CON_ENC = "oem" if os.name == "nt" else "utf-8"


class _FailedRun:
    returncode, stdout, stderr = 1, "", ""


def _run_con(cmd, timeout=30):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding=_CON_ENC, errors="replace",
                              timeout=timeout, creationflags=CREATE_NO_WINDOW)
    except Exception:          # hängt/fehlt (z. B. bcdedit ohne Rechte, beschädigtes System)
        return _FailedRun()


def _pc(*args):
    return _run_con(["powercfg", *args])


def _bcd(*args):
    return _run_con(["bcdedit", *args])


# bcdedit übersetzt Ja/Nein je nach Windows-Sprache -> alles außer "nein" in irgendeiner Sprache zählt als an
_BCD_NO = {"no", "false", "nein", "нет", "non", "nee", "nej", "ei", "nem", "ne", "não", "nao", "nie", "hayır",
           "hayir", "όχι", "ні", "nu", "いいえ", "아니요", "否", "0", "off"}


def _bcd_flag(text, name):
    m = re.search(r"^\s*%s\s+(\S+)" % re.escape(name), text, re.I | re.M)
    if not m:
        return None
    return m.group(1).strip().lower() not in _BCD_NO


def active_scheme():
    m = GUID_RE.search(_pc("/getactivescheme").stdout)
    return m.group(0).lower() if m else None


def _to_int(v, default):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def live_apply_from_registry():
    """Übernimmt Maus-/Tastatureinstellungen sofort, ohne Neuanmeldung."""
    def val(path, name, default):
        r = reg_get("HKCU", path, name)
        return _to_int(r[0] if r else None, default)

    mouse = (ctypes.c_int * 3)(val(r"Control Panel\Mouse", "MouseThreshold1", 6),
                               val(r"Control Panel\Mouse", "MouseThreshold2", 10),
                               val(r"Control Panel\Mouse", "MouseSpeed", 1))
    user32.SystemParametersInfoW(0x0004, 0, mouse, 2)   # SPI_SETMOUSE
    user32.SystemParametersInfoW(0x0017, val(r"Control Panel\Keyboard", "KeyboardDelay", 1), None, 2)
    user32.SystemParametersInfoW(0x000B, val(r"Control Panel\Keyboard", "KeyboardSpeed", 31), None, 2)


def _bk_save(bk, hive, path, name):
    regs = bk.setdefault("reg", {})
    key = "|".join((hive, path, name))
    if key not in regs:  # Original nur einmal sichern
        cur = reg_get(hive, path, name)
        regs[key] = {"existed": cur is not None,
                     "value": cur[0] if cur else None,
                     "type": cur[1] if cur else None}


def _bk_restore(bk, hive, path, name, typ, default):
    key = "|".join((hive, path, name))
    info = bk.get("reg", {}).pop(key, None)
    if info is not None:
        if info["existed"]:
            reg_set(hive, path, name, info["value"], info["type"])
        else:
            reg_del(hive, path, name)
    elif default is None:
        reg_del(hive, path, name)
    else:
        reg_set(hive, path, name, default, typ)


class Tweak:
    def __init__(self, tid, title, desc, group, admin=False, restart=False, controversial=False):
        self.tid, self.title, self.desc, self.group = tid, tr(title), tr(desc), group
        self.admin, self.restart, self.controversial = admin, restart, controversial

    def unavailable_reason(self):
        if self.admin and not is_admin():
            return tr("Admin nötig")
        return None

    def is_on(self, bk):
        return None

    def apply(self, bk):
        raise NotImplementedError

    def revert(self, bk):
        raise NotImplementedError


class RegTweak(Tweak):
    """entries: (hive, pfad, name, typ, zielwert, windows-standard oder None=löschen)"""

    def __init__(self, tid, title, desc, group, entries, live=False, **flags):
        super().__init__(tid, title, desc, group, **flags)
        self.entries = entries
        self.live = live

    def is_on(self, bk):
        for hive, path, name, _typ, value, _default in self.entries:
            cur = reg_get(hive, path, name)
            if cur is None or cur[0] != value:
                return False
        return True

    def apply(self, bk):
        for hive, path, name, typ, value, _default in self.entries:
            _bk_save(bk, hive, path, name)
            reg_set(hive, path, name, value, typ)
        if self.live:
            live_apply_from_registry()
        return True, ""

    def revert(self, bk):
        for hive, path, name, typ, _value, default in self.entries:
            _bk_restore(bk, hive, path, name, typ, default)
        if self.live:
            live_apply_from_registry()
        return True, ""


DX_PATH = r"Software\Microsoft\DirectX\UserGpuPreferences"
DX_NAME = "DirectXUserGlobalSettings"


def _dx_parse(s):
    parts = {}
    for p in (s or "").split(";"):
        if "=" in p:
            k, v = p.split("=", 1)
            parts[k] = v
    return parts


class DxTweak(Tweak):
    def is_on(self, bk):
        cur = reg_get("HKCU", DX_PATH, DX_NAME)
        return _dx_parse(cur[0] if cur else "").get("SwapEffectUpgradeEnable") == "1"

    def apply(self, bk):
        cur = reg_get("HKCU", DX_PATH, DX_NAME)
        parts = _dx_parse(cur[0] if cur else "")
        _bk_save(bk, "HKCU", DX_PATH, DX_NAME)
        parts["SwapEffectUpgradeEnable"] = "1"
        reg_set("HKCU", DX_PATH, DX_NAME, "".join("%s=%s;" % kv for kv in parts.items()), SZ)
        return True, ""

    def revert(self, bk):
        key = "|".join(("HKCU", DX_PATH, DX_NAME))
        if key in bk.get("reg", {}):
            _bk_restore(bk, "HKCU", DX_PATH, DX_NAME, SZ, None)
        else:
            cur = reg_get("HKCU", DX_PATH, DX_NAME)
            parts = _dx_parse(cur[0] if cur else "")
            parts.pop("SwapEffectUpgradeEnable", None)
            if parts:
                reg_set("HKCU", DX_PATH, DX_NAME, "".join("%s=%s;" % kv for kv in parts.items()), SZ)
            else:
                reg_del("HKCU", DX_PATH, DX_NAME)
        return True, ""


ULTIMATE_PERF = "e9a42b02-d5df-448d-aa00-03f14749eb61"
# Pläne, die mindestens so schnell wie "Höchstleistung" sind (auch umbenannte Kopien, z. B. "Ultimative Leistung")
_FAST_PLAN_RE = re.compile(r"\((?:[^)]*(?:ultimat|höchstleistung|hochleistung|high performance|bitsum|"
                           r"максимальн|высокая производительность))[^)]*\)", re.I)


def fast_plan_active(out=None):
    if out is None:
        out = _pc("/getactivescheme").stdout
    m = GUID_RE.search(out)
    g = m.group(0).lower() if m else None
    return g in (HIGH_PERF, ULTIMATE_PERF) or bool(_FAST_PLAN_RE.search(out))


class PowerPlanTweak(Tweak):
    def is_on(self, bk):
        out = _pc("/getactivescheme").stdout          # einmal fragen statt zweimal
        m = GUID_RE.search(out)
        cur = m.group(0).lower() if m else None
        return (cur is not None and cur == bk.get("power_new")) or fast_plan_active(out)

    def apply(self, bk):
        cur = active_scheme()
        if cur and cur not in (HIGH_PERF, bk.get("power_new")):
            bk["power_orig"] = cur
        if cur in (HIGH_PERF, bk.get("power_new")) or fast_plan_active():
            return True, ""
        r = _pc("/setactive", HIGH_PERF)
        for src in (HIGH_PERF, ULTIMATE_PERF):     # Plan fehlt (z. B. Modern Standby) -> Kopie anlegen
            if r.returncode == 0:
                break
            m = GUID_RE.search(_pc("/duplicatescheme", src).stdout)
            if m:
                bk["power_new"] = m.group(0).lower()
                r = _pc("/setactive", bk["power_new"])
        if r.returncode != 0:
            return False, tr("Höchstleistung auf diesem PC nicht verfügbar")
        return True, ""

    def revert(self, bk):
        orig = bk.pop("power_orig", None) or BALANCED
        r = _pc("/setactive", orig)
        if r.returncode != 0:
            r = _pc("/setactive", BALANCED)
        return (r.returncode == 0), ("" if r.returncode == 0 else tr("Energieplan nicht umschaltbar"))


class UsbTweak(Tweak):
    def is_on(self, bk):
        return bool(bk.get("usb_changed"))

    def _set(self, value):
        r1 = _pc("/setacvalueindex", "SCHEME_CURRENT", SUB_USB, USB_SUSPEND, value)
        r2 = _pc("/setdcvalueindex", "SCHEME_CURRENT", SUB_USB, USB_SUSPEND, value)
        _pc("/setactive", "SCHEME_CURRENT")
        return r1.returncode == 0 and r2.returncode == 0

    def apply(self, bk):
        if not self._set("0"):
            return False, tr("USB-Einstellung nicht änderbar")
        bk["usb_changed"] = True
        return True, ""

    def revert(self, bk):
        ok = self._set("1")
        bk.pop("usb_changed", None)
        return ok, ("" if ok else tr("USB-Einstellung nicht änderbar"))


class BcdDynTickTweak(Tweak):
    def is_on(self, bk):
        if not is_admin():
            return None
        return bool(_bcd_flag(_bcd("/enum", "{current}").stdout, "disabledynamictick"))

    def apply(self, bk):
        if "bcd_dyntick" not in bk:
            f = _bcd_flag(_bcd("/enum", "{current}").stdout, "disabledynamictick")
            bk["bcd_dyntick"] = "" if f is None else ("yes" if f else "no")
        r = _bcd("/set", "disabledynamictick", "yes")
        return r.returncode == 0, ("" if r.returncode == 0 else tr("bcdedit fehlgeschlagen"))

    def revert(self, bk):
        orig = bk.pop("bcd_dyntick", "")
        if orig:
            r = _bcd("/set", "disabledynamictick", "yes" if orig in ("yes", "true", "ja") else "no")
        else:
            r = _bcd("/deletevalue", "disabledynamictick")
        return r.returncode == 0, ("" if r.returncode == 0 else tr("bcdedit fehlgeschlagen"))


class BcdTimeoutTweak(Tweak):
    def is_on(self, bk):
        if not is_admin():
            return None
        m = re.search(r"timeout\s+(\d+)", _bcd("/enum", "{bootmgr}").stdout, re.I)
        return bool(m and int(m.group(1)) <= 3)

    def apply(self, bk):
        if "bcd_timeout" not in bk:
            m = re.search(r"timeout\s+(\d+)", _bcd("/enum", "{bootmgr}").stdout, re.I)
            bk["bcd_timeout"] = m.group(1) if m else "30"
        r = _bcd("/timeout", "3")
        return r.returncode == 0, ("" if r.returncode == 0 else tr("bcdedit fehlgeschlagen"))

    def revert(self, bk):
        r = _bcd("/timeout", bk.pop("bcd_timeout", "30"))
        return r.returncode == 0, ("" if r.returncode == 0 else tr("bcdedit fehlgeschlagen"))


class NvTweak(Tweak):
    def __init__(self, tid, title, desc, group, setting_id, extra_ids=(), rev=1, **flags):
        super().__init__(tid, title, desc, group, **flags)
        self.setting_id = setting_id        # muss gelingen
        self.extra_ids = tuple(extra_ids)   # darf scheitern (z. B. reine Anzeige der Systemsteuerung)
        self.rev = rev                      # neue Version -> alte Markierung ungültig

    def unavailable_reason(self):
        return None if nvidia_present() else tr("keine NVIDIA")

    def is_on(self, bk):
        return bk.get("nv_" + self.tid) == self.rev

    def _run(self, mode):
        res = run_nvapi(mode, [self.setting_id, *self.extra_ids])
        codes = res.get("codes") or {}
        primary = codes.get("%X" % self.setting_id)
        ok = bool(res.get("ok") and primary == 0)
        if not ok:
            lines = res.get("lines", [])
            bad = [ln for ln in lines if ln.startswith("✘")]
            return False, (bad[0] if bad else res.get("error", tr("unbekannter Fehler")))
        for sid in self.extra_ids:
            code = codes.get("%X" % sid)
            if code not in (0, None):
                return True, tr("NVCP-Anzeige nicht gesetzt (NVAPI %d) – die Einstellung wirkt trotzdem.") % code
        return True, ""

    def apply(self, bk):
        ok, msg = self._run("apply")
        if ok:
            bk["nv_" + self.tid] = self.rev
        return ok, msg

    def revert(self, bk):
        ok, msg = self._run("revert")
        if ok:
            bk.pop("nv_" + self.tid, None)
        return ok, msg


def _timer_ms():
    """Aktuelle System-Timer-Auflösung in ms (None bei Fehler)."""
    try:
        nt = ctypes.WinDLL("ntdll")
        mn, mx, cur = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_ulong()
        if nt.NtQueryTimerResolution(ctypes.byref(mn), ctypes.byref(mx), ctypes.byref(cur)) != 0:
            return None
        return cur.value / 10000.0
    except Exception:
        return None


def timer_helper_main():
    """Unsichtbarer Hintergrundprozess (kein Fenster): hält die Timer-Auflösung
    auf dem besten verfügbaren Wert, meist 0,5 ms – wie das Tool TimerResolution."""
    nt = ctypes.WinDLL("ntdll")
    mn, mx, cur = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_ulong()
    nt.NtQueryTimerResolution(ctypes.byref(mn), ctypes.byref(mx), ctypes.byref(cur))
    nt.NtSetTimerResolution(mx.value or 5000, True, ctypes.byref(cur))
    while True:
        time.sleep(3600)


def _our_pid_alive(pid):
    """V6.7: direkt über Windows statt tasklist (schneller, unabhängig von der Windows-Sprache)."""
    try:
        path = _proc_path(int(pid)).lower()
        name = os.path.basename(path)
        return bool(path) and name.startswith(("timetasktweak", "python"))
    except Exception:
        return False


def restore_timer_helper():
    """V6.7: War "Timer-Auflösung 0,5 ms" eingeschaltet, der Hintergrundprozess läuft aber nicht mehr
    (Neustart des PCs, Update, Prozess beendet), wird er beim Start wieder gestartet. Vorher sprang
    der Schalter dann still auf AUS."""
    try:
        with BK_LOCK:
            bk = load_backup()
            pid = bk.get("timer_pid")
            if not pid or _our_pid_alive(pid):
                return
            tw = next((t for t in TWEAKS if t.tid == "timer_hidden"), None)
            if tw is None:
                return
            bk.pop("timer_pid", None)
            tw.apply(bk)
            save_backup(bk)
    except Exception:
        pass


class TimerResTweak(Tweak):
    """Startet/stoppt den versteckten Timer-Auflösungs-Prozess."""

    def is_on(self, bk):
        pid = bk.get("timer_pid")
        return bool(pid and _our_pid_alive(pid))

    def apply(self, bk):
        if self.is_on(bk):
            return True, ""
        cmd = ([sys.executable] if FROZEN else [sys.executable, os.path.abspath(__file__)])
        cmd += ["--timer-res"]
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
        p = subprocess.Popen(cmd, env=env, creationflags=CREATE_NO_WINDOW | 0x00000200,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, close_fds=True)
        time.sleep(1.5)
        if p.poll() is not None:
            return False, tr("Hintergrundprozess konnte nicht starten")
        bk["timer_pid"] = p.pid
        ms = _timer_ms()
        return True, (tr("System-Timer jetzt %.2f ms") % ms) if ms else ""

    def revert(self, bk):
        pid = bk.pop("timer_pid", None)
        if pid:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, creationflags=CREATE_NO_WINDOW)
        return True, ""


G_INPUT = "Maus & Tastatur"
G_WIN = "Windows & Gaming"
G_BOOT = "msconfig / Boot (Admin)"
G_SYS = "System-Scheduler (Admin)"
G_NV = "NVIDIA-Systemsteuerung"
G_AB = "MSI Afterburner"
TWEAK_GROUPS = [G_AB, G_INPUT, G_WIN, G_BOOT, G_SYS, G_NV]


def show_afterburner():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
            return str(winreg.QueryValueEx(k, "ShowAfterburner")[0]) == "1"
    except OSError:
        return False


# --- Afterburner-Einstellungen (werden bei jedem Start von TimeTaskTweak angewendet) ---
AB_DEFAULT_PATHS = [r"C:\Program Files (x86)\MSI Afterburner\MSIAfterburner.exe",
                    r"C:\Program Files\MSI Afterburner\MSIAfterburner.exe"]


def _ttt_get(name, default=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
            return str(winreg.QueryValueEx(k, name)[0])
    except OSError:
        return default


def _ttt_set(name, value):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))


# V6.8: TimeTaskTweak mit Windows starten (Eintrag unter HKCU\...\Run, keine Adminrechte nötig).
# Windows kann den Eintrag im Task-Manager ("Autostart-Apps") deaktivieren; das steht unter
# StartupApproved\Run (erstes Byte ungerade = deaktiviert) und wird hier mit berücksichtigt.
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
RUN_NAME = "TimeTaskTweak"


def autostart_command():
    if FROZEN:
        return '"%s" --autostart' % sys.executable
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.isfile(w):
        exe = w
    return '"%s" "%s" --autostart' % (exe, os.path.abspath(__file__))


def autostart_enabled():
    """True, wenn TimeTaskTweak beim Windows-Start mitstartet (Eintrag vorhanden und nicht deaktiviert)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            if not str(winreg.QueryValueEx(k, RUN_NAME)[0]).strip():
                return False
    except OSError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_APPROVED_KEY) as k:
            data = winreg.QueryValueEx(k, RUN_NAME)[0]
            if isinstance(data, (bytes, bytearray)) and data and data[0] & 1:
                return False
    except OSError:
        pass
    return True


def set_autostart(on):
    """Autostart ein-/ausschalten. Gibt '' zurück oder eine deutsche/übersetzte Fehlermeldung."""
    try:
        if on:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, autostart_command())
            try:   # eine frühere Deaktivierung im Task-Manager aufheben
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass
        else:
            for key in (RUN_KEY, RUN_APPROVED_KEY):
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
                        winreg.DeleteValue(k, RUN_NAME)
                except FileNotFoundError:
                    pass
    except PermissionError:
        return tr("Autostart konnte nicht geändert werden: Zugriff verweigert. "
                  "Ein Sicherheitsprogramm oder eine Richtlinie blockiert den Autostart-Eintrag.")
    except OSError as e:
        return tr("Autostart konnte nicht geändert werden: %s") % (e.strerror or e)
    if autostart_enabled() != bool(on):
        return tr("Autostart konnte nicht geändert werden: Windows hat die Änderung nicht übernommen.")
    return ""


def autostart_refresh_path():
    """Ist Autostart an, zeigt aber auf ein Programm, das es nicht mehr gibt (verschoben), den Pfad still korrigieren."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            cur = str(winreg.QueryValueEx(k, RUN_NAME)[0])
    except OSError:
        return
    want = autostart_command()
    m = re.match(r'\s*"([^"]+)"', cur)
    old_exe = m.group(1) if m else cur.split(" --")[0].strip()
    # Nur korrigieren, wenn das alte Ziel nicht mehr existiert. Sonst würde eine zweite Kopie
    # (z. B. ein Testordner) den Autostart der installierten Version auf sich umbiegen.
    if cur != want and not os.path.isfile(old_exe):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, want)
        except OSError:
            pass


def find_afterburner():
    """Pfad zu MSIAfterburner.exe: gespeichert > Standardordner > Uninstall-Eintrag."""
    p = _ttt_get("AB_Path")
    if p and os.path.isfile(p):
        return p
    for p in AB_DEFAULT_PATHS:
        if os.path.isfile(p):
            return p
    for hive, base in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
                       (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")):
        for sub in ("Afterburner", "MSI Afterburner"):
            try:
                with winreg.OpenKey(hive, base + "\\" + sub) as k:
                    for val in ("DisplayIcon", "UninstallString"):
                        try:
                            v = str(winreg.QueryValueEx(k, val)[0]).strip('"').split(",")[0]
                        except OSError:
                            continue
                        cand = os.path.join(os.path.dirname(v), "MSIAfterburner.exe")
                        if os.path.isfile(cand):
                            return cand
            except OSError:
                pass
    return ""


def ab_settings():
    try:
        prof = int(_ttt_get("AB_Profile", "0"))
    except ValueError:
        prof = 0
    return {"path": find_afterburner(),
            "autostart": _ttt_get("AB_Autostart", "1") == "1",
            "profile": prof if 0 <= prof <= 5 else 0}


def ab_save(s):
    _ttt_set("AB_Path", s.get("path", ""))
    _ttt_set("AB_Autostart", "1" if s.get("autostart") else "0")
    _ttt_set("AB_Profile", int(s.get("profile", 0)))


def afterburner_running():
    try:
        return AfterburnerReader().read() is not None
    except Exception:
        return False


def ab_launch(path, args=""):
    """Afterburner braucht Adminrechte: ShellExecute zeigt dafür die Windows-Abfrage (UAC)."""
    rc = ctypes.windll.shell32.ShellExecuteW(None, "open", path, args or None, os.path.dirname(path), 7)
    return rc > 32


def ab_apply_on_start():
    """Wird beim Start von TimeTaskTweak aufgerufen. Gibt eine kurze Meldung zurück oder ''."""
    s = ab_settings()
    if not s["path"] or not s["profile"]:
        return ""                       # Starten übernimmt tools_autostart() (ohne Windows-Abfrage)
    running = afterburner_running()
    if not running and not s["autostart"]:
        return ""                       # Profil nur anwenden, wenn Afterburner läuft oder gestartet werden soll
    args = "-Profile%d" % s["profile"] if s["profile"] else ""
    if running and not args:
        return ""
    ok = ab_launch(s["path"], args)
    if not ok:
        return tr("MSI Afterburner konnte nicht gestartet werden.")
    return ""


class AfterburnerTweak(Tweak):
    """Kein Windows-Tweak: blendet die Afterburner-Werte im Overlay ein/aus."""
    def _set(self, v):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
            winreg.SetValueEx(k, "ShowAfterburner", 0, winreg.REG_SZ, v)
        return True, ""

    def is_on(self, bk):
        return show_afterburner()

    def apply(self, bk):
        return self._set("1")

    def revert(self, bk):
        return self._set("0")

_MOUSE, _KB, _ACC = r"Control Panel\Mouse", r"Control Panel\Keyboard", r"Control Panel\Accessibility"
_MM = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"

TWEAKS = [
    AfterburnerTweak("afterburner", "Afterburner-Werte im Overlay",
                     "GPU-Temperatur, Auslastung, Takt, VRAM, Lüfter, FPS aus MSI Afterburner anzeigen", G_AB),
    RegTweak("mouse_accel", "Mausbeschleunigung aus", "Zeigerbeschleunigung aus: 1:1-Mausbewegung",
             G_INPUT, live=True, entries=[
                 ("HKCU", _MOUSE, "MouseSpeed", SZ, "0", "1"),
                 ("HKCU", _MOUSE, "MouseThreshold1", SZ, "0", "6"),
                 ("HKCU", _MOUSE, "MouseThreshold2", SZ, "0", "10")]),
    RegTweak("kb_repeat", "Schnelle Tastenwiederholung", "Kürzeste Verzögerung, höchste Wiederholrate",
             G_INPUT, live=True, entries=[
                 ("HKCU", _KB, "KeyboardDelay", SZ, "0", "1"),
                 ("HKCU", _KB, "KeyboardSpeed", SZ, "31", "31")]),
    RegTweak("kb_popups", "Einrast-/Filtertasten-Popups aus", "Kein Popup mehr bei 5× Shift oder Shift gedrückt halten",
             G_INPUT, entries=[
                 ("HKCU", _ACC + r"\StickyKeys", "Flags", SZ, "506", "510"),
                 ("HKCU", _ACC + r"\Keyboard Response", "Flags", SZ, "122", "126")]),
    RegTweak("game_mode", "Windows-Spielmodus an", "Spiele bekommen Vorrang vor Hintergrundaufgaben",
             G_WIN, entries=[("HKCU", r"Software\Microsoft\GameBar", "AutoGameModeEnabled", DW, 1, None),
                      ("HKCU", r"Software\Microsoft\GameBar", "AllowAutoGameMode", DW, 1, None)]),
    RegTweak("game_dvr", "Game-DVR / Hintergrundaufnahme aus", "Keine Hintergrundaufnahme der Xbox Game Bar",
             G_WIN, entries=[
                 ("HKCU", r"System\GameConfigStore", "GameDVR_Enabled", DW, 0, None),
                 ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", DW, 0, None)]),
    PowerPlanTweak("power", "Energieplan Höchstleistung", "Kein Takt-Drosseln durch Windows", G_WIN),
    UsbTweak("usb", "USB-Energiesparen aus", "Maus/Tastatur gehen nie in den USB-Ruhezustand", G_WIN),
    DxTweak("dx_flip", "DirectX Flip-Modell (Fensterspiele)", "Weniger Latenz in Fenster-/Borderless-Spielen", G_WIN),
    TimerResTweak("timer_hidden", "Timer-Auflösung 0,5 ms (TimerResolution, versteckt)",
                  "Unsichtbarer Hintergrundprozess, läuft auch nach Schließen des Fensters weiter", G_WIN),
    RegTweak("ui_snappy", "Menüs & Fenster ohne Verzögerung", "Menü-Verzögerung 0 ms, Fenster-Animation aus (nach Neuanmeldung)",
             G_WIN, restart=True, entries=[
                 ("HKCU", r"Control Panel\Desktop", "MenuShowDelay", SZ, "0", "400"),
                 ("HKCU", r"Control Panel\Desktop\WindowMetrics", "MinAnimate", SZ, "0", "1")]),
    BcdTimeoutTweak("boot_timeout", "Boot-Wartezeit 3 s", "Wie msconfig › Boot › Timeout", G_BOOT, admin=True),
    BcdDynTickTweak("dyntick", "Dynamischer Timer-Tick aus", "bcdedit disabledynamictick – Wirkung je nach PC umstritten",
                    G_BOOT, admin=True, restart=True, controversial=True),
    RegTweak("hags", "GPU-Hardwareplanung (HAGS)", "Hardware-accelerated GPU Scheduling an", G_SYS,
             admin=True, restart=True,
             entries=[("HKLM", r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode", DW, 2, None)]),
    RegTweak("mmcss", "Multimedia-Scheduler für Spiele", "Systemreaktion 0, keine Netzwerk-Drosselung, Spiele-Priorität hoch",
             G_SYS, admin=True, entries=[
                 ("HKLM", _MM, "SystemResponsiveness", DW, 0, 20),
                 ("HKLM", _MM, "NetworkThrottlingIndex", DW, 0xFFFFFFFF, 10),
                 ("HKLM", _MM + r"\Tasks\Games", "GPU Priority", DW, 8, 8),
                 ("HKLM", _MM + r"\Tasks\Games", "Priority", DW, 6, 2),
                 ("HKLM", _MM + r"\Tasks\Games", "Scheduling Category", SZ, "High", "Medium"),
                 ("HKLM", _MM + r"\Tasks\Games", "SFIO Priority", SZ, "High", "Normal")]),
    RegTweak("timer_res", "Hochauflösender System-Timer", "Timer-Auflösung 0,5 ms (GlobalTimerResolutionRequests)",
             G_SYS, admin=True, restart=True,
             entries=[("HKLM", r"SYSTEM\CurrentControlSet\Control\Session Manager\kernel",
                       "GlobalTimerResolutionRequests", DW, 1, None)]),
    NvTweak("nv_pstate", "Maximale Leistung bevorzugen", "3D-Einstellungen › Energieverwaltung (nur Änderungen aus diesem Programm werden angezeigt)",
            G_NV, 0x1057EB71),
    NvTweak("nv_lowlat", "Modus für niedrige Latenz: Ein", "3D-Einstellungen › Low Latency Mode (nur Änderungen aus diesem Programm werden angezeigt)",
            G_NV, 0x007BA09E, extra_ids=(0x0005F543,), rev=2),
]


def get_states():
    """tid -> True/False/None (None = nicht verfügbar/unbekannt)"""
    with BK_LOCK:
        bk = load_backup()
        states = {}
        for t in TWEAKS:
            if t.unavailable_reason():
                states[t.tid] = None
                continue
            try:
                states[t.tid] = t.is_on(bk)
            except Exception:
                states[t.tid] = None
        return states


def set_tweak(t, on):
    with BK_LOCK:
        bk = load_backup()
        try:
            ok, msg = t.apply(bk) if on else t.revert(bk)
        except Exception as e:
            ok, msg = False, str(e)
        save_backup(bk)
        return ok, msg


def revert_all_cli():
    """Wird vom Deinstaller aufgerufen: schaltet alle aktiven Tweaks aus (ohne Fenster)."""
    for t in TWEAKS:
        if t.unavailable_reason():
            continue
        try:
            with BK_LOCK:
                active = t.is_on(load_backup())
        except Exception:
            continue
        if active:
            set_tweak(t, False)


if __name__ == "__main__" and "--revert-all" in sys.argv:
    revert_all_cli()
    sys.exit(0)
if __name__ == "__main__" and "--timer-res" in sys.argv:
    timer_helper_main()
    sys.exit(0)


# ---------------------------------------------------------------------------
# Internet-Latenz (Ping) – für eine ausgewählte Anwendung
# ---------------------------------------------------------------------------
_PROC_CACHE = {}


def _proc_name(pid):
    now = time.time()
    hit = _PROC_CACHE.get(pid)
    if hit and now - hit[1] < 30:
        return hit[0]
    name = ""
    try:
        k = kernel32
        k.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        k.OpenProcess.restype = wt.HANDLE
        k.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
        k.QueryFullProcessImageNameW.restype = wt.BOOL
        k.CloseHandle.argtypes = [wt.HANDLE]
        h = k.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            buf = ctypes.create_unicode_buffer(520)
            size = wt.DWORD(520)
            if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                name = os.path.basename(buf.value)
            k.CloseHandle(h)
    except Exception:
        pass
    _PROC_CACHE[pid] = (name, now)
    return name


def _parse_tcp_rows(raw, af):
    """Zerlegt die Tabelle von GetExtendedTcpTable -> [(zustand, ziel_ip, ziel_port, pid)]."""
    rows = []
    if len(raw) < 4:
        return rows
    n = struct.unpack_from("<I", raw, 0)[0]
    size = 24 if af == 2 else 56
    off = 4
    for _ in range(n):
        if off + size > len(raw):
            break
        if af == 2:
            state, _la, _lp, ra, rp, pid = struct.unpack_from("<6I", raw, off)
            ip = socket.inet_ntoa(struct.pack("<L", ra))
        else:
            ip = socket.inet_ntop(socket.AF_INET6, bytes(raw[off + 24:off + 40]))
            _sc, rp, state, pid = struct.unpack_from("<4I", raw, off + 40)
        off += size
        rows.append((state, ip, socket.ntohs(rp & 0xFFFF), pid))
    return rows


def list_connections():
    """[(prozessname, ip, port, ipv6)] aller aktiven TCP-Verbindungen zu öffentlichen Zielen."""
    out = []
    try:
        iph = ctypes.WinDLL("iphlpapi")
        iph.GetExtendedTcpTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong),
                                            ctypes.c_int, ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        iph.GetExtendedTcpTable.restype = ctypes.c_ulong
    except OSError:
        return out
    for af in (2, 23):                                   # IPv4, IPv6
        size = ctypes.c_ulong(0)
        iph.GetExtendedTcpTable(None, ctypes.byref(size), 0, af, 5, 0)   # 5 = OWNER_PID_ALL
        size.value += 8192
        buf = ctypes.create_string_buffer(size.value)
        if iph.GetExtendedTcpTable(buf, ctypes.byref(size), 0, af, 5, 0) != 0:
            continue
        for state, ip, port, pid in _parse_tcp_rows(buf.raw, af):
            if state != 5 or pid in (0, 4):              # nur ESTABLISHED, nicht System
                continue
            try:
                a = ipaddress.ip_address(ip)
            except ValueError:
                continue
            if not a.is_global or a.is_multicast:
                continue
            name = _proc_name(pid)
            if name:
                out.append((name, ip, port, af == 23))
    return out


def net_apps():
    """[(prozessname, anzahl_verbindungen)] alphabetisch."""
    cnt = Counter(c[0] for c in list_connections())
    return sorted(cnt.items(), key=lambda kv: kv[0].lower())


class _Icmp:
    def __init__(self):
        self.dll = ctypes.WinDLL("iphlpapi", use_last_error=True)
        self.dll.IcmpCreateFile.restype = ctypes.c_void_p
        self.dll.IcmpSendEcho.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p,
                                          ctypes.c_ushort, ctypes.c_void_p, ctypes.c_void_p,
                                          ctypes.c_uint32, ctypes.c_uint32]
        self.dll.IcmpSendEcho.restype = ctypes.c_uint32
        self.h = self.dll.IcmpCreateFile()
        if not self.h or self.h == ctypes.c_void_p(-1).value:
            raise OSError("ICMP nicht verfügbar")
        self.buf = ctypes.create_string_buffer(256)

    def ping(self, ip, timeout_ms=1000):
        addr = struct.unpack("<L", socket.inet_aton(ip))[0]
        n = self.dll.IcmpSendEcho(self.h, addr, b"TTT-ping", 8, None, self.buf,
                                  len(self.buf), timeout_ms)
        if n == 0:
            return None
        status, rtt = struct.unpack_from("<II", self.buf.raw, 4)
        return float(rtt) if status == 0 else None


def tcp_ping(ip, port, v6=False, timeout=1.0):
    """Ersatz, wenn ICMP blockiert ist: Dauer des TCP-Verbindungsaufbaus (≈ 1 Round-Trip)."""
    s = socket.socket(socket.AF_INET6 if v6 else socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    t0 = time.perf_counter()
    try:
        s.connect((ip, port))
        return (time.perf_counter() - t0) * 1000.0
    except OSError as e:
        if getattr(e, "winerror", None) == 10061:        # Verbindung abgelehnt = Antwort kam an
            return (time.perf_counter() - t0) * 1000.0
        return None
    finally:
        s.close()


class NetMonitor:
    """Misst laufend die Latenz zu einem Ziel: allgemein, eigener Host oder Server einer Anwendung."""

    def __init__(self):
        self.lock = threading.Lock()
        self.mode = ("auto", "")
        self.samples = deque(maxlen=40)
        self.info = {"status": "…", "target": "", "label": "", "method": ""}
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._icmp = None
        self._icmp_fail = 0
        self._last_method = ""
        self._tgt_key = None
        self._app_cache = (0.0, None)
        self._dns = {}

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()
        self._wake.set()

    def set_mode(self, mode):
        with self.lock:
            self.mode = mode
            self.samples.clear()
            self.info = {"status": "…", "target": "", "label": "", "method": ""}
        self._tgt_key = None
        self._app_cache = (0.0, None)
        self._wake.set()

    def clear(self):
        with self.lock:
            self.samples.clear()

    def _resolve(self, mode):
        kind = mode[0]
        if kind == "auto":                               # Programm im Vordergrund
            _pid, fg = foreground_proc()
            if fg:
                hit = self._resolve(("app", fg))
                if hit[0] is not None:
                    return hit
                tgt, err = self._resolve(("internet", "1.1.1.1"))
                if tgt:
                    return (tgt[0], tgt[1], tgt[2], tr("%s: keine TCP-Verbindung → Internet") % fg), None
                return tgt, err
            return self._resolve(("internet", "1.1.1.1"))
        if kind in ("internet", "custom"):
            host = (mode[1] if len(mode) > 1 else "").strip()
            if not host:
                return None, tr("Ziel eingeben")
            hit = self._dns.get(host)
            if not hit or time.time() - hit[2] > 60:
                try:
                    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
                    v4 = [i[4][0] for i in infos if i[0] == socket.AF_INET]
                    v6 = [i[4][0] for i in infos if i[0] == socket.AF_INET6]
                    ip, is6 = (v4[0], False) if v4 else (v6[0], True)
                except (OSError, IndexError):
                    return None, tr("Host nicht gefunden")
                hit = (ip, is6, time.time())
                self._dns[host] = hit
            return (hit[0], 443, hit[1], tr("Internet") if kind == "internet" else host), None
        now = time.time()                                # Anwendung
        if now - self._app_cache[0] > 3.0 or (self._app_cache[1] and self._app_cache[1][3] != mode[1]):
            conns = [c for c in list_connections() if c[0].lower() == mode[1].lower()]
            best = None
            if conns:
                (ip, port, v6), _n = Counter((c[1], c[2], c[3]) for c in conns).most_common(1)[0]
                best = (ip, port, v6, mode[1])
            self._app_cache = (now, best)
        if not self._app_cache[1]:
            return None, tr("keine aktive Verbindung")
        return self._app_cache[1], None

    def _measure(self, ip, port, v6):
        if not v6 and self._icmp_fail < 3:
            try:
                if self._icmp is None:
                    self._icmp = _Icmp()
                rtt = self._icmp.ping(ip)
            except Exception:
                rtt, self._icmp_fail = None, 3
            if rtt is not None:
                self._icmp_fail = 0
                return rtt, "ICMP"
            self._icmp_fail += 1
            if self._icmp_fail < 3:
                return None, "ICMP"
        return tcp_ping(ip, port, v6), "TCP"

    def _loop(self):
        while not self._stop.is_set():
            t0 = time.monotonic()
            period = 1.0
            try:
                tgt, status = self._resolve(self.mode)
                if tgt is None:
                    with self.lock:
                        self.info = {"status": status, "target": "", "label": "", "method": ""}
                    period = 1.5
                else:
                    ip, port, v6, label = tgt
                    if (ip, port) != self._tgt_key:
                        self._tgt_key, self._icmp_fail, self._last_method = (ip, port), 0, ""
                        with self.lock:
                            self.samples.clear()
                    rtt, method = self._measure(ip, port, v6)
                    if method == "TCP":
                        period = 2.0                     # Zielserver nicht mit Verbindungen fluten
                    with self.lock:
                        if method == "TCP" and self._last_method == "ICMP":
                            self.samples.clear()         # frühere ICMP-Aussetzer verwerfen
                        self.samples.append(rtt)
                        self.info = {"status": "ok", "target": ip, "label": label, "method": method}
                    self._last_method = method
            except Exception as e:
                with self.lock:
                    self.info = {"status": tr("Fehler: %s") % e, "target": "", "label": "", "method": ""}
            self._wake.wait(max(0.1, period - (time.monotonic() - t0)))
            self._wake.clear()

    def stats(self):
        with self.lock:
            info = dict(self.info)
            data = list(self.samples)
        if info["status"] == "…":
            return None
        st = dict(info)
        if info["status"] != "ok":
            return st
        valid = [v for v in data if v is not None]
        st["n"] = len(data)
        st["cur"] = data[-1] if data else None
        if valid:
            st["avg"] = sum(valid) / len(valid)
            diffs = [abs(a - b) for a, b in zip(valid, valid[1:])]
            st["jitter"] = sum(diffs) / len(diffs) if diffs else 0.0
        recent = data[-20:]
        st["loss"] = 100.0 * sum(1 for v in recent if v is None) / len(recent) if recent else 0.0
        return st


# ---------------------------------------------------------------------------
# Updates über GitHub-Releases + Patch Notes
# ---------------------------------------------------------------------------
GITHUB_REPO = "CreatorWBaby/TimeTaskTweak"
INSTALLER_ASSET = "TimeTaskTweak_Installer.exe"
_EXE_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
# Store-Version: Datei "store.flag" neben der EXE schaltet den Updater ab (der Store aktualisiert selbst)
UPDATER_ENABLED = not os.path.exists(os.path.join(_EXE_DIR, "store.flag"))


def _ver_tuple(v):
    nums = re.findall(r"\d+", str(v))
    return tuple(int(x) for x in nums[:3]) or (0,)


def _curl_exe():
    p = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
    return p if os.path.isfile(p) else None


def _is_tls_error(e):
    t = (repr(e) + " " + repr(getattr(e, "reason", ""))).lower()
    return "ssl" in t or "certificate" in t or "tls" in t


def _http_get(url, timeout=10, accept=None):
    """Lädt eine URL. V6.7: Schlägt die Verbindung wegen des Zertifikats fehl (auf manchen PCs fehlen
    Windows noch Stammzertifikate, die nur der Windows-eigene Download automatisch nachlädt) oder wegen
    Proxy/Firewall, wird es mit dem in Windows eingebauten curl.exe erneut versucht."""
    headers = {"User-Agent": "TimeTaskTweak/" + APP_VERSION}
    if accept:
        headers["Accept"] = accept
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError:
        raise
    except Exception as e:
        curl = _curl_exe()
        if not curl:
            raise
        cmd = [curl, "-sSfL", "--max-time", str(int(timeout) + 5), "-A", headers["User-Agent"]]
        if accept:
            cmd += ["-H", "Accept: " + accept]
        try:
            r = subprocess.run(cmd + [url], capture_output=True, timeout=timeout + 10,
                               creationflags=CREATE_NO_WINDOW)
        except Exception:
            raise e
        if r.returncode != 0 or not r.stdout:
            raise e
        return r.stdout


def _http_json(url, timeout=10):
    return json.loads(_http_get(url, timeout, "application/vnd.github+json").decode("utf-8"))


def update_error_text(e):
    """Verständliche Fehlermeldung für den Updater."""
    code = getattr(e, "code", None)
    if code in (403, 429):
        return tr("GitHub hat zu viele Anfragen von deiner Internetverbindung gezählt. Bitte später noch einmal versuchen.")
    if _is_tls_error(e):
        return tr("Sichere Verbindung zu GitHub nicht möglich (Zertifikat). Uhrzeit/Datum des PCs prüfen oder Antivirus-Webschutz kurz deaktivieren.")
    if isinstance(e, OSError) and getattr(e, "winerror", None) == 225:
        return tr("Der Virenschutz hat den Installer blockiert.")
    if isinstance(e, (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError)):
        return tr("GitHub nicht erreichbar (kein Internet, Proxy oder Firewall).")
    return str(e) or e.__class__.__name__


def _release_info(d):
    asset = next((a for a in d.get("assets", []) if a.get("name") == INSTALLER_ASSET), None)
    return {
        "tag": d.get("tag_name", ""),
        "version": d.get("tag_name", "").lstrip("vV"),
        "body": d.get("body") or "",
        "url": asset.get("browser_download_url") if asset else None,
        "size": asset.get("size") if asset else None,
        "sha256": (asset.get("digest") or "").replace("sha256:", "") if asset else "",
    }


def fetch_latest_release():
    try:
        return _release_info(_http_json("https://api.github.com/repos/%s/releases/latest" % GITHUB_REPO))
    except Exception as e:
        # V6.7: GitHub-API gesperrt/limitiert (z. B. 60 Anfragen pro Stunde je Internetanschluss,
        # Schul-/Firmennetz) -> neueste Version über die normale Release-Seite ermitteln.
        try:
            return _release_from_web()
        except Exception:
            raise e


def _release_from_web():
    url = "https://github.com/%s/releases/latest" % GITHUB_REPO
    req = urllib.request.Request(url, headers={"User-Agent": "TimeTaskTweak/" + APP_VERSION}, method="HEAD")
    with urllib.request.urlopen(req, timeout=10) as r:
        final = r.geturl()
    m = re.search(r"/releases/tag/([^/?#]+)", final)
    if not m:
        raise OSError("keine Version gefunden")
    tag = urllib.parse.unquote(m.group(1))
    body = ""
    try:                                    # Patch Notes aus dem CHANGELOG des Releases
        txt = _http_get("https://raw.githubusercontent.com/%s/%s/CHANGELOG.md" % (GITHUB_REPO, tag)).decode("utf-8")
        mm = re.search(r"(?ms)^## V%s[^\r\n]*\r?\n(.*?)(?=^## V|\Z)" % re.escape(tag.lstrip("vV")), txt)
        body = mm.group(1).strip() if mm else ""
    except Exception:
        pass
    return {"tag": tag, "version": tag.lstrip("vV"), "body": body,
            "url": "https://github.com/%s/releases/download/%s/%s" % (GITHUB_REPO, tag, INSTALLER_ASSET),
            "size": None, "sha256": ""}


def fetch_release_by_tag(tag):
    return _release_info(_http_json("https://api.github.com/repos/%s/releases/tags/%s" % (GITHUB_REPO, tag)))


def pick_notes(body):
    """Patch Notes in der gewählten Sprache. Format im Release: Abschnitte [de] / [en] / [ru]."""
    parts = {}
    cur = None
    for line in body.replace("\r", "").split("\n"):
        m = re.fullmatch(r"\s*\[(de|en|ru)\]\s*", line, re.I)
        if m:
            cur = m.group(1).lower()
            parts[cur] = []
        elif cur:
            parts[cur].append(line)
    if parts:
        txt = "\n".join(parts.get(LANG) or parts.get("en") or parts.get("de") or []).strip()
        if txt:
            return txt
    return body.strip() or "–"


def download_installer(info, dest, progress_cb):
    url = info["url"]
    if not url or not url.lower().startswith("https://"):
        raise OSError("kein Download")
    try:
        _download_urllib(info, url, dest, progress_cb)
    except urllib.error.HTTPError:
        raise
    except Exception as e:
        # V6.7: Zertifikat/Proxy-Probleme -> mit dem Windows-eigenen curl.exe erneut versuchen
        curl = _curl_exe()
        if not curl:
            raise
        progress_cb(-1)
        try:
            r = subprocess.run([curl, "-sSfL", "--retry", "2", "--max-time", "900",
                                "-A", "TimeTaskTweak/" + APP_VERSION, "-o", dest, url],
                               capture_output=True, timeout=960, creationflags=CREATE_NO_WINDOW)
        except Exception:
            raise e
        if r.returncode != 0 or not os.path.isfile(dest):
            raise e
        _check_download(info, dest)


def _check_download(info, dest):
    h = hashlib.sha256()
    with open(dest, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    if info.get("size") and os.path.getsize(dest) != info["size"]:
        raise OSError(tr("unvollständiger Download"))
    if info.get("sha256") and h.hexdigest().lower() != info["sha256"].lower():
        raise OSError(tr("Prüfsumme stimmt nicht"))


def _download_urllib(info, url, dest, progress_cb):
    req = urllib.request.Request(url, headers={"User-Agent": "TimeTaskTweak/" + APP_VERSION})
    h = hashlib.sha256()
    done = 0
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or info.get("size") or 0)
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if total:
                progress_cb(int(done * 100 / total))
    if info.get("size") and done != info["size"]:
        raise OSError(tr("unvollständiger Download"))
    if info.get("sha256") and h.hexdigest().lower() != info["sha256"].lower():
        raise OSError(tr("Prüfsumme stimmt nicht"))


def _reg_get(name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def _reg_set(name, value):
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\TimeTaskTweak") as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# MSI Afterburner: Werte aus dem Shared Memory "MAHMSharedMemory" lesen
# ---------------------------------------------------------------------------
class AfterburnerReader:
    """Liest die Überwachungswerte von MSI Afterburner (nur lesend).
    read() gibt {Quellname: (Wert, Einheit, GPU-Index)} zurück, oder None, wenn Afterburner nicht läuft."""
    NAME = "MAHMSharedMemory"
    SIGNATURE = 0x4D41484D          # "MAHM"
    DEAD = 0xDEAD                   # Afterburner wurde beendet
    FILE_MAP_READ = 0x0004
    _STR = 260                      # MAX_PATH

    def __init__(self):
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._open = k32.OpenFileMappingW
        self._open.restype = wt.HANDLE
        self._open.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
        self._map = k32.MapViewOfFile
        self._map.restype = ctypes.c_void_p
        self._map.argtypes = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
        self._unmap = k32.UnmapViewOfFile
        self._unmap.argtypes = [ctypes.c_void_p]
        self._close = k32.CloseHandle
        self._close.argtypes = [wt.HANDLE]

    def read(self):
        h = self._open(self.FILE_MAP_READ, False, self.NAME)
        if not h:
            return None
        try:
            base = self._map(h, self.FILE_MAP_READ, 0, 0, 0)
            if not base:
                return None
            try:
                sig, _ver, hsize, n, esize = struct.unpack_from("<5I", ctypes.string_at(base, 20))
                if sig == self.DEAD or sig != self.SIGNATURE or not (0 < n < 1024) or esize < 5 * self._STR + 24:
                    return None
                raw = ctypes.string_at(base + hsize, n * esize)
            finally:
                self._unmap(base)
        finally:
            self._close(h)
        out = {}
        for i in range(n):
            o = i * esize
            name = raw[o:o + self._STR].split(b"\0", 1)[0].decode("latin-1").strip()
            unit = raw[o + self._STR:o + 2 * self._STR].split(b"\0", 1)[0].decode("latin-1").strip()
            val, = struct.unpack_from("<f", raw, o + 5 * self._STR)
            gpu, = struct.unpack_from("<I", raw, o + 5 * self._STR + 16)
            if not name or val != val or abs(val) >= 1e37:      # NaN / FLT_MAX = kein Wert
                continue
            name = re.sub(r"^gpu\d+ ", "gpu ", name.lower())      # Multi-GPU: "GPU1 temperature" -> "gpu temperature"
            out.setdefault(name, {}).setdefault(gpu, (val, unit))
        return out


def ab_main_gpu(vals):
    """Index der eigentlichen Grafikkarte (höchster Speicher-/Kerntakt), nicht der Prozessor-Grafik."""
    def per_gpu(nm):
        return vals.get(nm) or vals.get("gpu " + nm) or {}
    gpus = set(g for per in vals.values() for g in per)

    def score(g):
        return tuple(per_gpu(n).get(g, (0, ""))[0] for n in ("memory usage", "core clock", "usage"))
    return max(gpus, key=score) if gpus else 0


def afterburner_text(vals):
    """Hauptwert + Detailzeile für das Overlay. Fehlende Werte werden weggelassen.
    Bei mehreren Grafikkarten (z. B. iGPU + Grafikkarte) wird die mit dem höchsten Speicher-/Kerntakt genommen."""
    def per_gpu(nm):            # "core clock" oder bei Multi-GPU "gpu core clock"
        return vals.get(nm) or vals.get("gpu " + nm) or {}

    best = ab_main_gpu(vals)

    def entry(nm):
        per = per_gpu(nm)
        if not per:
            return None
        return per.get(best) or next(iter(per.values()))

    def get(*names):
        for nm in names:
            e = entry(nm)
            if e:
                return e[0]
        return None

    def fmt(v, f, unit):
        return (f % v) + unit if v is not None else None

    main = [fmt(get("gpu temperature"), "%.0f", " °C"),
            fmt(get("gpu usage"), "%.0f", " %"),
            fmt(get("core clock"), "%.0f", " MHz")]
    fan = get("fan speed")
    detail = [fmt(get("memory clock"), "Mem %.0f", " MHz"),
              fmt(get("memory usage"), "VRAM %.0f", " MB"),
              (tr("Lüfter") + " %.0f %%" % fan) if fan is not None else None,
              fmt(get("power"), "%.0f", " W") if (entry("power") or (0, ""))[1].upper() == "W" else
              fmt(get("power"), "Power %.0f", " %"),
              fmt(get("framerate"), "%.0f", " FPS"),
              fmt(get("cpu temperature"), "CPU %.0f", " °C"),
              fmt(get("cpu usage"), "CPU %.0f", " %")]
    return " · ".join(x for x in main if x), " · ".join(x for x in detail if x)


# ---------------------------------------------------------------------------
# Setting Locker: Spiel-Einstellungen (Grafik + Tastenbelegung) als Profile sichern/anwenden
# ---------------------------------------------------------------------------
import fnmatch
import shutil


def _documents_dir():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            return os.path.expandvars(str(winreg.QueryValueEx(k, "Personal")[0]))
    except OSError:
        return os.path.join(os.path.expanduser("~"), "Documents")


def _steam_dir():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            return os.path.normpath(str(winreg.QueryValueEx(k, "SteamPath")[0]))
    except OSError:
        return r"C:\Program Files (x86)\Steam"


def _local(*parts):
    return os.path.join(os.environ.get("LOCALAPPDATA", ""), *parts)


def _steam_dirs():
    """Steam-Ordner: aus der Registry und zusätzlich auf allen Laufwerken (z. B. A:\\Steam)."""
    cands = [_steam_dir()]
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
    except Exception:
        mask = 0
    for i in range(26):
        if mask & (1 << i):
            drv = "%s:\\" % chr(65 + i)
            for sub in ("Steam", r"Program Files (x86)\Steam", r"Program Files\Steam", r"Games\Steam"):
                cands.append(os.path.join(drv, sub))
    out, seen = [], set()
    for d in cands:
        key = os.path.normcase(os.path.normpath(d))
        if key not in seen and os.path.isdir(os.path.join(d, "userdata")):
            seen.add(key)
            out.append(d)
    return out


def _cs2_roots():
    """Pro Steam-Konto der Ordner 730 (local = lokale Werte, remote = Steam-Cloud-Kopie)."""
    out = []
    for steam in _steam_dirs():
        base = os.path.join(steam, "userdata")
        try:
            for sid in os.listdir(base):
                d = os.path.join(base, sid, "730")
                if os.path.isdir(os.path.join(d, "local")) or os.path.isdir(os.path.join(d, "remote")):
                    out.append(("steam730_" + sid, d))
        except OSError:
            pass
    return out


def _cod_roots():
    """Neuere CoD-Teile (Warzone ab 2024) speichern unter AppData\\Local\\Activision, ältere unter Dokumente."""
    docs = _documents_dir()
    cands = [("Activision_Call_of_Duty", _local("Activision", "Call of Duty", "players"))]
    for name in ("Call of Duty", "Call of Duty Modern Warfare", "Call of Duty HQ"):
        cands.append((name.replace(" ", "_"), os.path.join(docs, name, "players")))
    return [(k, d) for k, d in cands if os.path.isdir(d)]


# Pro Spiel: Anzeigename, Prozessnamen, Ordner-Finder -> [(Schlüssel, Ordner)], Dateimuster, Hinweis
SL_GAMES = {
    "fortnite": {
        "name": "Fortnite",
        "procs": ["FortniteClient-Win64-Shipping.exe", "FortniteClient-Win64-Shipping_EAC_EOS.exe",
                  "FortniteClient-Win64-Shipping_BE.exe", "FortniteClient-Win64-Shipping_EAC.exe", "FortniteLauncher.exe"],
        "roots": lambda: [("fn", d) for d in [_local("FortniteGame", "Saved", "Config")] if os.path.isdir(d)],
        "patterns": ["GameUserSettings.ini", "Input.ini", "Game.ini", "Engine.ini", "ClientSettings.Sav"],
        "note": "Grafik wird zuverlässig angewendet. Maus und Tasten lädt Fortnite beim Login aus deinem Epic-Konto (Cloud) – sie werden gesichert und angezeigt, aber Fortnite überschreibt sie beim Start mit den Werten deines Kontos.",
    },
    "cs2": {
        "name": "Counter-Strike 2",
        "procs": ["cs2.exe", "steam.exe"],
        "roots": _cs2_roots,
        "patterns": ["*.vcfg", "*.vcfg_lastclouded", "*.cfg", "cs2_video.txt"],
        "note": "Gesichert werden Video-Einstellungen, Maus, Tastenbelegung und Konsolenwerte aller Steam-Konten – lokal und die Steam-Cloud-Kopie. Steam zuerst schließen, dann anwenden.",
    },
    "valorant": {
        "name": "VALORANT",
        "procs": ["VALORANT-Win64-Shipping.exe", "VALORANT.exe"],
        "roots": lambda: [("config", d) for d in [_local("VALORANT", "Saved", "Config")] if os.path.isdir(d)],
        "patterns": ["*.ini", "BackupKeybinds.json"],
        "note": "Grafik und Mausempfindlichkeit werden lokal gesichert. Die Tastenbelegung speichert Riot im Konto (Cloud); lokal liegt nur eine Kopie (BackupKeybinds.json) – sie wird angezeigt und gesichert, beim Login kann Riot sie aber überschreiben.",
    },
    "warzone": {
        "name": "Call of Duty: Warzone",
        "procs": ["cod.exe", "ModernWarfare.exe", "BlackOps6.exe"],
        "roots": _cod_roots,
        "patterns": ["*"],
        "note": "Gesichert wird der komplette Ordner „players“ (Grafik, Maus, Tastenbelegung – auch die nicht lesbaren Binärdateien). Activision gleicht einen Teil zusätzlich mit deinem Konto ab.",
    },
}
SL_DIR = os.path.join(_documents_dir(), "TimeTaskTweak", "Setting Locker")
SL_AUTO = "_Vor letztem Anwenden"
SL_MAX_FILE = 20 * 1024 * 1024


def _safe_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name[:60]


def sl_game_running(gid):
    procs = {p.lower() for p in SL_GAMES[gid]["procs"]}
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                             timeout=10, creationflags=CREATE_NO_WINDOW).stdout
    except Exception:
        return False
    for line in out.splitlines():
        n = line.split(",")[0].strip('"').lower()
        if n in procs:
            return True
    return False


def _sl_iter_files(gid):
    """(Schlüssel, Quellordner, relativer Pfad) aller zu sichernden Dateien."""
    g = SL_GAMES[gid]
    for key, root in g["roots"]():
        for dp, dn, files in os.walk(root):
            dn[:] = [d for d in dn if d.lower() not in ("crashreportclient", "logs", "crashes")]
            for f in files:
                if not any(fnmatch.fnmatch(f.lower(), pat.lower()) for pat in g["patterns"]):
                    continue
                full = os.path.join(dp, f)
                try:
                    if os.path.getsize(full) > SL_MAX_FILE:
                        continue
                except OSError:
                    continue
                yield key, root, os.path.relpath(full, root)


def sl_found(gid):
    return any(True for _ in _sl_iter_files(gid))


def _rmtree_force(path):
    """Ordner löschen, auch wenn darin schreibgeschützte Dateien liegen (z. B. gesperrte ClientSettings.Sav).
    shutil.rmtree(ignore_errors=True) ließ solche Dateien still liegen -> Profil-Sicherung schlug fehl."""
    def onerror(func, p, _exc):
        try:
            os.chmod(p, 0o666)
            func(p)
        except OSError:
            pass
    if os.path.isdir(path):
        shutil.rmtree(path, onerror=onerror)


def sl_profiles(gid):
    d = os.path.join(SL_DIR, gid)
    try:
        names = [n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n)) and not n.endswith(".tmp")]
    except OSError:
        return []
    return sorted(names, key=lambda n: (n == SL_AUTO, n.lower()))


def sl_save(gid, name):
    name = _safe_name(name)
    if not name:
        raise OSError(tr("Bitte einen Profilnamen eingeben."))
    dest = os.path.join(SL_DIR, gid, name)
    tmp = dest + ".tmp"
    _rmtree_force(tmp)
    n = 0
    for key, root, rel in _sl_iter_files(gid):
        target = os.path.join(tmp, key, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        srcf = os.path.join(root, rel)
        if gid == "fortnite" and rel.lower() == "clientsettings.sav":
            srcf = fn_newer_tmp() or srcf      # gesperrte .Sav ist veraltet -> Fortnites letzte Speicherung nehmen
        shutil.copy2(srcf, target)
        os.chmod(target, 0o666)          # Sperre (Schreibschutz) nicht mit ins Profil übernehmen
        n += 1
    if not n:
        _rmtree_force(tmp)
        raise OSError(tr("Keine Einstellungsdateien gefunden. Starte das Spiel einmal und ändere eine Einstellung."))
    _rmtree_force(dest)
    os.replace(tmp, dest)
    return n


def _file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sl_apply(gid, name, lock=None):
    """lock: True/False = Fortnite-Sperre danach setzen/aufheben, None = vorherigen Zustand beibehalten."""
    if sl_game_running(gid):
        raise OSError(tr("Bitte zuerst das Spiel schließen.") + (" " + tr("Bei CS2 auch Steam komplett beenden.") if gid == "cs2" else ""))
    src = os.path.join(SL_DIR, gid, name)
    if not os.path.isdir(src):
        raise OSError(tr("Profil nicht gefunden."))
    roots = dict(SL_GAMES[gid]["roots"]())
    if name != SL_AUTO:
        try:
            sl_save(gid, SL_AUTO)              # aktuellen Stand automatisch sichern
        except OSError:
            pass
    was_locked = bool(fn_lock_state()) if gid == "fortnite" else False
    if gid == "fortnite":
        fn_set_lock(False)
    n = 0
    for key in os.listdir(src):
        root = roots.get(key)
        if not root:
            continue                            # z. B. Steam-Konto existiert hier nicht
        kdir = os.path.join(src, key)
        for dp, _dn, files in os.walk(kdir):
            for f in files:
                rel = os.path.relpath(os.path.join(dp, f), kdir)
                target = os.path.join(root, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                if os.path.exists(target):
                    os.chmod(target, 0o666)     # Schreibschutz aufheben
                srcf = os.path.join(dp, f)
                shutil.copyfile(srcf, target)
                # WICHTIG: Zeitstempel auf "jetzt" setzen. Mit dem alten Zeitstempel hält Fortnite/Steam
                # die Cloud-Kopie für neuer und spielt beim Start wieder die alten Einstellungen ein.
                os.utime(target, None)
                if _file_hash(srcf) != _file_hash(target):
                    raise OSError(tr("Datei konnte nicht geschrieben werden: %s") % target)
                n += 1
    if not n:
        raise OSError(tr("Das Profil passt nicht zu den Ordnern auf diesem PC."))
    if gid == "fortnite":
        # Liegengebliebene ClientSettings.Sav.tmp (Fortnite konnte wegen der Sperre nicht speichern) entfernen –
        # sie ist jetzt im Auto-Backup gesichert und würde sonst als "neuere" Fortnite-Speicherung gelten.
        try:
            os.remove(_fn_sav() + ".tmp")
        except OSError:
            pass
        fn_set_lock(was_locked if lock is None else lock)
    return n


# --- Einstellungen automatisch auslesen (für die Anzeige im Setting Locker) ---
_UE_QUAL = {"0": "Niedrig", "1": "Mittel", "2": "Hoch", "3": "Episch", "4": "Cinematic"}
_UE_WIN = {"0": "Vollbild", "1": "Fenster-Vollbild", "2": "Fenster"}
_ONOFF = {"0": "Aus", "1": "An", "false": "Aus", "true": "An", "False": "Aus", "True": "An"}


def _read_text(path):
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            with open(path, encoding=enc) as f:
                s = f.read()
            if "\x00" not in s:
                return s
        except (UnicodeError, OSError):
            continue
    return ""


def _parse_ini(s):
    d = {}
    for line in s.splitlines():
        if "=" in line and not line.lstrip().startswith((";", "#", "[")):
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    return d


def _parse_vcfg(s):
    return dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', s))


def _parse_cst(s):
    d = {}
    for m in re.finditer(r'^\s*([A-Za-z][A-Za-z0-9_]*)(?:@\d+)?[^=\n]*=\s*"?([^"\n]*?)"?\s*(?://.*)?$', s, re.M):
        d[m.group(1)] = m.group(2).strip()
    return d


def _gvas_tokens(b):
    """Alle lesbaren, längenpräfixierten Strings einer Unreal-.sav-Datei: [(Offset, Text)]."""
    out = []
    i, n = 0, len(b) - 4
    while i < n:
        ln = int.from_bytes(b[i:i + 4], "little", signed=True)
        if 1 < ln < 200 and i + 4 + ln <= len(b) and b[i + 3 + ln] == 0:
            s = b[i + 4:i + 3 + ln]
            if all(32 <= c < 127 for c in s):
                out.append((i, s.decode("ascii")))
                i += 4 + ln
                continue
        i += 1
    return out


def _gvas_float(b, off_after_type):
    """Wert einer FloatProperty: Größe 4 suchen, danach (nach 1 Byte) der Float."""
    w = b[off_after_type:off_after_type + 24]
    j = w.find(b"\x04\x00\x00\x00")
    if j < 0 or off_after_type + j + 9 > len(b):
        return None
    return struct.unpack_from("<f", b, off_after_type + j + 5)[0]


def parse_fortnite_sav(path):
    """Maus-Werte und Tastenbelegung aus Fortnites ClientSettings.Sav."""
    try:
        with open(path, "rb") as f:
            b = f.read()
    except OSError:
        return {}, []
    tok = _gvas_tokens(b)
    vals = {}
    for k, (off, s) in enumerate(tok[:-1]):
        if s in ("MouseSensitivityX", "MouseSensitivityY", "MouseSensitivity", "ADSMouseSensitivityX",
                 "TargetingMouseSensitivityX", "ScopedMouseSensitivityX", "bInvertMouse") and \
                tok[k + 1][1] in ("FloatProperty", "BoolProperty") and s not in vals:
            o2 = tok[k + 1][0] + 4 + len(tok[k + 1][1]) + 1
            if tok[k + 1][1] == "FloatProperty":
                v = _gvas_float(b, o2)
                if v is not None and 0 <= v < 1000:
                    vals[s] = v
            else:
                w = b[o2:o2 + 12]
                vals[s] = any(w[-3:])
    binds, seen = [], set()
    action, keys, want = None, [], False
    for k, (off, s) in enumerate(tok):
        if s == "ActionName" and k + 2 < len(tok) and tok[k + 1][1] == "NameProperty":
            if action and action not in seen:
                seen.add(action)
                binds.append((action, " / ".join(x for x in keys if x and x != "None") or "–"))
            action, keys = tok[k + 2][1], []
        elif s == "KeyName" and k + 2 < len(tok) and tok[k + 1][1] == "NameProperty" and action:
            keys.append(tok[k + 2][1])
    if action and action not in seen:
        binds.append((action, " / ".join(x for x in keys if x and x != "None") or "–"))
    return vals, binds


def _sl_files(gid, base=None):
    """(Dateiname klein, Pfad) aus den Live-Ordnern oder aus einem gespeicherten Profil."""
    if base:
        for dp, _dn, files in os.walk(base):
            for f in files:
                yield f.lower(), os.path.join(dp, f)
    else:
        for key, root, rel in _sl_iter_files(gid):
            path = os.path.join(root, rel)
            if gid == "fortnite" and rel.lower() == "clientsettings.sav":
                path = fn_newer_tmp() or path
            yield os.path.basename(rel).lower(), path


def _ue_summary(d):
    out = []
    if d.get("ResolutionSizeX"):
        out.append(("Auflösung", "%s × %s" % (d.get("ResolutionSizeX"), d.get("ResolutionSizeY", "?"))))
    fm = d.get("LastConfirmedFullscreenMode") or d.get("FullscreenMode")
    if fm:
        out.append(("Anzeigemodus", tr(_UE_WIN.get(fm, fm))))
    if d.get("FrameRateLimit"):
        v = d["FrameRateLimit"].split(".")[0]
        out.append(("FPS-Limit", tr("unbegrenzt") if v in ("0", "") else v))
    if d.get("bUseVSync"):
        out.append(("VSync", tr(_ONOFF.get(d["bUseVSync"], d["bUseVSync"]))))
    for k, lab in (("sg.ResolutionQuality", "3D-Auflösung %"), ("sg.ViewDistanceQuality", "Sichtweite"),
                   ("sg.ShadowQuality", "Schatten"), ("sg.TextureQuality", "Texturen"),
                   ("sg.EffectsQuality", "Effekte"), ("sg.PostProcessQuality", "Nachbearbeitung"),
                   ("sg.AntiAliasingQuality", "Kantenglättung"), ("sg.FoliageQuality", "Vegetation")):
        if k in d:
            v = d[k].split(".")[0]
            out.append((lab, v if "%" in lab else tr(_UE_QUAL.get(v, v))))
    if d.get("PreferredRHI"):
        out.append(("Rendering", d["PreferredRHI"].upper().replace("DX", "DirectX ")))
    return out


def sl_detect(gid, base=None):
    """Liest die wichtigsten Einstellungen automatisch aus: [(Bereich, [(Name, Wert), …])]."""
    groups = []
    files = list(_sl_files(gid, base))
    if gid in ("apex", "overwatch", "r6"):
        groups = sl_detect_more(gid, files)
    elif gid in ("fortnite", "valorant"):
        d = {}
        for name, path in files:
            if name == "gameusersettings.ini":
                d.update(_parse_ini(_read_text(path)))
        g = _ue_summary(d)
        if g:
            groups.append(("Grafik", g))
        if gid == "fortnite":
            ctrl = []
            if "bDisableMouseAcceleration" in d:
                ctrl.append(("Mausbeschleunigung", tr("Aus") if d["bDisableMouseAcceleration"] == "True" else tr("An")))
            binds = []
            for name, path in files:
                if name == "clientsettings.sav":
                    vals, binds = parse_fortnite_sav(path)
                    for k, lab in (("MouseSensitivityX", "Empfindlichkeit X"), ("MouseSensitivityY", "Empfindlichkeit Y"),
                                   ("TargetingMouseSensitivityX", "Zielen (ADS)"), ("ScopedMouseSensitivityX", "Zielfernrohr")):
                        if k in vals:
                            ctrl.append((lab, "%.1f %%" % (vals[k] * 100)))
                    if "bInvertMouse" in vals:
                        ctrl.append(("Maus invertiert", tr("An") if vals["bInvertMouse"] else tr("Aus")))
            if ctrl:
                groups.append(("Maus", ctrl))
            if binds:
                groups.append(("Tastenbelegung", binds[:80]))
        if gid == "valorant":
            ctrl = []
            n_binds = 0
            for name, path in files:
                if name == "riotusersettings.ini":
                    s = _read_text(path)
                    for key, lab in (("MouseSensitivity", "Mausempfindlichkeit"), ("MouseSensitivityADS", "Empfindlichkeit beim Zielen"),
                                     ("MouseSensitivityZoomed", "Empfindlichkeit Zoom")):
                        m = re.search(r"::%s=([\d.]+)" % key, s)
                        if m and not any(x[0] == lab for x in ctrl):
                            ctrl.append((lab, "%.3f" % float(m.group(1))))
                    m = re.search(r"::InvertMouse\w*=(\w+)", s)
                    if m:
                        ctrl.append(("Maus invertiert", tr(_ONOFF.get(m.group(1), m.group(1)))))
            if ctrl:
                groups.append(("Maus", ctrl))
            kb = []
            for name, path in files:
                if name == "backupkeybinds.json":
                    try:
                        js = json.loads(_read_text(path))
                    except ValueError:
                        continue
                    for a in js.get("actionMappings", []):
                        if a.get("characterName", "None") != "None" or a.get("key") in (None, "None"):
                            continue
                        mods = "+".join(m.capitalize() for m in ("shift", "ctrl", "alt") if a.get(m))
                        kb.append((a.get("name", "?"), (mods + "+" if mods else "") + a["key"]))
                    break
            if kb:
                groups.append(("Tastenbelegung (lokale Kopie)", kb[:80]))
        else:
            n_binds = sum(len(re.findall(r"(?:ActionMappings|AxisMappings)", _read_text(p)))
                          for n, p in files if n == "input.ini")
            if n_binds:
                groups.append(("Steuerung", [("Tastenbelegungen", str(n_binds))]))
    elif gid == "cs2":
        video, conv, keys = {}, {}, {}
        for name, path in files:
            if name == "cs2_video.txt":
                video.update(_parse_vcfg(_read_text(path)))
            elif name.startswith("cs2_user_convars") or name.startswith("cs2_machine_convars"):
                conv.update(_parse_vcfg(_read_text(path)))
            elif name.startswith("cs2_user_keys"):
                s = _read_text(path)
                m = re.search(r'"bindings"\s*\{(.*?)\}', s, re.S)
                keys.update(_parse_vcfg(m.group(1) if m else s))
        g = []
        if video.get("setting.defaultres"):
            g.append(("Auflösung", "%s × %s" % (video["setting.defaultres"], video.get("setting.defaultresheight", "?"))))
        if "setting.fullscreen" in video:
            mode = "Vollbild" if video["setting.fullscreen"] == "1" else \
                ("Fenster-Vollbild" if video.get("setting.nowindowborder") == "1" else "Fenster")
            g.append(("Anzeigemodus", tr(mode)))
        for k, lab in (("setting.mat_vsync", "VSync"), ("setting.videocfg_shadow_quality", "Schatten"),
                       ("setting.videocfg_texture_detail", "Texturen"), ("setting.videocfg_particle_detail", "Effekte"),
                       ("setting.msaa_samples", "MSAA"), ("setting.shaderquality", "Shader-Qualität"),
                       ("setting.r_low_latency", "NVIDIA Reflex"), ("setting.r_texturefilteringquality", "Texturfilter")):
            if k in video:
                v = video[k]
                if lab in ("VSync",):
                    v = tr(_ONOFF.get(v, v))
                elif lab in ("Schatten", "Texturen", "Effekte"):
                    v = tr({"0": "Niedrig", "1": "Mittel", "2": "Hoch", "3": "Sehr hoch"}.get(v, v))
                g.append((lab, v))
        if "fps_max" in conv:
            g.append(("FPS-Limit", tr("unbegrenzt") if conv["fps_max"] in ("0", "0.0") else conv["fps_max"]))
        if g:
            groups.append(("Grafik", g))
        c = []
        for k, lab in (("sensitivity", "Mausempfindlichkeit"), ("zoom_sensitivity_ratio", "Zoom-Empfindlichkeit"),
                       ("m_yaw", "m_yaw"), ("m_rawinput", "Raw Input"),
                       ("volume", "Lautstärke"), ("cl_crosshairstyle", "Fadenkreuz-Stil"), ("cl_crosshaircolor", "Fadenkreuz-Farbe")):
            if k in conv:
                c.append((lab, conv[k]))
        if c:
            groups.append(("Maus & Spiel", c))
        if keys:
            groups.append(("Tastenbelegung", sorted(((k.upper(), v) for k, v in keys.items()), key=lambda x: x[1])[:40]))
    elif gid == "warzone":
        d = {}
        # Text-Einstellungen (s.*.txt = System/Grafik, g.*.txt = Spiel/Maus); neueste CoD-Version zuletzt
        txt = [(n, p) for n, p in files if n.endswith(".cst") or re.search(r"\.txt\d?$", n)]
        txt.sort(key=lambda x: (re.findall(r"cod(\d+)", x[0]) or ["0"])[0])
        for name, path in txt:
            d.update(_parse_cst(_read_text(path)))
        cur = [("Resolution", "Auflösung"), ("DisplayMode", "Anzeigemodus"), ("ResolutionMultiplier", "3D-Auflösung %"),
               ("VSync", "VSync"), ("MaxFpsInGame", "FPS-Limit"), ("NvidiaReflex", "NVIDIA Reflex"),
               ("DLSSMode", "DLSS"), ("AMDSuperResolution2Quality", "FSR"), ("TextureQuality", "Texturen"),
               ("ShadowQuality", "Schatten")]
        g = [(lab, d[k]) for k, lab in cur if d.get(k)]
        if g:
            groups.append(("Grafik", g))
        mouse = [("ADSSensitivity", "Empfindlichkeit beim Zielen"), ("MouseAcceleration", "Mausbeschleunigung"),
                 ("MouseInvertPitch", "Maus invertiert"), ("Fov", "Sichtfeld (FOV)"),
                 ("MouseLandSensitivityMultiplier", "Fahrzeug-Empfindlichkeit")]
        m = [(lab, d[k]) for k, lab in mouse if d.get(k)]
        if m:
            groups.append(("Maus", m))
        n_bin = sum(1 for n, _p in files if re.search(r"\.b\d?$", n))
        if n_bin:
            groups.append(("Tastenbelegung", [("Gesichert in Binärdateien", str(n_bin))]))
    n = len(files)
    groups.append(("Dateien", [("Gefundene Einstellungsdateien", str(n))]))
    return groups


def sl_installed():
    """Alle Spiele, deren Einstellungen auf diesem PC automatisch gefunden wurden."""
    return [gid for gid in SL_GAMES if sl_found(gid)]


def _fn_sav():
    return _local("FortniteGame", "Saved", "Config", "ClientSettings.Sav")


def _fn_lock_files():
    return [_fn_sav(), _local("FortniteGame", "Saved", "Config", "WindowsClient", "GameUserSettings.ini")]


def fn_lock_state():
    """True, wenn eine der Fortnite-Dateien schreibgeschützt ist; None, wenn Fortnite nicht gefunden wurde."""
    files = [p for p in _fn_lock_files() if os.path.isfile(p)]
    if not files:
        return None
    return any(not (os.stat(p).st_mode & 0o200) for p in files)


def fn_set_lock(lock):
    """Experiment: ClientSettings.Sav und GameUserSettings.ini schreibgeschützt setzen,
    damit Fortnite sie beim Start nicht mit den Werten aus dem Epic-Konto überschreibt."""
    for p in _fn_lock_files():
        if os.path.isfile(p):
            os.chmod(p, 0o444 if lock else 0o666)


def fn_newer_tmp():
    """Fortnite speichert erst nach ClientSettings.Sav.tmp und benennt dann um. Ist die .Sav gesperrt,
    klappt das Umbenennen nicht: die .tmp bleibt liegen und enthält Fortnites echte, neuere Einstellungen."""
    p = _fn_sav()
    t = p + ".tmp"
    try:
        if os.path.getsize(t) > 0 and os.path.getmtime(t) > os.path.getmtime(p):
            return t
    except OSError:
        pass
    return None


def sl_delete(gid, name):
    _rmtree_force(os.path.join(SL_DIR, gid, name))


# ---------------------------------------------------------------------------
# Weitere Spiele für den Setting Locker (V6.4)
# ---------------------------------------------------------------------------
def _saved_games_dir():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            return os.path.expandvars(str(winreg.QueryValueEx(k, "{4C5C32FF-BB9D-43b0-B5B4-2D72E54EAAA4}")[0]))
    except OSError:
        return os.path.join(os.path.expanduser("~"), "Saved Games")


def _dir_root(key, path):
    return [(key, path)] if os.path.isdir(path) else []


SL_GAMES.update({
    "apex": {
        "name": "Apex Legends",
        "procs": ["r5apex.exe", "r5apex_dx12.exe"],
        "roots": lambda: _dir_root("apex", os.path.join(_saved_games_dir(), "Respawn", "Apex")),
        "patterns": ["*.cfg", "videoconfig.txt"],
        "note": "Grafik, Maus und Tastenbelegung liegen lokal und werden vollständig gesichert. Steam/EA-Cloud kann die Datei profile.cfg zurückspielen – dann im Spiel einmal speichern.",
    },
    "overwatch": {
        "name": "Overwatch 2",
        "procs": ["Overwatch.exe"],
        "roots": lambda: _dir_root("ow", os.path.join(_documents_dir(), "Overwatch", "Settings")),
        "patterns": ["Settings_v0.ini", "*.ini"],
        "note": "Grafik wird lokal gesichert und angewendet. Maus, Tasten und Steuerung speichert Blizzard in deinem Battle.net-Konto (Cloud) – die kann kein Programm lokal umstellen.",
    },
    "r6": {
        "name": "Rainbow Six Siege",
        "procs": ["RainbowSix.exe", "RainbowSix_Vulkan.exe", "RainbowSix_BE.exe", "RainbowSixGame.exe"],
        "roots": lambda: _dir_root("r6", os.path.join(_documents_dir(), "My Games", "Rainbow Six - Siege")),
        "patterns": ["GameSettings.ini"],
        "note": "Grafik, Maus und Tastenbelegung liegen lokal (GameSettings.ini pro Konto). Ubisoft Connect kann sie per Cloud-Sync überschreiben – ggf. Cloud-Sync für Siege ausschalten.",
    },
})


def sl_detect_more(gid, files):
    """Auslesen für Apex, Overwatch 2 und Rainbow Six Siege."""
    groups = []
    if gid == "apex":
        conv, video, binds = {}, {}, []
        for name, path in files:
            s = _read_text(path)
            if name == "videoconfig.txt":
                video.update(_parse_vcfg(s))
            elif name.endswith(".cfg"):
                for m in re.finditer(r'^\s*([A-Za-z_][\w.]*)\s+"([^"]*)"\s*$', s, re.M):
                    conv[m.group(1)] = m.group(2)
                for m in re.finditer(r'^\s*bind(?:_US_standard|_held_US_standard|_held)?\s+"([^"]+)"\s+"([^"]+)"', s, re.M):
                    binds.append((m.group(1).upper(), m.group(2)))
        g = []
        if video.get("setting.defaultres"):
            g.append(("Auflösung", "%s × %s" % (video["setting.defaultres"], video.get("setting.defaultresheight", "?"))))
        if "setting.fullscreen" in video:
            mode = "Vollbild" if video["setting.fullscreen"] == "1" else \
                ("Fenster-Vollbild" if video.get("setting.nowindowborder") == "1" else "Fenster")
            g.append(("Anzeigemodus", tr(mode)))
        if "setting.mat_vsync" in video:
            g.append(("VSync", tr(_ONOFF.get(video["setting.mat_vsync"], video["setting.mat_vsync"]))))
        for k, lab in (("setting.csm_enabled", "Schatten"), ("setting.gpu_mem_level", "Texturen"),
                       ("setting.mat_antialias_mode", "Kantenglättung")):
            if k in video:
                g.append((lab, video[k]))
        if g:
            groups.append(("Grafik", g))
        m = [(lab, conv[k]) for k, lab in (("mouse_sensitivity", "Mausempfindlichkeit"),
                                            ("mouse_zoomed_sensitivity_scalar_0", "Zoom-Empfindlichkeit"),
                                            ("m_acceleration", "Mausbeschleunigung"),
                                            ("mouse_use_per_scope_sensitivity_scalars", "Pro-Zielfernrohr-Empfindlichkeit"),
                                            ("gamma", "Gamma")) if k in conv]
        if m:
            groups.append(("Maus", m))
        if binds:
            seen, out = set(), []
            for k, v in binds:
                if (k, v) not in seen:
                    seen.add((k, v))
                    out.append((k, v))
            groups.append(("Tastenbelegung", out[:80]))
    elif gid == "overwatch":
        d = {}
        for name, path in files:
            if name.endswith(".ini"):
                for k, v in _parse_ini(_read_text(path)).items():
                    d[k] = v.strip().strip('"')
        g = []
        if d.get("FullScreenWidth"):
            g.append(("Auflösung", "%s × %s" % (d["FullScreenWidth"], d.get("FullScreenHeight", "?"))))
        for k, lab in (("WindowMode", "Anzeigemodus"), ("FrameRateCap", "FPS-Limit"), ("VerticalSyncEnabled", "VSync"),
                       ("GFXPresetLevel", "Grafikstufe"), ("RenderScale", "3D-Auflösung %"),
                       ("ShadowQuality", "Schatten"), ("TextureQuality", "Texturen"), ("NVIDIAReflex", "NVIDIA Reflex")):
            if d.get(k):
                g.append((lab, d[k]))
        if g:
            groups.append(("Grafik", g))
        groups.append(("Maus", [("Hinweis", tr("Maus & Tasten liegen im Battle.net-Konto (Cloud)"))]))
    elif gid == "r6":
        d = {}
        for name, path in files:
            if name == "gamesettings.ini":
                d.update(_parse_ini(_read_text(path)))
        g = []
        if d.get("ResolutionWidth"):
            g.append(("Auflösung", "%s × %s" % (d["ResolutionWidth"], d.get("ResolutionHeight", "?"))))
        for k, lab in (("WindowMode", "Anzeigemodus"), ("RefreshRate", "Bildwiederholrate"), ("VSync", "VSync"),
                       ("FPSLimit", "FPS-Limit"), ("TextureQuality", "Texturen"), ("ShadowQuality", "Schatten"),
                       ("RenderScaling", "3D-Auflösung %")):
            if k in d:
                g.append((lab, d[k]))
        if g:
            groups.append(("Grafik", g))
        m = [(lab, d[k]) for k, lab in (("MouseYawSensitivity", "Empfindlichkeit X"), ("MousePitchSensitivity", "Empfindlichkeit Y"),
                                         ("MouseSensitivityMultiplierUnit", "Multiplikator"),
                                         ("ADSMouseSensitivityGlobal", "Empfindlichkeit beim Zielen"),
                                         ("InvertMouseAxisY", "Maus invertiert")) if k in d]
        if m:
            groups.append(("Maus", m))
        kb = [(k, v) for k, v in d.items() if re.search(r"(Key|Bind)", k) and v and len(v) < 30]
        if kb:
            groups.append(("Tastenbelegung", kb[:60]))
    return groups


# ---------------------------------------------------------------------------
# Profile exportieren / importieren (Datei *.tttprofile = ZIP mit meta.json)
# ---------------------------------------------------------------------------
import zipfile


def sl_export(gid, name, dest):
    src = os.path.join(SL_DIR, gid, name)
    if not os.path.isdir(src):
        raise OSError(tr("Profil nicht gefunden."))
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("meta.json", json.dumps({"app": "TimeTaskTweak", "version": APP_VERSION,
                                            "game": gid, "name": name}, ensure_ascii=False))
        for dp, _dn, files in os.walk(src):
            for f in files:
                full = os.path.join(dp, f)
                z.write(full, "files/" + os.path.relpath(full, src).replace("\\", "/"))


def sl_import(path):
    """Gibt (Spiel, Profilname) zurück."""
    with zipfile.ZipFile(path) as z:
        try:
            meta = json.loads(z.read("meta.json").decode("utf-8"))
        except (KeyError, ValueError):
            raise OSError(tr("Das ist keine TimeTaskTweak-Profildatei."))
        gid = meta.get("game")
        if gid not in SL_GAMES:
            raise OSError(tr("Unbekanntes Spiel in der Profildatei."))
        base = _safe_name(meta.get("name") or "Import") or "Import"
        name, i = base, 2
        while os.path.exists(os.path.join(SL_DIR, gid, name)):
            name, i = "%s (%d)" % (base, i), i + 1
        dest = os.path.join(SL_DIR, gid, name)
        dest_real = os.path.realpath(dest)
        n = 0
        for info in z.infolist():
            if info.is_dir() or not info.filename.startswith("files/"):
                continue
            rel = info.filename[len("files/"):]
            target = os.path.realpath(os.path.join(dest, rel))
            if not target.startswith(dest_real + os.sep) or info.file_size > SL_MAX_FILE:
                continue                     # Schutz vor manipulierten Pfaden / Riesendateien
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(info) as fsrc, open(target, "wb") as fdst:
                shutil.copyfileobj(fsrc, fdst)
            n += 1
        if not n:
            _rmtree_force(dest)
            raise OSError(tr("Die Profildatei enthält keine Einstellungen."))
    return gid, name


# ---------------------------------------------------------------------------
# Spielmodus: Hintergrundprogramme drosseln, solange ein Spiel läuft (V6.4)
# ---------------------------------------------------------------------------
GB_DEFAULT = ["OneDrive.exe", "msedge.exe", "chrome.exe", "firefox.exe", "opera.exe", "Spotify.exe",
              "EpicGamesLauncher.exe", "Battle.net.exe", "steamwebhelper.exe", "Teams.exe", "ms-teams.exe",
              "Creative Cloud.exe", "AdobeCollabSync.exe", "SearchApp.exe", "PhoneExperienceHost.exe"]
GB_EXTRA_GAMES = ["RocketLeague.exe", "League of Legends.exe", "FortniteClient-Win64-Shipping.exe",
                  "cs2.exe", "VALORANT-Win64-Shipping.exe", "cod.exe", "r5apex.exe", "r5apex_dx12.exe",
                  "Overwatch.exe", "RainbowSix.exe", "RainbowSix_Vulkan.exe", "GTA5.exe", "eldenring.exe",
                  "destiny2.exe", "PUBG-Win64-Shipping.exe", "TslGame.exe", "Marvel-Win64-Shipping.exe",
                  "FragPunk.exe", "DeadlockClient.exe", "project8.exe"]
_LAUNCHERS = {"steam.exe", "fortnitelauncher.exe", "valorant.exe"}


def game_exes():
    s = {x.lower() for x in GB_EXTRA_GAMES}
    for g in SL_GAMES.values():
        s.update(p.lower() for p in g["procs"])
    return s - _LAUNCHERS


def gb_enabled():
    return _ttt_get("GB_Enabled", "0") == "1"


def gb_list():
    raw = _ttt_get("GB_List", "")
    items = [x.strip() for x in raw.split("|") if x.strip()] if raw else list(GB_DEFAULT)
    return items


def gb_save_list(items):
    _ttt_set("GB_List", "|".join(x.strip() for x in items if x.strip()))


_PROCLIST = [0.0, None]
_PROCLIST_LOCK = threading.Lock()


def list_processes():
    """[(name, pid)] aller laufenden Prozesse.
    V6.7: direkt über die Windows-Prozessliste (Toolhelp) statt alle paar Sekunden "tasklist" zu starten.
    tasklist kostete auf langsameren PCs spürbar CPU (und Virenscanner prüfen jeden Start mit).
    Mehrere Aufrufe innerhalb 1 s (Spielerkennung, Game Boost) teilen sich ein Ergebnis."""
    with _PROCLIST_LOCK:
        now = time.monotonic()
        if _PROCLIST[1] is not None and now - _PROCLIST[0] < 1.0:
            return list(_PROCLIST[1])
        res = [(name, pid) for pid, (_par, name) in _snapshot_processes().items() if pid]
        if not res:
            res = _list_processes_tasklist()
        _PROCLIST[0], _PROCLIST[1] = now, res
        return list(res)


def _list_processes_tasklist():
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                             timeout=10, creationflags=CREATE_NO_WINDOW).stdout
    except Exception:
        return []
    res = []
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2:
            try:
                res.append((parts[0].strip('"'), int(parts[1].strip('"'))))
            except ValueError:
                pass
    return res


class GameBoost:
    """Senkt die Priorität ausgewählter Hintergrundprogramme auf 'Niedriger als normal', solange ein Spiel läuft,
    und stellt die ursprüngliche Priorität danach (oder beim Beenden von TimeTaskTweak) wieder her."""
    BELOW_NORMAL = 0x4000
    ACCESS = 0x0200 | 0x0400            # PROCESS_SET_INFORMATION | PROCESS_QUERY_INFORMATION

    def __init__(self):
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.OpenProcess.restype = wt.HANDLE
        self.k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        self.k32.GetPriorityClass.argtypes = [wt.HANDLE]
        self.k32.SetPriorityClass.argtypes = [wt.HANDLE, wt.DWORD]
        self.k32.CloseHandle.argtypes = [wt.HANDLE]
        self.changed = {}               # pid -> (name, ursprüngliche Priorität)
        self.game = None
        self._stop = threading.Event()
        self._lock = threading.Lock()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()
        self.restore()

    def _set(self, pid, prio):
        h = self.k32.OpenProcess(self.ACCESS, False, pid)
        if not h:
            return None
        try:
            old = self.k32.GetPriorityClass(h)
            if prio is not None and self.k32.SetPriorityClass(h, prio):
                return old
            return old if prio is None else None
        finally:
            self.k32.CloseHandle(h)

    def restore(self):
        with self._lock:
            for pid, (_n, old) in list(self.changed.items()):
                if old:
                    self._set(pid, old)
            self.changed.clear()
            self.game = None

    def tick(self):
        if not gb_enabled():
            if self.changed or self.game:
                self.restore()
            return
        procs = list_processes()
        games = game_exes()
        running_game = next((n for n, p in procs if n.lower() in games and not is_no_game_app(n, p)), None)
        if not gb_enabled() or not running_game:
            if self.changed or self.game:
                self.restore()
            return
        targets = {x.lower() for x in gb_list()} - games
        with self._lock:
            self.game = running_game
            alive = {p for _n, p in procs}
            for pid in [p for p in self.changed if p not in alive]:
                self.changed.pop(pid, None)
            for name, pid in procs:
                if name.lower() in targets and pid not in self.changed and pid != os.getpid():
                    old = self._set(pid, self.BELOW_NORMAL)
                    if old:
                        self.changed[pid] = (name, old)

    def _loop(self):
        while not self._stop.wait(5):
            try:
                self.tick()
            except Exception:
                pass

    def status(self):
        with self._lock:
            return self.game, sorted({n for n, _o in self.changed.values()})


GAME_BOOST = None


class GameBoostTweak(Tweak):
    """Kein Windows-Tweak: schaltet den Spielmodus von TimeTaskTweak an/aus (wird sofort wirksam)."""
    def is_on(self, bk):
        return gb_enabled()

    def apply(self, bk):
        _ttt_set("GB_Enabled", "1")
        return True, ""

    def revert(self, bk):
        _ttt_set("GB_Enabled", "0")
        if GAME_BOOST is not None:
            GAME_BOOST.restore()
        return True, ""


TWEAKS.insert(next(i for i, t in enumerate(TWEAKS) if t.group == G_WIN),
              GameBoostTweak("game_boost", "Spielmodus: Hintergrundprogramme drosseln",
                             "Solange ein Spiel läuft, bekommen Browser, Launcher usw. weniger CPU-Vorrang", G_WIN))


# ---------------------------------------------------------------------------
# Tweak-Backup: kompletten Zustand sichern und wiederherstellen (V6.4)
# ---------------------------------------------------------------------------
TB_DIR = os.path.join(_documents_dir(), "TimeTaskTweak", "Tweak-Backups")


def tweak_backup_save(path):
    data = {"app": "TimeTaskTweak", "version": APP_VERSION, "time": time.strftime("%Y-%m-%d %H:%M"),
            "states": {k: v for k, v in get_states().items() if v is not None},
            "originals": load_backup()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def tweak_backup_load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("app") != "TimeTaskTweak" or "states" not in data:
        raise OSError(tr("Das ist keine TimeTaskTweak-Sicherung."))
    return data

# ---------------------------------------------------------------------------
# V6.5: FPS + 1%-Lows (RTSS), Temperatur-Warnung, Hotkeys, Sens-Umrechner, Netzwerk-Check,
#       Gaming-Einstellungen mit einem Klick, Overlay-Design, Profile per Code teilen
# ---------------------------------------------------------------------------
import base64


# --- V6.6: Wallpaper Engine ist kein Spiel ---
# Wallpaper Engine rendert Hintergründe mit DirectX (RTSS misst dann "FPS" für wallpaper64.exe) und startet je nach
# Hintergrund weitere Programme (Web-/Video-/Anwendungs-Hintergründe). Erkannt wird über:
#   1. bekannte EXE-Namen, 2. Programm liegt im Wallpaper-Engine-Ordner, 3. Programm wurde von Wallpaper Engine gestartet.
_WE_EXES = {"wallpaper32.exe", "wallpaper64.exe", "wallpaperservice32.exe", "wallpaperservice64.exe",
            "webwallpaper32.exe", "webwallpaper64.exe", "edgewallpaper32.exe", "edgewallpaper64.exe",
            "wallpaperui.exe", "ui32.exe",
            "applicationwallpaperinject32.exe", "applicationwallpaperinject64.exe", "apputil32.exe", "apputil64.exe",
            "winrtutil32.exe", "winrtutil64.exe", "diagnostics32.exe", "diagnostics64.exe",
            "resourcecompiler32.exe", "resourcecompiler64.exe"}
_WE_DIR_MARKS = ("\\wallpaper_engine\\", "\\wallpaper engine\\")
_WE_CACHE = {}             # pid -> (Ergebnis, Zeit)
_PARENTS = [0.0, {}]       # Zeit, {pid: (eltern-pid, exe-Name)}


# Andere Programme, die RivaTuner als "3D-Programm" misst, die aber keine Spiele sind (V6.6).
_NO_GAME_APPS = {"soundid reference.exe"}
_NO_GAME_DIR_MARKS = ("\\sonarworks\\",)


def is_no_game_app(name, pid=None):
    """True für Wallpaper Engine und andere bekannte Nicht-Spiele (z. B. SoundID Reference)."""
    if name and name.lower() in _NO_GAME_APPS:
        return True
    if is_wallpaper_engine(name, pid):
        return True
    if not pid:
        return False
    now = time.time()
    hit = _NOGAME_CACHE.get(pid)
    if hit and now - hit[1] < 30:
        return hit[0]
    p = _proc_path(pid).lower()
    res = bool(p) and any(m in p for m in _NO_GAME_DIR_MARKS)
    _NOGAME_CACHE[pid] = (res, now)
    if len(_NOGAME_CACHE) > 500:
        for q in [q for q, v in _NOGAME_CACHE.items() if now - v[1] > 30]:
            _NOGAME_CACHE.pop(q, None)
    return res


_NOGAME_CACHE = {}


def _proc_path(pid):
    """Voller Pfad der EXE (leer, wenn kein Zugriff)."""
    try:
        k = kernel32
        k.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        k.OpenProcess.restype = wt.HANDLE
        k.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
        k.QueryFullProcessImageNameW.restype = wt.BOOL
        k.CloseHandle.argtypes = [wt.HANDLE]
        h = k.OpenProcess(0x1000, False, pid)      # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(520)
            size = wt.DWORD(520)
            return buf.value if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)) else ""
        finally:
            k.CloseHandle(h)
    except Exception:
        return ""


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


def _parent_map():
    """{pid: (eltern-pid, exe-Name)} aller Prozesse, höchstens alle 5 s neu gelesen."""
    now = time.time()
    if now - _PARENTS[0] < 5 and _PARENTS[1]:
        return _PARENTS[1]
    res = _snapshot_processes()
    _PARENTS[0], _PARENTS[1] = now, res
    return res


def _snapshot_processes():
    """{pid: (eltern-pid, exe-Name)} direkt aus der Windows-Prozessliste (leer bei Fehler)."""
    res = {}
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateToolhelp32Snapshot.restype = wt.HANDLE
        k.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
        k.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        k.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        k.CloseHandle.argtypes = [wt.HANDLE]
        snap = k.CreateToolhelp32Snapshot(0x2, 0)       # TH32CS_SNAPPROCESS
        if snap and snap != wt.HANDLE(-1).value:
            try:
                e = _PROCESSENTRY32W()
                e.dwSize = ctypes.sizeof(e)
                ok = k.Process32FirstW(snap, ctypes.byref(e))
                while ok:
                    res[int(e.th32ProcessID)] = (int(e.th32ParentProcessID), e.szExeFile)
                    ok = k.Process32NextW(snap, ctypes.byref(e))
            finally:
                k.CloseHandle(snap)
    except Exception:
        pass
    return res


def _we_direct(name, pid):
    if name and name.lower() in _WE_EXES:
        return True
    if pid:
        p = _proc_path(pid).lower()
        if p and any(m in p for m in _WE_DIR_MARKS):
            return True
    return False


def is_wallpaper_engine(name, pid=None):
    """True, wenn das Programm zu Wallpaper Engine gehört (auch von Wallpaper Engine gestartete Hintergründe).
    Solche Programme gelten nie als Spiel und nie als 'Programm im Vordergrund'."""
    if name and name.lower() in _WE_EXES:
        return True
    if not pid:
        return False
    now = time.time()
    hit = _WE_CACHE.get(pid)
    if hit and now - hit[1] < 30:
        return hit[0]
    res = _we_direct(name, pid)
    if not res:                                         # Eltern-Kette (z. B. Anwendungs-Hintergründe)
        pm = _parent_map()
        cur, seen = pid, set()
        for _ in range(4):
            par = pm.get(cur)
            if not par or not par[0] or par[0] in seen or par[0] == cur:
                break
            seen.add(cur)
            cur = par[0]
            pinfo = pm.get(cur)
            if pinfo and pinfo[1].lower() in ("explorer.exe", "steam.exe", "services.exe", "svchost.exe"):
                break
            if _we_direct(pinfo[1] if pinfo else "", cur):
                res = True
                break
    _WE_CACHE[pid] = (res, now)
    if len(_WE_CACHE) > 500:
        for p in [p for p, v in _WE_CACHE.items() if now - v[1] > 30]:
            _WE_CACHE.pop(p, None)
    return res


_LAST_FG = [None, ""]      # pid, Name des letzten Vordergrund-Programms (ohne TimeTaskTweak selbst)
_IGNORE_FG = {"explorer.exe", "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
              "textinputhost.exe", "lockapp.exe"}


def foreground_proc():
    """(pid, exe-Name) des Programms im Vordergrund. TimeTaskTweak selbst und Desktop/Startmenü werden übersprungen,
    dann bleibt das zuletzt aktive Programm gültig."""
    try:
        u32 = ctypes.windll.user32
        u32.GetForegroundWindow.restype = wt.HWND
        hwnd = u32.GetForegroundWindow()
        pid = wt.DWORD(0)
        if hwnd:
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        pid = int(pid.value)
        if pid and pid != os.getpid():
            name = _proc_name(pid)
            if (name and name.lower() not in _IGNORE_FG and name.lower() != "timetasktweak.exe"
                    and not is_wallpaper_engine(name, pid)):
                _LAST_FG[0], _LAST_FG[1] = pid, name
    except Exception:
        pass
    return _LAST_FG[0], _LAST_FG[1]


class RtssReader:
    """Liest die Bildrate des Spiels im Vordergrund aus RivaTuner Statistics Server (kommt mit MSI Afterburner).
    Nur lesend. read() -> (exe-Name, pid, FPS, Frametime in ms, Zeitstempel) oder None."""
    NAME = "RTSSSharedMemoryV2"
    SIGNATURE = 0x52545353          # "RTSS"
    FILE_MAP_READ = 0x0004

    def __init__(self):
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._open = k32.OpenFileMappingW
        self._open.restype = wt.HANDLE
        self._open.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
        self._mapv = k32.MapViewOfFile
        self._mapv.restype = ctypes.c_void_p
        self._mapv.argtypes = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
        self._unmap = k32.UnmapViewOfFile
        self._unmap.argtypes = [ctypes.c_void_p]
        self._close = k32.CloseHandle
        self._close.argtypes = [wt.HANDLE]
        self._h = None
        self._base = None
        self._retry = 0.0

    def close(self):
        if self._base:
            self._unmap(self._base)
        if self._h:
            self._close(self._h)
        self._h = self._base = None

    def _ensure(self):
        if self._base:
            return True
        if time.monotonic() < self._retry:
            return False
        self._retry = time.monotonic() + 2.0
        h = self._open(self.FILE_MAP_READ, False, self.NAME)
        if not h:
            return False
        base = self._mapv(h, self.FILE_MAP_READ, 0, 0, 0)
        if not base:
            self._close(h)
            return False
        self._h, self._base = h, base
        return True

    def read(self, want_pid=None):
        """want_pid: nur dieses Programm (Vordergrund). Ohne: das zuletzt aktive 3D-Programm laut RTSS."""
        if not self._ensure():
            return None
        hdr = ctypes.string_at(self._base, 72)
        sig, ver, esize, aoff, asize = struct.unpack_from("<5I", hdr)
        if sig != self.SIGNATURE or ver < 0x00020000 or not (284 <= esize < 1 << 20) or not (0 < asize <= 1024):
            self.close()                 # RTSS beendet oder neu gestartet -> später neu öffnen
            return None
        idx = None
        if want_pid:
            pass                         # alle Einträge nach der PID durchsuchen
        elif ver >= 0x00020010:
            fg, fgpid = struct.unpack_from("<2I", hdr, 64)
            if fg < asize and fgpid:
                idx = fg
        best = self._scan([idx] if idx is not None else range(asize), want_pid, aoff, esize)
        if best is None and idx is not None:       # RTSS-Vordergrund war z. B. Wallpaper Engine -> alle prüfen
            best = self._scan(range(asize), want_pid, aoff, esize)
        return best[1:] + (best[0],) if best else None

    def _scan(self, cands, want_pid, aoff, esize):
        best = None
        for i in cands:
            raw = ctypes.string_at(self._base + aoff + i * esize, 284)
            pid, = struct.unpack_from("<I", raw, 0)
            if not pid or (want_pid and pid != want_pid):
                continue
            t0, t1, frames, ft = struct.unpack_from("<4I", raw, 268)
            if t1 <= t0 or not frames:
                continue
            if best is None or t1 > best[0]:
                name = re.split(r"[\\/]", raw[4:264].split(b"\0", 1)[0].decode("latin-1"))[-1]
                if is_no_game_app(name, pid):          # V6.6: Wallpaper Engine, SoundID usw. sind keine Spiele
                    continue
                best = (t1, name, pid, 1000.0 * frames / (t1 - t0), ft / 1000.0)
        return best


FPS_WINDOW = 60.0           # 1%-Lows über die letzten 60 Sekunden


class FpsMonitor:
    """Tastet die Frametime des Vordergrund-Spiels 50x pro Sekunde ab und berechnet FPS, Ø und 1%-Low.
    Ein Einbruch wird gemeldet, wenn die Bildrate unter 60 % des Durchschnitts fällt."""

    def __init__(self):
        self.lock = threading.Lock()
        self.samples = deque()      # (zeit, frametime ms)
        self.fps_hist = deque()     # (zeit, fps)
        self.app = None
        self.cur_fps = None
        self.last_ok = 0.0
        self.drop_until = 0.0
        self.drops = 0
        self._last_key = None
        self._stop = threading.Event()
        self.available = False      # RTSS läuft

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        try:
            rd = RtssReader()
        except Exception:
            return
        n = 0
        fg = None
        while not self._stop.wait(0.02):
            n = (n + 1) % 12
            if not n:                                 # ca. 4x pro Sekunde: welches Programm ist vorne?
                fg = foreground_proc()[0]
            try:
                r = rd.read(fg)
            except Exception:
                r = None
            now = time.monotonic()
            with self.lock:
                self.available = rd._base is not None
                if not r:
                    if now - self.last_ok > 3:
                        self._reset_locked()
                    continue
                name, pid, fps, ft, t1 = r
                key = (pid, t1)
                if self.app and self.app[1] != pid:
                    self._reset_locked()
                self.app = (name, pid)
                if key != self._last_key:            # RTSS aktualisiert die Bildrate ca. 1x pro Sekunde
                    self._last_key = key
                    self.fps_hist.append((now, fps))
                    self.cur_fps = fps
                    self.last_ok = now
                    avg = self._avg_locked()
                    if avg and avg > 30 and fps < 0.6 * avg and len(self.fps_hist) > 5:
                        if now > self.drop_until:
                            self.drops += 1
                        self.drop_until = now + 3.0
                elif now - self.last_ok > 3:
                    self._reset_locked()             # Spiel pausiert/geschlossen
                    continue
                if 0 < ft < 1000:
                    self.samples.append((now, ft))
                while self.samples and now - self.samples[0][0] > FPS_WINDOW:
                    self.samples.popleft()
                while self.fps_hist and now - self.fps_hist[0][0] > FPS_WINDOW:
                    self.fps_hist.popleft()

    def _reset_locked(self):
        self.samples.clear()
        self.fps_hist.clear()
        self.app = None
        self.cur_fps = None
        self._last_key = None

    def _avg_locked(self):
        if not self.fps_hist:
            return None
        return sum(f for _t, f in self.fps_hist) / len(self.fps_hist)

    def stats(self):
        """None, wenn kein Spiel erkannt; sonst dict(app, fps, avg, low1, drop, drops)."""
        with self.lock:
            if not self.app or self.cur_fps is None:
                return None
            fts = sorted(ft for _t, ft in self.samples)
            low1 = None
            if len(fts) >= 100:
                p99 = fts[min(len(fts) - 1, int(len(fts) * 0.99))]
                low1 = 1000.0 / p99 if p99 > 0 else None
            return {"app": self.app[0], "pid": self.app[1], "fps": self.cur_fps, "avg": self._avg_locked(), "low1": low1,
                    "drop": time.monotonic() < self.drop_until, "drops": self.drops}


FPS_MON = None


# --- Temperatur-Warnung ---
def temp_limits():
    def num(name, d):
        try:
            return float(_ttt_get(name, str(d)))
        except ValueError:
            return float(d)
    return {"on": _ttt_get("TempWarn", "1") == "1", "gpu": num("TempGpu", 85), "cpu": num("TempCpu", 90)}


class _Nvml:
    """GPU-Temperatur über die NVIDIA-Treiberbibliothek (nvml.dll) direkt im Prozess.
    V6.7: ersetzt den Start von nvidia-smi alle 3 s, der auf manchen PCs CPU kostete und
    in Spielen kurze Ruckler verursachen konnte."""

    def __init__(self):
        self.lib = None
        self.handles = []
        paths = [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvml.dll"),
                 os.path.join(os.environ.get("ProgramW6432", r"C:\Program Files"),
                              "NVIDIA Corporation", "NVSMI", "nvml.dll")]
        for pth in paths:
            if not os.path.isfile(pth):
                continue
            try:
                lib = ctypes.CDLL(pth)
                if lib.nvmlInit_v2() != 0:
                    continue
                n = ctypes.c_uint(0)
                lib.nvmlDeviceGetCount_v2(ctypes.byref(n))
                for i in range(n.value):
                    h = ctypes.c_void_p()
                    if lib.nvmlDeviceGetHandleByIndex_v2(i, ctypes.byref(h)) == 0:
                        self.handles.append(h)
                if self.handles:
                    self.lib = lib
                    return
            except Exception:
                continue

    def temp(self):
        if not self.lib:
            return None
        vals = []
        for h in self.handles:
            t = ctypes.c_uint(0)
            try:
                if self.lib.nvmlDeviceGetTemperature(h, 0, ctypes.byref(t)) == 0:   # NVML_TEMPERATURE_GPU
                    vals.append(float(t.value))
            except Exception:
                pass
        return max(vals) if vals else None


def _nvsmi_temp():
    exe = shutil.which("nvidia-smi") or r"C:\Windows\System32\nvidia-smi.exe"
    if not os.path.exists(exe):
        return None
    try:
        out = subprocess.run([exe, "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, creationflags=CREATE_NO_WINDOW).stdout
        vals = [float(x) for x in out.split() if x.strip().replace(".", "", 1).isdigit()]
        return max(vals) if vals else None
    except Exception:
        return None


class TempMonitor:
    """GPU-/CPU-Temperatur alle 3 s: aus MSI Afterburner, sonst GPU-Temperatur über nvidia-smi (NVIDIA)."""

    def __init__(self):
        self.gpu = self.cpu = None
        self.source = ""
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        try:
            ab = AfterburnerReader()
        except Exception:
            ab = None
        nv_ok = True
        nvml = None
        last_smi = 0.0
        while True:
            gpu = cpu = None
            src = ""
            try:
                vals = ab.read() if ab else None
            except Exception:
                vals = None
            if vals:
                def first(*names):
                    for nm in names:
                        per = vals.get(nm)
                        if per:
                            return max(v for v, _u in per.values())
                    return None
                # Bei iGPU + Grafikkarte die Temperatur der richtigen Karte nehmen (vorher: die höchste = oft die iGPU)
                gper = vals.get("gpu temperature") or {}
                main = ab_main_gpu(vals)
                gpu = gper[main][0] if main in gper else first("gpu temperature")
                cpu = first("cpu temperature")
                if cpu is None:          # Afterburner liefert oft nur "cpu1 temperature", "cpu2 temperature", ...
                    cores = [v for k, per in vals.items() if re.fullmatch(r"cpu\d+ temperature", k)
                             for v, _u in per.values()]
                    cpu = max(cores) if cores else None
                src = "Afterburner"
            if gpu is None and nv_ok:
                if nvml is None:
                    try:
                        nvml = _Nvml()
                    except Exception:
                        nvml = False
                gpu = nvml.temp() if nvml else None
                if gpu is not None:
                    src = src or "NVIDIA"
                elif time.monotonic() - last_smi >= 15:     # Notlösung: nvidia-smi höchstens alle 15 s
                    last_smi = time.monotonic()
                    gpu = _nvsmi_temp()
                    if gpu is None and not nvml:
                        nv_ok = False    # kein NVIDIA -> nicht weiter probieren
                    elif gpu is not None:
                        src = src or "nvidia-smi"
                        self._smi_gpu = gpu
                else:
                    gpu = getattr(self, "_smi_gpu", None)
            self.gpu, self.cpu, self.source = gpu, cpu, src
            if self._stop.wait(3):
                break

    def warnings(self):
        lim = temp_limits()
        if not lim["on"]:
            return []
        w = []
        if self.gpu is not None and self.gpu >= lim["gpu"]:
            w.append(("GPU", self.gpu, lim["gpu"]))
        if self.cpu is not None and self.cpu >= lim["cpu"]:
            w.append(("CPU", self.cpu, lim["cpu"]))
        return w


TEMP_MON = None


# --- Hotkeys (systemweit über RegisterHotKey) ---
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
_VK_NAMES = {"F%d" % i: 0x6F + i for i in range(1, 25)}
_VK_NAMES.update({"Space": 0x20, "Home": 0x24, "End": 0x23, "PgUp": 0x21, "PgDown": 0x22, "Ins": 0x2D,
                  "Del": 0x2E, "Insert": 0x2D, "Delete": 0x2E, "PageUp": 0x21, "PageDown": 0x22,
                  "Pause": 0x13, "ScrollLock": 0x91, "Up": 0x26, "Down": 0x28, "Left": 0x25, "Right": 0x27})
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    _VK_NAMES[_c] = ord(_c)
for _i in range(10):
    _VK_NAMES["Num%d" % _i] = 0x60 + _i

HK_ACTIONS = ["overlay", "ingame", "gameboost", "profile1", "profile2", "profile3"]


def parse_hotkey(s):
    """'Ctrl+Shift+F10' -> (mods, vk) oder None."""
    if not s:
        return None
    mods, vk = 0, None
    for part in [p.strip() for p in s.replace(" ", "").split("+") if p.strip()]:
        lo = part.lower()
        if lo in ("ctrl", "strg", "control"):
            mods |= MOD_CONTROL
        elif lo == "alt":
            mods |= MOD_ALT
        elif lo in ("shift", "umschalt"):
            mods |= MOD_SHIFT
        elif lo in ("win", "meta"):
            mods |= MOD_WIN
        else:
            vk = _VK_NAMES.get(part.upper() if len(part) == 1 else part) or _VK_NAMES.get(part.capitalize())
            if vk is None:
                return None
    if vk is None:
        return None
    return mods, vk


def hk_settings():
    try:
        d = json.loads(_ttt_get("Hotkeys", "") or "{}")
    except ValueError:
        d = {}
    if not isinstance(d, dict):
        d = {}
    d.setdefault("overlay", "Ctrl+Shift+F10")
    d.setdefault("ingame", "Ctrl+Shift+F9")
    d.setdefault("gameboost", "Ctrl+Shift+F11")
    for i in (1, 2, 3):
        d.setdefault("profile%d" % i, "")
        d.setdefault("profile%d_target" % i, "")     # "gid|Profilname"
    return d


def hk_save(d):
    _ttt_set("Hotkeys", json.dumps(d, ensure_ascii=False))


class HotkeyManager:
    """Registriert die Hotkeys in einem eigenen Thread (mit Nachrichtenschleife). callback(action) läuft in diesem Thread."""
    WM_HOTKEY, WM_QUIT = 0x0312, 0x0012

    def __init__(self, callback):
        self.cb = callback
        self.tid = None
        self.failed = []
        self._thread = None

    def start(self):
        self.stop()
        ready = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(ready,), daemon=True)
        self._thread.start()
        ready.wait(2)

    def stop(self):
        if self.tid:
            ctypes.windll.user32.PostThreadMessageW(self.tid, self.WM_QUIT, 0, 0)
            if self._thread:
                self._thread.join(1)
        self.tid = None

    def _run(self, ready):
        u32 = ctypes.windll.user32
        self.tid = ctypes.windll.kernel32.GetCurrentThreadId()
        msg = wt.MSG()
        u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)     # Nachrichtenschlange anlegen
        s = hk_settings()
        ids = {}
        self.failed = []
        for n, action in enumerate(HK_ACTIONS, 1):
            hk = parse_hotkey(s.get(action, ""))
            if not hk:
                continue
            if action.startswith("profile") and not s.get(action + "_target"):
                continue
            if u32.RegisterHotKey(None, n, hk[0] | MOD_NOREPEAT, hk[1]):
                ids[n] = action
            else:
                self.failed.append(s.get(action))
        ready.set()
        try:
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == self.WM_HOTKEY and msg.wParam in ids:
                    try:
                        self.cb(ids[msg.wParam])
                    except Exception:
                        pass
        finally:
            for n in ids:
                u32.UnregisterHotKey(None, n)


# --- Sensitivity-Umrechner ---
# Grad pro Maus-Count bei Empfindlichkeit 1 (Hüftfeuer, Standard-Einstellungen)
SENS_GAMES = [
    ("cs2", "Counter-Strike 2", 0.022),
    ("valorant", "VALORANT", 0.07),
    ("fortnite", "Fortnite (Slider in %)", 0.005555),
    ("apex", "Apex Legends", 0.022),
    ("overwatch", "Overwatch 2", 0.0066),
    ("cod", "Call of Duty / Warzone", 0.0066),
    ("r6", "Rainbow Six Siege (Multiplikator 0,02)", 0.00573),
]


def sens_convert(src_gid, sens, dst_gid):
    yaw = {g: y for g, _n, y in SENS_GAMES}
    return sens * yaw[src_gid] / yaw[dst_gid]


def cm_per_360(gid, sens, dpi):
    yaw = {g: y for g, _n, y in SENS_GAMES}[gid]
    if sens <= 0 or dpi <= 0:
        return None
    return 360.0 / (yaw * sens * dpi) * 2.54


# --- Netzwerk-Check ---
# Fortnite, VALORANT, Apex und viele andere Spiele laufen auf Servern in AWS-Rechenzentren.
# Die Spielserver selbst antworten nicht auf Ping, deshalb messen wir zu den Rechenzentren in derselben Region.
NET_TARGETS = [
    ("AWS Frankfurt", "dynamodb.eu-central-1.amazonaws.com"),
    ("AWS Paris", "dynamodb.eu-west-3.amazonaws.com"),
    ("AWS London", "dynamodb.eu-west-2.amazonaws.com"),
    ("AWS Irland", "dynamodb.eu-west-1.amazonaws.com"),
    ("AWS Stockholm", "dynamodb.eu-north-1.amazonaws.com"),
    ("AWS Virginia (USA)", "dynamodb.us-east-1.amazonaws.com"),
    ("Cloudflare", "1.1.1.1"),
    ("Google DNS", "8.8.8.8"),
]


def net_custom_targets():
    out = []
    for line in (_ttt_get("NetTargets", "") or "").split("|"):
        if line.strip():
            out.append((line.strip(), line.strip()))
    return out


def net_check_target(host, count=20, icmp=None, stop=None):
    """Misst count-mal: ICMP-Ping, bei Blockade TCP-Verbindungsaufbau (Port 443). -> dict"""
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        v4 = [i[4][0] for i in infos if i[0] == socket.AF_INET]
        ip, v6 = (v4[0], False) if v4 else (infos[0][4][0], True)
    except (OSError, IndexError):
        return {"host": host, "error": tr("Host nicht gefunden")}
    method = "ICMP"
    res = []
    for n in range(count):
        if stop is not None and stop.is_set():
            break
        rtt = None
        if method == "ICMP" and not v6 and icmp is not None:
            try:
                rtt = icmp.ping(ip)
            except Exception:
                rtt = None
            if rtt is None and n < 3 and not any(r is not None for r in res):
                if n == 2:
                    method, res = "TCP", []      # ICMP wird blockiert -> TCP
                else:
                    res.append(None)
                    continue
        if method == "TCP" or v6 or icmp is None:
            method = "TCP"
            rtt = tcp_ping(ip, 443, v6)
        res.append(rtt)
        time.sleep(0.2)
    ok = [r for r in res if r is not None]
    d = {"host": host, "ip": ip, "method": method, "n": len(res),
         "loss": 100.0 * (len(res) - len(ok)) / len(res) if res else 100.0}
    if ok:
        d["avg"] = sum(ok) / len(ok)
        d["min"] = min(ok)
        d["max"] = max(ok)
        diffs = [abs(a - b) for a, b in zip(ok, ok[1:])]
        d["jitter"] = sum(diffs) / len(diffs) if diffs else 0.0
    return d


def net_rating(d):
    """Ampel: (Farbe, Text)"""
    if d.get("error") or "avg" not in d:
        return "#e5484d", tr("nicht erreichbar")
    if d["loss"] >= 5 or d["avg"] > 100 or d["jitter"] > 20:
        return "#e5484d", tr("schlecht")
    if d["loss"] > 0 or d["avg"] > 50 or d["jitter"] > 8:
        return "#f5a524", tr("ok")
    return "#2ecc71", tr("gut")


# --- Gaming-Einstellungen mit einem Klick ---
_BGAPPS = r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
TWEAKS.insert(next(i for i, t in enumerate(TWEAKS) if t.tid == "power") + 1,
              RegTweak("bg_apps", "Hintergrund-Apps aus", "Store-Apps dürfen nicht im Hintergrund laufen (Windows-Einstellung)",
                       G_WIN, entries=[
                           ("HKCU", _BGAPPS, "GlobalUserDisabled", DW, 1, None),
                           ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BackgroundAppGlobalToggle", DW, 0, None)]))
GAMING_PRESET = ["game_mode", "game_dvr", "power", "bg_apps", "game_boost"]
PRESET_FILE = "_Vor Gaming-Einstellungen.json"


def gaming_preset_apply(progress=None):
    """Sichert den aktuellen Zustand und schaltet die Gaming-Einstellungen ein. -> [(titel, ok, msg)]"""
    os.makedirs(TB_DIR, exist_ok=True)
    tweak_backup_save(os.path.join(TB_DIR, PRESET_FILE))
    out = []
    states = get_states()
    for tw in TWEAKS:
        if tw.tid in GAMING_PRESET and not tw.unavailable_reason() and states.get(tw.tid) is False:
            ok, msg = set_tweak(tw, True)
            out.append((tw, ok, msg))
            if progress:
                progress(tw, ok, msg)
    return out


def gaming_preset_undo(progress=None):
    path = os.path.join(TB_DIR, PRESET_FILE)
    if not os.path.exists(path):
        raise OSError(tr("Es gibt nichts rückgängig zu machen."))
    want = tweak_backup_load(path)["states"]
    cur = get_states()
    out = []
    for tw in TWEAKS:
        if tw.tid in GAMING_PRESET and want.get(tw.tid) is False and cur.get(tw.tid) and not tw.unavailable_reason():
            ok, msg = set_tweak(tw, False)
            out.append((tw, ok, msg))
            if progress:
                progress(tw, ok, msg)
    os.remove(path)
    return out


# --- Overlay-Design ---
DESIGN_DEFAULT = {"hide_on_game": True, "mini_on": True, "mini_corner": "tl", "mini_mode": "standard",
                  "pos": "tr", "x": None, "y": None, "scale": 100, "alpha": 228,
                  "accent": "#7fb2ff", "value": "#ffffff", "label": "#8a93a6",
                  "rows": {"mouse": True, "key": True, "gpu": True, "fps": True, "temp": True, "ab": True, "net": True}}


def design_get():
    d = json.loads(json.dumps(DESIGN_DEFAULT))
    try:
        user = json.loads(_ttt_get("Design", "") or "{}")
    except ValueError:
        user = {}
    if isinstance(user, dict):
        rows = user.pop("rows", None)
        d.update({k: v for k, v in user.items() if k in d})
        if isinstance(rows, dict):
            d["rows"].update({k: bool(v) for k, v in rows.items() if k in d["rows"]})
    if d["mini_corner"] not in ("tl", "tr", "bl", "br"):
        d["mini_corner"] = "tl"
    if d["mini_mode"] not in ("standard", "extended"):
        d["mini_mode"] = "standard"
    d["scale"] = max(70, min(160, int(d.get("scale") or 100)))
    d["alpha"] = max(80, min(255, int(d.get("alpha") or 228)))
    for k in ("accent", "value", "label"):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(d.get(k))):
            d[k] = DESIGN_DEFAULT[k]
    return d


def design_save(d):
    _ttt_set("Design", json.dumps(d))


# --- Setting-Locker-Profile als Text-Code teilen (ohne Server) ---
SHARE_PREFIX = "TTT1:"
SHARE_MAX = 300 * 1024          # größere Profile (z. B. komplette CS2-Ordner) nur als Datei


def sl_share_code(gid, name):
    fd, tmp = tempfile.mkstemp(suffix=".tttprofile")
    os.close(fd)
    try:
        sl_export(gid, name, tmp)
        with open(tmp, "rb") as f:
            data = f.read()
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    code = SHARE_PREFIX + base64.b64encode(data).decode("ascii")
    if len(code) > SHARE_MAX:
        raise OSError(tr("Das Profil ist zu groß für einen Code (%d KB). Nutze „Exportieren …“ und schicke die Datei.")
                      % (len(code) // 1024))
    return code


def sl_import_code(text):
    text = "".join((text or "").split())
    if not text.startswith(SHARE_PREFIX):
        raise OSError(tr("Das ist kein TimeTaskTweak-Code (er beginnt mit TTT1:)."))
    if len(text) > SHARE_MAX + 16:
        raise OSError(tr("Der Code ist zu groß."))
    try:
        data = base64.b64decode(text[len(SHARE_PREFIX):], validate=True)
    except Exception:
        raise OSError(tr("Der Code ist beschädigt oder unvollständig."))
    fd, tmp = tempfile.mkstemp(suffix=".tttprofile")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        return sl_import(tmp)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass



# --- Spielerkennung für das Ingame-Overlay ---
_NOT_GAMES = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "explorer.exe", "dwm.exe", "discord.exe",
              "steamwebhelper.exe", "msiafterburner.exe", "rtss.exe", "obs64.exe", "spotify.exe",
              "timetasktweak.exe", "python.exe", "pythonw.exe", "wallpaper32.exe", "wallpaper64.exe",
              "nvidia overlay.exe", "steam.exe", "epicgameslauncher.exe", "battle.net.exe", "riotclientux.exe",
              "code.exe", "msedgewebview2.exe", "searchhost.exe", "startmenuexperiencehost.exe",
              "applicationframehost.exe", "textinputhost.exe", "medal.exe", "overwolf.exe"}


class GameWatcher:
    """Prüft alle 4 s, ob ein Spiel läuft (bekannte Spiele-EXE oder ein 3D-Programm, das RTSS gerade misst)."""

    def __init__(self):
        self.game = None
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()

    def detect(self):
        games = game_exes()
        procs = list_processes()
        g = next((n for n, p in procs if n.lower() in games and not is_no_game_app(n, p)), None)
        if g is None and FPS_MON is not None:
            st = FPS_MON.stats()
            if (st and st["app"].lower() not in _NOT_GAMES and st["app"].lower() not in {x.lower() for x in gb_list()}
                    and not is_no_game_app(st["app"], st.get("pid"))):
                g = st["app"]
        return g

    def _loop(self):
        while True:
            try:
                self.game = self.detect()
            except Exception:
                pass
            if self._stop.wait(4):
                break


GAME_WATCH = None

# ---------------------------------------------------------------------------
# MSI Afterburner + RivaTuner Statistics Server: einrichten und automatisch starten (V6.5)
# Die MSI-Programme werden nicht mitgeliefert und nicht automatisch heruntergeladen (der MSI-Server blockt das).
# Stattdessen öffnet TimeTaskTweak die offizielle Seite, führt durch die Installation und erkennt, wenn sie fertig ist.
# Damit Afterburner/RTSS ohne Windows-Abfrage (UAC) starten, legt die Einrichtung zwei geplante Aufgaben an.
# ---------------------------------------------------------------------------
AB_PAGE = "https://www.msi.com/Landing/afterburner/graphics-card-tools"
RTSS_DEFAULT_PATHS = [r"C:\Program Files (x86)\RivaTuner Statistics Server\RTSS.exe",
                      r"C:\Program Files\RivaTuner Statistics Server\RTSS.exe"]
TASK_FOLDER = "\\TimeTaskTweak\\"
TASK_AB, TASK_RTSS = "MSI Afterburner", "RivaTuner Statistics Server"


def find_rtss():
    for p in RTSS_DEFAULT_PATHS:
        if os.path.isfile(p):
            return p
    for base in (r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
                 r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"):
        for sub in ("RTSS", "RivaTuner Statistics Server"):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base + "\\" + sub) as k:
                    v = str(winreg.QueryValueEx(k, "UninstallString")[0]).strip('"')
                    cand = os.path.join(os.path.dirname(v), "RTSS.exe")
                    if os.path.isfile(cand):
                        return cand
            except OSError:
                pass
    ab = find_afterburner()
    if ab:
        cand = os.path.join(os.path.dirname(os.path.dirname(ab)), "RivaTuner Statistics Server", "RTSS.exe")
        if os.path.isfile(cand):
            return cand
    return ""


def tools_state():
    """{'ab': pfad, 'rtss': pfad, 'ab_run': bool, 'rtss_run': bool}"""
    names = {n.lower() for n, _p in list_processes()}
    return {"ab": find_afterburner(), "rtss": find_rtss(),
            "ab_run": "msiafterburner.exe" in names, "rtss_run": "rtss.exe" in names}


def _ps(cmd, timeout=60):
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd],
                          capture_output=True, text=True, timeout=timeout, creationflags=CREATE_NO_WINDOW)


def _ps_str(s):
    return "'" + str(s).replace("'", "''") + "'"


def create_start_tasks():
    """Geplante Aufgaben für Afterburner/RTSS (höchste Rechte, nur bei Bedarf gestartet). Braucht Adminrechte."""
    user = "%s\\%s" % (os.environ.get("USERDOMAIN", ""), getpass.getuser())
    made = []
    for name, path in ((TASK_AB, find_afterburner()), (TASK_RTSS, find_rtss())):
        if not path:
            continue
        cmd = ("$a = New-ScheduledTaskAction -Execute %s -WorkingDirectory %s; "
               "$p = New-ScheduledTaskPrincipal -UserId %s -LogonType Interactive -RunLevel Highest; "
               "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0; "
               "Register-ScheduledTask -TaskPath %s -TaskName %s -Action $a -Principal $p -Settings $s -Force | Out-Null"
               % (_ps_str(path), _ps_str(os.path.dirname(path)), _ps_str(user), _ps_str(TASK_FOLDER), _ps_str(name)))
        if _ps(cmd).returncode == 0:
            made.append(name)
    return made


def remove_start_tasks():
    for name in (TASK_AB, TASK_RTSS):
        subprocess.run(["schtasks", "/Delete", "/F", "/TN", TASK_FOLDER + name], capture_output=True,
                       timeout=20, creationflags=CREATE_NO_WINDOW)


def _run_task(name):
    r = subprocess.run(["schtasks", "/Run", "/TN", TASK_FOLDER + name], capture_output=True,
                       timeout=20, creationflags=CREATE_NO_WINDOW)
    return r.returncode == 0


def _ab_start_minimized(ab):
    """Afterburner-Einstellung 'Minimiert starten' setzen, falls in der Konfiguration vorhanden (Admin)."""
    cfg = os.path.join(os.path.dirname(ab), "Profiles", "MSIAfterburner.cfg")
    try:
        with open(cfg, encoding="utf-8", errors="replace") as f:
            s = f.read()
        s2 = re.sub(r"(?m)^StartMinimized=\d+", "StartMinimized=1", s)
        if s2 != s:
            with open(cfg, "w", encoding="utf-8") as f:
                f.write(s2)
    except OSError:
        pass


def tools_autostart():
    """Beim Start von TimeTaskTweak: Afterburner und RivaTuner starten, falls installiert und nicht aktiv.
    Gibt eine Meldung zurück oder ''. Ohne geplante Aufgabe: Afterburner mit Windows-Abfrage (UAC)."""
    if _ttt_get("AB_Autostart", "1") != "1":
        return ""
    st = tools_state()
    msgs = []
    if st["ab"] and not st["ab_run"]:
        if not _run_task(TASK_AB) and not ab_launch(st["ab"]):
            msgs.append(tr("MSI Afterburner konnte nicht gestartet werden."))
    if st["rtss"] and not st["rtss_run"]:
        if not _run_task(TASK_RTSS):
            try:
                ctypes.windll.shell32.ShellExecuteW(None, "open", st["rtss"], None, os.path.dirname(st["rtss"]), 7)
            except Exception:
                pass
    return " ".join(msgs)


def setup_tools(progress=lambda pct, text: None):
    """Abschluss der Einrichtung (läuft mit Adminrechten), sobald Afterburner installiert ist:
    'Minimiert starten', Start-Aufgaben ohne Windows-Abfrage, Overlay-Werte an."""
    ab = find_afterburner()
    if ab:
        _ab_start_minimized(ab)
    progress(95, tr("Richte automatischen Start ein …"))
    made = create_start_tasks()
    _ttt_set("AB_Autostart", "1")
    _ttt_set("ShowAfterburner", "1")
    progress(100, tr("Fertig."))
    return made


def relaunch_setup_tools():
    """Startet die Einrichtung mit Adminrechten (eine Windows-Abfrage)."""
    params = "--setup-tools" if FROZEN else '"%s" --setup-tools' % os.path.abspath(__file__)
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1) > 32


# ---------------------------------------------------------------------------
# GUI (PySide6)
# ---------------------------------------------------------------------------
from PySide6.QtCore import (Qt, QTimer, QObject, Signal, QPropertyAnimation, QEasingCurve,
                            QVariantAnimation, QParallelAnimationGroup, QSequentialAnimationGroup,
                            QPauseAnimation, QRect, QRectF, QPointF, QSize, Property)
from PySide6.QtGui import (QPainter, QColor, QFont, QFontMetrics, QGuiApplication, QPen, QBrush,
                           QLinearGradient, QIcon, QPixmap, QAction, QKeySequence)
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
                               QPlainTextEdit, QAbstractButton, QScrollArea, QFrame, QComboBox, QLineEdit,
                               QSystemTrayIcon, QMenu, QDialog, QCheckBox, QFileDialog,
                               QListWidget, QListWidgetItem, QTabWidget, QFormLayout, QSpinBox,
                               QDoubleSpinBox, QGridLayout, QColorDialog, QKeySequenceEdit, QTableWidget,
                               QTableWidgetItem, QProgressBar, QMessageBox)

BTN_CSS = """
QPushButton { background: rgba(255,255,255,0.10); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.14);
              border-radius: 8px; padding: 6px 12px; font-family: 'Segoe UI'; font-size: 12px; }
QPushButton:hover { background: rgba(255,255,255,0.20); }
QPushButton:disabled { color: #6b7385; }
QToolTip { background-color: #1b1e27; color: #e8ecf4; border: 1px solid #3a3f4d; padding: 6px; font: 12px 'Segoe UI'; }
"""
COMBO_CSS = """
QComboBox { background: rgba(255,255,255,0.10); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.14);
            border-radius: 8px; padding: 5px 10px; font: 12px 'Segoe UI'; }
QComboBox:hover { background: rgba(255,255,255,0.18); }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: #1b1e27; color: #e8ecf4; border: 1px solid #3a3f4d;
                              selection-background-color: #35507d; outline: none; }
QLineEdit { background: rgba(0,0,0,0.35); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.14);
            border-radius: 8px; padding: 5px 10px; font: 12px 'Segoe UI'; }
"""
SCROLL_CSS = ("QScrollArea { background: transparent; border: none; }"
              "QWidget#inner { background: transparent; }"
              "QScrollBar:vertical { background: rgba(255,255,255,0.06); width: 12px; margin: 0;"
              " border-radius: 6px; }"
              "QScrollBar::handle:vertical { background: rgba(255,255,255,0.40);"
              " border-radius: 4px; min-height: 24px; }"
              "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
              "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }")
SPIN_CSS = ""          # Pfeile der Zahlenfelder, wird von install_ui_assets() gefüllt
RED, GREEN, GRAY = QColor("#e5484d"), QColor("#2ecc71"), QColor("#4a4f5c")


def _mix(c1, c2, f):
    return QColor(int(c1.red() + (c2.red() - c1.red()) * f),
                  int(c1.green() + (c2.green() - c1.green()) * f),
                  int(c1.blue() + (c2.blue() - c1.blue()) * f))


def _draw_icon(kind, color="#e8ecf4", size=16):
    """V6.7: Symbole selbst zeichnen statt Schriftzeichen/Emoji (⚙ ⟳ ✕ 🧰). Die sahen je nach PC
    (Schriftarten, Emoji-Unterstützung, Skalierung 125/150 %) anders aus, waren in den schmalen
    Knöpfen abgeschnitten oder nur ein farbiges Kästchen. Gezeichnet sind sie überall gleich scharf."""
    import math
    scr = QGuiApplication.primaryScreen()
    dpr = max(1.0, max((sc.devicePixelRatio() for sc in QGuiApplication.screens()), default=1.0)) if scr else 1.0
    pm = QPixmap(int(size * dpr * 2), int(size * dpr * 2))
    pm.setDevicePixelRatio(dpr * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    col = QColor(color)
    pen = QPen(col, 1.7)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    c = size / 2.0
    if kind == "close":
        d = size * 0.28
        p.drawLine(QPointF(c - d, c - d), QPointF(c + d, c + d))
        p.drawLine(QPointF(c + d, c - d), QPointF(c - d, c + d))
    elif kind == "update":
        r = size * 0.32
        p.drawArc(QRectF(c - r, c - r, 2 * r, 2 * r), 60 * 16, 290 * 16)
        a = math.radians(60)
        tip = QPointF(c + r * math.cos(a), c - r * math.sin(a))
        p.setBrush(col)
        p.setPen(Qt.NoPen)
        from PySide6.QtGui import QPolygonF
        p.drawPolygon(QPolygonF([tip + QPointF(-size * 0.20, -size * 0.06), tip + QPointF(size * 0.08, size * 0.16),
                                 tip + QPointF(size * 0.10, -size * 0.18)]))
    elif kind == "gear":
        p.setBrush(col)
        p.setPen(Qt.NoPen)
        ro, ri, n = size * 0.42, size * 0.30, 8
        from PySide6.QtGui import QPolygonF, QPainterPath
        pts = []
        for i in range(n * 2):
            ang = math.pi * i / n
            rr = ro if i % 2 == 0 else ri
            for off in (-0.16, 0.16):
                pts.append(QPointF(c + rr * math.cos(ang + off), c + rr * math.sin(ang + off)))
        path = QPainterPath()
        path.addPolygon(QPolygonF(pts))
        path.closeSubpath()
        hole = QPainterPath()
        hole.addEllipse(QPointF(c, c), size * 0.13, size * 0.13)
        p.drawPath(path.subtracted(hole))
    elif kind == "tools":
        p.drawRoundedRect(QRectF(size * 0.12, size * 0.36, size * 0.76, size * 0.48), 2, 2)
        p.drawRoundedRect(QRectF(size * 0.34, size * 0.18, size * 0.32, size * 0.18), 1.5, 1.5)
        p.drawLine(QPointF(size * 0.12, size * 0.56), QPointF(size * 0.88, size * 0.56))
    p.end()
    return QIcon(pm)


def install_ui_assets():
    """V6.7: Pfeil für Auswahllisten. Das dunkle Design blendete den Standard-Pfeil aus, man sah nicht,
    dass "Ecke", "Umfang" usw. aufklappbar sind. Der Pfeil wird einmal gezeichnet und gespeichert."""
    global COMBO_CSS, SPIN_CSS
    try:
        folder = os.path.join(APP_DIR, "ui")
        os.makedirs(folder, exist_ok=True)
        paths = {}
        for name, pts in (("down", [(10, 15), (20, 26), (30, 15)]), ("up", [(10, 26), (20, 15), (30, 26)])):
            path = os.path.join(folder, "arrow_%s.png" % name)
            pm = QPixmap(40, 40)
            pm.fill(Qt.transparent)
            p = QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing)
            pen = QPen(QColor("#c9d1e0"), 5)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.drawPolyline([QPointF(x, y) for x, y in pts])
            p.end()
            if pm.save(path, "PNG"):
                paths[name] = path.replace("\\", "/")
        if "down" in paths:
            COMBO_CSS += "QComboBox::down-arrow { image: url(%s); width: 10px; height: 10px; }\n" % paths["down"]
        if len(paths) == 2:
            SPIN_CSS = (
                "QSpinBox::up-button,QDoubleSpinBox::up-button{subcontrol-origin:border;subcontrol-position:top right;"
                "width:18px;border:none;background:rgba(255,255,255,0.08);border-top-right-radius:6px;}"
                "QSpinBox::down-button,QDoubleSpinBox::down-button{subcontrol-origin:border;subcontrol-position:bottom right;"
                "width:18px;border:none;background:rgba(255,255,255,0.08);border-bottom-right-radius:6px;}"
                "QSpinBox::up-button:hover,QDoubleSpinBox::up-button:hover,QSpinBox::down-button:hover,"
                "QDoubleSpinBox::down-button:hover{background:rgba(255,255,255,0.20);}"
                "QSpinBox::up-arrow,QDoubleSpinBox::up-arrow{image:url(%s);width:9px;height:9px;}"
                "QSpinBox::down-arrow,QDoubleSpinBox::down-arrow{image:url(%s);width:9px;height:9px;}"
                % (paths["up"], paths["down"]))
    except Exception:
        pass


def icon_button(kind, tip, w=34, color="#e8ecf4"):
    b = QPushButton()
    b.setIcon(_draw_icon(kind, color))
    b.setIconSize(QSize(16, 16))
    b.setFixedWidth(w)
    b.setToolTip(tip)
    b.setStyleSheet("QPushButton { padding: 5px 0px; }")
    return b


# V6.7: "⟲" fehlt in Segoe UI und wurde je nach PC winzig oder gar nicht angezeigt -> "↻" (in jeder
# Windows-Schrift vorhanden), fett und orange.
RESTART_MARK = "<span style='color:#f5a524; font-weight:700; font-size:12px'>↻</span>"


def _set_text(lbl, txt):
    """V6.7: Text nur setzen, wenn er sich ändert (10x pro Sekunde neu gesetzte Rich-Text-Labels
    kosteten auf schwächeren PCs merklich CPU und ließen das Fenster ruckeln)."""
    if lbl.text() != txt:
        lbl.setText(txt)


class ToggleSwitch(QAbstractButton):
    """Schalter: rot = aus, grün = an."""

    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setFixedSize(46, 24)
        # V6.7: kein Tastatur-Fokus per Klick: sonst scrollte die Liste zum angeklickten Schalter und
        # der nächste Klick traf eine andere Zeile.
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self._pos = 0.0
        self._anim = QPropertyAnimation(self, b"knob")
        self._anim.setDuration(160)
        self.toggled.connect(self._animate)

    def _get_knob(self):
        return self._pos

    def _set_knob(self, v):
        self._pos = v
        self.update()

    knob = Property(float, _get_knob, _set_knob)

    def _animate(self, checked):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def set_state(self, on):
        self.blockSignals(True)
        self.setChecked(bool(on))
        self.blockSignals(False)
        self._anim.stop()
        self._pos = 1.0 if on else 0.0
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        col = _mix(RED, GREEN, self._pos) if self.isEnabled() else GRAY
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 12, 12)
        x = 3 + self._pos * (self.width() - 24)
        p.setBrush(QColor(255, 255, 255, 255 if self.isEnabled() else 150))
        p.drawEllipse(QRectF(x, 3, 18, 18))


class RoundedWidget(QWidget):
    def __init__(self, alpha=230):
        super().__init__()
        self._alpha = alpha
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(18, 20, 26, self._alpha))
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 14, 14)


def _clamp(x):
    return max(0.0, min(1.0, x))


class Splash(RoundedWidget):
    """Start-Animation: TimeTaskTweak baut sich auf, dann Übergang in das Programmfenster."""
    finished_intro = Signal()
    TITLE = "TimeTaskTweak"

    def __init__(self, username):
        super().__init__(alpha=245)
        self.user = username
        self.t = 0.0
        self.content = 1.0
        self._keep = []
        self.setFixedSize(680, 280)
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(3.2)
        self._anim.setDuration(3200)
        self._anim.valueChanged.connect(self._tick)
        self._anim.finished.connect(self.finished_intro.emit)

    def _tick(self, v):
        self.t = float(v)
        self.update()

    def start(self):
        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.move(geo.center().x() - self.width() // 2, geo.center().y() - self.height() // 2)
        self.setWindowOpacity(0.0)
        self.show()
        fade = QPropertyAnimation(self, b"windowOpacity")
        fade.setDuration(300)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.start()
        self._keep.append(fade)
        self._anim.start()

    def morph(self, target):
        """Fenster schrumpft/fliegt zur Position des Programmfensters und blendet aus."""
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        grp = QParallelAnimationGroup(self)
        g = QPropertyAnimation(self, b"geometry")
        g.setDuration(750)
        g.setStartValue(self.geometry())
        g.setEndValue(target)
        g.setEasingCurve(QEasingCurve.InOutCubic)
        c = QVariantAnimation(self)
        c.setDuration(300)
        c.setStartValue(1.0)
        c.setEndValue(0.0)
        c.valueChanged.connect(self._set_content)
        seq = QSequentialAnimationGroup(self)
        seq.addAnimation(QPauseAnimation(500))
        f = QPropertyAnimation(self, b"windowOpacity")
        f.setDuration(250)
        f.setStartValue(1.0)
        f.setEndValue(0.0)
        seq.addAnimation(f)
        grp.addAnimation(g)
        grp.addAnimation(c)
        grp.addAnimation(seq)
        grp.finished.connect(self.close)
        self._keep.append(grp)
        grp.start()

    def _set_content(self, v):
        self.content = float(v)
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.content <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        t, w, h = self.t, self.width(), self.height()
        font = QFont("Segoe UI", 44, QFont.Bold)
        p.setFont(font)
        fm = QFontMetrics(font)
        total = fm.horizontalAdvance(self.TITLE)
        x = (w - total) / 2.0
        x0 = x
        base_y = h * 0.46
        for i, ch in enumerate(self.TITLE):
            a = _clamp((t - (0.15 + i * 0.07)) / 0.4)
            ea = 1 - (1 - a) ** 3
            p.setOpacity(ea * self.content)
            p.setPen(QColor.fromHsv((200 + i * 9) % 360, 140, 255))
            p.drawText(QPointF(x, base_y + (1 - ea) * 28), ch)
            x += fm.horizontalAdvance(ch)
        # Linie unter dem Titel
        a2 = _clamp((t - 1.1) / 0.6)
        ea2 = 1 - (1 - a2) ** 3
        if ea2 > 0:
            grad = QLinearGradient(x0, 0, x0 + total, 0)
            grad.setColorAt(0.0, QColor("#7fb2ff"))
            grad.setColorAt(1.0, QColor("#c77dff"))
            p.setOpacity(self.content)
            p.setPen(QPen(QBrush(grad), 3, Qt.SolidLine, Qt.RoundCap))
            half = total * ea2 / 2.0
            y = base_y + 16
            p.drawLine(QPointF(w / 2.0 - half, y), QPointF(w / 2.0 + half, y))
        # Untertitel
        a3 = _clamp((t - 1.4) / 0.5)
        p.setOpacity(a3 * self.content)
        p.setFont(QFont("Segoe UI", 13))
        p.setPen(QColor("#8a93a6"))
        p.drawText(QRectF(0, base_y + 30, w, 28), Qt.AlignCenter,
                   "Coded by %s  ·  V%s" % (AUTHOR, VERSION_LABEL))
        # Begrüßung
        a4 = _clamp((t - 1.9) / 0.5)
        p.setOpacity(a4 * self.content)
        p.setFont(QFont("Segoe UI", 18))
        p.setPen(QColor("#cfe0ff"))
        p.drawText(QRectF(0, base_y + 78, w, 34), Qt.AlignCenter, tr("Herzlich Willkommen, %s") % self.user)


class AppCombo(QComboBox):
    """Auswahlfeld, das beim Öffnen die Liste der Anwendungen mit Internetverbindung neu lädt."""
    about_to_open = Signal()

    def showPopup(self):
        self.about_to_open.emit()
        super().showPopup()


class Bridge(QObject):
    gpu_name = Signal(str)
    gpu_result = Signal(dict)
    states = Signal(dict)
    toggle_done = Signal(str, bool, bool, str)
    bulk_done = Signal()
    hotkey = Signal(str)
    info = Signal(str)


_DCOL = {"label": "#8a93a6", "value": "#ffffff", "accent": "#7fb2ff"}


class Overlay(RoundedWidget):
    def __init__(self, monitor, app):
        super().__init__(alpha=228)
        self.monitor = monitor
        self.app = app
        self.gpu_name = tr("GPU wird erkannt …")
        self.gpu = None
        self.gpu_busy = False
        self._drag = None
        self.rows = {}
        self.bridge = Bridge()
        self.bridge.gpu_name.connect(self._set_gpu_name)
        self.bridge.gpu_result.connect(self._set_gpu_result)
        self.bridge.states.connect(self._apply_states)
        self.bridge.toggle_done.connect(self._toggle_done)
        self.bridge.bulk_done.connect(self._bulk_done)
        self.setFixedWidth(400)
        self.setStyleSheet(BTN_CSS)
        self.history = deque(maxlen=3600)   # (Zeit, Maus ms, Tastatur ms, Ping ms) – 1 Wert pro Sekunde, 60 min
        self._hist_tick = 0
        self.design = design_get()
        self.live = {}
        self.mini = MiniOverlay(self)
        self.mini_user = True        # per Hotkey ein-/ausgeschaltet
        self.mini_force = False      # per Hotkey ohne Spiel eingeblendet
        self._auto_hidden = False
        self._game = None
        self._game_tick = 0
        self._ft_tick = 0
        self._temp_warned = 0.0
        self._game_hint_shown = False
        self.hotkeys = None
        self.bridge.hotkey.connect(self._on_hotkey)
        self.bridge.info.connect(self._info)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(8)

        head = QHBoxLayout()
        t = QLabel("TimeTaskTweak")
        t.setStyleSheet("color:#e8ecf4; font: 600 13px 'Segoe UI';")
        self.lbl_title = t
        self.btn_tweaks = QPushButton("Tweaks ▾")
        self.btn_tweaks.clicked.connect(self.toggle_panel)
        btn_upd = icon_button("update", tr("Nach Updates suchen"))
        btn_upd.clicked.connect(lambda: self.updater.check(True) if getattr(self, "updater", None) else None)
        btn_close = icon_button("close", tr("In den Hintergrund (Infobereich)"))
        btn_close.clicked.connect(self.hide_to_tray)
        head.addWidget(t)
        head.addStretch(1)
        btn_tools = icon_button("tools", tr("Werkzeuge: Latenz-Verlauf, Netzwerk-Check, Sensitivity-Umrechner"))
        self.tools_menu = QMenu(self)
        self.tools_menu.addAction("📈 " + tr("Latenz-Verlauf"), lambda: HistoryDialog(self).show())
        self.tools_menu.addAction("🌐 " + tr("Netzwerk-Check"), lambda: NetCheckDialog(self).show())
        self.tools_menu.addAction("🎯 " + tr("Sensitivity-Umrechner"), lambda: SensDialog(self).show())
        btn_tools.clicked.connect(lambda: self.tools_menu.exec(btn_tools.mapToGlobal(btn_tools.rect().bottomLeft())))
        btn_set = icon_button("gear", tr("Einstellungen: Autostart, Ingame-Overlay, Design, Hotkeys, Warnungen"))
        btn_set.clicked.connect(lambda: SettingsDialog(self).exec())
        head.addWidget(self.btn_tweaks)
        head.addWidget(btn_tools)
        head.addWidget(btn_set)
        head.addWidget(btn_upd)
        head.addWidget(btn_close)
        lay.addLayout(head)

        self.lbl_mouse = self._value_label()
        self.lbl_key = self._value_label()
        self.lbl_gpu = self._value_label()
        self.lbl_key.setToolTip(tr("Zeit zwischen aufeinanderfolgenden Tastenereignissen (Median).\n"
                                   "Das ist der Tastenabstand beim Tippen, kein Hardware-Polling."))
        self.lbl_mouse.setToolTip(tr("Zeit zwischen Maus-Bewegungsberichten (Median) ≈ Polling-Intervall."))
        for w in (self.lbl_mouse, self.lbl_key, self.lbl_gpu):
            lay.addWidget(w)
        self.lbl_fps = self._value_label()
        self.lbl_fps.setToolTip(tr("Bildrate des Spiels im Vordergrund aus RivaTuner Statistics Server (kommt mit MSI Afterburner).\n"
                                   "1% Low = so niedrig sind die FPS in den schlechtesten 1 % der Zeit (letzte 60 s, aus Stichproben).\n"
                                   "Ein Einbruch wird gemeldet, wenn die FPS unter 60 % des Durchschnitts fallen."))
        self.lbl_temp = self._value_label()
        self.lbl_temp.setToolTip(tr("GPU-/CPU-Temperatur. Grenzen einstellbar unter ⚙ › Warnungen."))
        lay.addWidget(self.lbl_fps)
        lay.addWidget(self.lbl_temp)

        # --- MSI Afterburner (Werte aus dem Afterburner-Shared-Memory) ---
        self.ab = AfterburnerReader()
        self.ab_tick = 0
        self.lbl_ab = self._value_label()
        self.lbl_ab.setToolTip(tr("Werte aus MSI Afterburner.\nStarte Afterburner, dann erscheinen hier Temperatur, Auslastung, Takt usw.\n"
                                  "Welche Werte es gibt, legst du in Afterburner unter Einstellungen › Überwachung fest."))
        self.lbl_ab.setText(self._row(tr("Afterburner:"), "…"))
        self.lbl_ab.setVisible(show_afterburner())
        lay.addWidget(self.lbl_ab)

        # --- Internet-Latenz für ausgewählte Anwendung ---
        self.net = NetMonitor()
        self.lbl_net = self._value_label()
        self.lbl_net.setToolTip(tr("Ping zum Server der gewählten Anwendung (ICMP, sonst TCP-Verbindungsaufbau).\n"
                                   "ICMP-Werte haben 1-ms-Auflösung."))
        lay.addWidget(self.lbl_net)
        self.cmb_app = AppCombo()
        self.cmb_app.setStyleSheet(COMBO_CSS)
        self.cmb_app.setToolTip(tr("Zeigt Anwendungen mit aktiver TCP-Verbindung (Browser, Launcher, Chat …).\n"
                                   "Reine UDP-Spiele erscheinen nicht – nutze dafür „Eigenes Ziel“ mit der Server-IP."))
        self.cmb_app.about_to_open.connect(self._refresh_apps)
        lay.addWidget(self.cmb_app)
        self.edt_host = QLineEdit()
        self.edt_host.setPlaceholderText(tr("Host oder IP eingeben, Enter drücken"))
        self.edt_host.setStyleSheet(COMBO_CSS)
        self.edt_host.setVisible(False)
        self.edt_host.returnPressed.connect(self._custom_host)
        lay.addWidget(self.edt_host)
        self._refresh_apps()
        self.cmb_app.currentIndexChanged.connect(self._net_selected)

        hint = QLabel(tr("Maus bewegen bzw. tippen, damit gemessen wird."))
        hint.setStyleSheet("color:#6b7385; font: 11px 'Segoe UI';")
        lay.addWidget(hint)
        row = QHBoxLayout()
        btn_measure = QPushButton(tr("Neu messen"))
        btn_measure.clicked.connect(self.remeasure)
        row.addWidget(btn_measure)
        row.addStretch(1)
        lay.addLayout(row)

        # --- Tweak-Panel mit Schaltern ---
        self.panel = QWidget()
        pl = QVBoxLayout(self.panel)
        pl.setContentsMargins(0, 4, 0, 0)
        pl.setSpacing(6)
        title = QLabel(tr("Tweaks  –  <span style='color:#2ecc71'>grün = an</span>, "
                         "<span style='color:#e5484d'>rot = aus</span>"))
        title.setTextFormat(Qt.RichText)
        title.setStyleSheet("color:#7fb2ff; font: 600 12px 'Segoe UI';")
        pl.addWidget(title)
        top = QHBoxLayout()
        self.btn_all_on = QPushButton(tr("Alle an"))
        self.btn_all_off = QPushButton(tr("Alle aus"))
        self.btn_all_on.setToolTip(tr("Schaltet alle verfügbaren Tweaks ein (außer den umstrittenen)."))
        self.btn_all_off.setToolTip(tr("Schaltet alle aktiven Tweaks aus und stellt die Originalwerte wieder her."))
        self.btn_all_on.clicked.connect(lambda: self._bulk(True))
        self.btn_all_off.clicked.connect(lambda: self._bulk(False))
        top.addWidget(self.btn_all_on)
        top.addWidget(self.btn_all_off)
        pl.addLayout(top)
        brow = QHBoxLayout()
        b_bk = QPushButton("💾 " + tr("Sichern"))
        b_bk.setToolTip(tr("Speichert, welche Tweaks gerade an sind, als Datei (Dokumente\\TimeTaskTweak\\Tweak-Backups)."))
        b_bk.clicked.connect(self._tweak_backup)
        b_rs = QPushButton("↺ " + tr("Wiederherstellen"))
        b_rs.setToolTip(tr("Lädt eine Sicherung und schaltet die Tweaks genau so wie damals."))
        b_rs.clicked.connect(self._tweak_restore)
        brow.addWidget(b_bk)
        brow.addWidget(b_rs)
        pl.addLayout(brow)
        grow = QHBoxLayout()
        self.btn_gaming = QPushButton("🎮 " + tr("Gaming-Einstellungen (1 Klick)"))
        self.btn_gaming.setToolTip(tr("Schaltet Windows-Spielmodus, Höchstleistung, Game-DVR aus, Hintergrund-Apps aus und den "
                                      "TimeTaskTweak-Spielmodus ein. Der vorherige Zustand wird gesichert."))
        self.btn_gaming.clicked.connect(self._gaming_on)
        self.btn_gaming_undo = QPushButton("↶ " + tr("Rückgängig"))
        self.btn_gaming_undo.setToolTip(tr("Stellt den Zustand von vor dem Klick auf Gaming-Einstellungen wieder her."))
        self.btn_gaming_undo.clicked.connect(self._gaming_undo)
        grow.addWidget(self.btn_gaming, 1)
        grow.addWidget(self.btn_gaming_undo)
        pl.addLayout(grow)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        avail_h = QGuiApplication.primaryScreen().availableGeometry().height()
        self.scroll.setFixedHeight(max(150, min(300, avail_h - 560)))
        self.scroll.setStyleSheet(SCROLL_CSS)
        inner = QWidget()
        inner.setObjectName("inner")
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 0, 8, 0)
        il.setSpacing(2)
        for group in TWEAK_GROUPS:
            gl = QLabel(tr(group).upper())
            gl.setStyleSheet("color:#7fb2ff; font: 600 10px 'Segoe UI'; padding-top:8px;")
            il.addWidget(gl)
            for tw in [x for x in TWEAKS if x.group == group]:
                il.addWidget(self._make_row(tw))
        il.addStretch(1)
        self.scroll.setWidget(inner)
        self.scroll.viewport().setStyleSheet("background: transparent;")
        pl.addWidget(self.scroll)
        leg = self._legend(html.escape(tr("⟲ = wirkt erst nach Neustart/Neuanmeldung")).replace("⟲", RESTART_MARK))
        leg.setTextFormat(Qt.RichText)
        pl.addWidget(leg)

        orow = QHBoxLayout()
        b1 = QPushButton(tr("msconfig öffnen"))
        b1.clicked.connect(lambda: ctypes.windll.shell32.ShellExecuteW(
            None, "open", "msconfig.exe", None, None, 1))
        b2 = QPushButton(tr("Autostart-Programme"))
        b2.clicked.connect(lambda: ctypes.windll.shell32.ShellExecuteW(
            None, "open", "taskmgr.exe", "/0 /startup", None, 1))
        orow.addWidget(b1)
        orow.addWidget(b2)
        pl.addLayout(orow)
        b_sl = QPushButton("🔒 Setting Locker")
        b_sl.setToolTip(tr("Grafik-Einstellungen und Tastenbelegung für Fortnite, CS2, VALORANT und Warzone als Profile speichern und wechseln."))
        b_sl.clicked.connect(lambda: SettingLockerDialog(self).exec())
        pl.addWidget(b_sl)
        if not is_admin():
            btn_admin = QPushButton(tr("Als Administrator neu starten (für Admin-Tweaks)"))
            btn_admin.clicked.connect(self.relaunch_admin)
            pl.addWidget(btn_admin)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(80)
        self.log.setStyleSheet("background: rgba(0,0,0,0.35); color:#cfd6e4; border:none; "
                               "border-radius:8px; font: 11px 'Consolas';")
        pl.addWidget(self.log)
        # V6.7.1: Ist der Bildschirm zu niedrig (z. B. Laptop mit 125-150 % Skalierung), passt das Panel
        # nicht ganz aufs Fenster. Dann scrollt das ganze Panel (adjustSize), sonst nur die Schalter-Liste.
        self.panel.setObjectName("panelw")
        self.panel.setStyleSheet("QWidget#panelw { background: transparent; }")
        self.pscroll = QScrollArea()
        self.pscroll.setWidgetResizable(True)
        self.pscroll.setFrameShape(QFrame.NoFrame)
        self.pscroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.pscroll.setStyleSheet(SCROLL_CSS)
        self.pscroll.setWidget(self.panel)
        self.pscroll.viewport().setStyleSheet("background: transparent;")
        self.pscroll.setVisible(False)
        lay.addWidget(self.pscroll)

        credit = QLabel("Coded by %s  ·  V%s" % (AUTHOR, VERSION_LABEL))
        credit.setAlignment(Qt.AlignRight)
        credit.setStyleSheet("color:#4d5568; font: 10px 'Segoe UI';")
        lay.addWidget(credit)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(100)
        self.apply_design()

    @staticmethod
    def _legend(text):
        lb = QLabel(text)
        lb.setStyleSheet("color:#8a93a6; font: 11px 'Segoe UI';")
        return lb

    def _tip(self, tw):
        """Hover-Text: erklärt genau, was der Schalter ändert und was 'aus' bewirkt."""
        esc = html.escape
        head = "<span style='color:#7fb2ff'><b>%s</b></span><br>"
        parts = ["<b style='font-size:13px'>%s</b>" % esc(tw.title)]
        d = DETAILS.get(tw.tid)
        if d:
            for key, label in (("what", "Was passiert"), ("tech", "Technisch"), ("off", "Ausschalten")):
                parts.append("<br><br>" + head % esc(tr(label)) + esc(_pick(d[key])))
        else:
            parts.append("<br>" + esc(tw.desc))
        notes = []
        if tw.admin:
            notes.append(tr("Braucht Administratorrechte (Programm als Administrator starten)."))
        if tw.restart:
            notes.append(tr("Wirkt erst nach Neustart bzw. Neuanmeldung."))
        if tw.controversial:
            notes.append(tr("Wirkung je nach PC umstritten – ausprobieren und mit „Neu messen“ vergleichen."))
        if isinstance(tw, NvTweak):
            notes.append(tr("Experimentell: bitte in der NVIDIA-Systemsteuerung prüfen, ob der Wert gesetzt wurde."))
        if notes:
            parts.append("<br><br>" + head % esc(tr("Hinweise")) + "<br>".join("• " + esc(n) for n in notes))
        return "<table width='340'><tr><td>%s</td></tr></table>" % "".join(parts)

    def _make_row(self, tw):
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 2, 0, 2)
        h.setSpacing(8)
        lab = QLabel()
        lab.setTextFormat(Qt.RichText)
        lab.setWordWrap(True)
        mark = " " + RESTART_MARK if tw.restart else ""
        lab.setText("<span style='color:#e8ecf4; font-weight:600'>%s</span>%s<br>"
                    "<span style='color:#6b7385; font-size:10px'>%s</span>" % (tw.title, mark, tw.desc))
        tip = self._tip(tw)
        lab.setToolTip(tip)
        st = QLabel("…")
        st.setFixedWidth(70)
        st.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        st.setStyleSheet("color:#6b7385; font: 600 11px 'Segoe UI';")
        sw = ToggleSwitch()
        sw.setEnabled(False)
        sw.setToolTip(tip)
        st.setToolTip(tip)
        sw.clicked.connect(lambda checked, x=tw: self._toggle(x, checked))
        h.addWidget(lab, 1)
        if isinstance(tw, GameBoostTweak):
            gear2 = icon_button("gear", tr("Welche Programme gedrosselt werden"), w=30)
            gear2.clicked.connect(lambda: GameBoostDialog(self).exec())
            h.addWidget(gear2)
        if isinstance(tw, AfterburnerTweak):
            gear = icon_button("gear", tr("Afterburner-Einstellungen (werden bei jedem Start angewendet)"), w=30)
            gear.clicked.connect(self.open_ab_settings)
            h.addWidget(gear)
        h.addWidget(st)
        h.addWidget(sw)
        self.rows[tw.tid] = (sw, st, tw)
        return row

    @staticmethod
    def _value_label():
        lb = QLabel()
        lb.setTextFormat(Qt.RichText)
        lb.setWordWrap(True)
        lb.setStyleSheet("font: 13px 'Segoe UI';")
        return lb

    @staticmethod
    def _row(caption, value, extra=""):
        s = ("<span style='color:%s'>%s</span>&nbsp;&nbsp;"
             "<span style='color:%s; font-weight:600'>%s</span>" % (_DCOL["label"], caption, _DCOL["value"], value))
        if extra:
            s += "&nbsp;<span style='color:%s'>%s</span>" % (_DCOL["label"], extra)
        return s

    # --- Messwerte ---
    def refresh(self):
        m = self.monitor.mouse_stat()
        k = self.monitor.key_stat()
        if self.monitor.error:
            _set_text(self.lbl_mouse, self._row(tr("Maus:"), tr("Fehler"), self.monitor.error))
        elif m:
            info = " · ".join(x for x in (m[4], m[5]) if x) or tr("unbekannt")
            more = (" · " + tr("%d Geräte aktiv") % m[6]) if m[6] > 1 else ""
            _set_text(self.lbl_mouse, 
                self._row(tr("Maus:"), _fmt_ms(m[0], 2),
                          "(%.0f Hz)%s" % (m[1], "" if m[3] else tr(" · zuletzt"))) +
                "<br><span style='color:#6b7385; font-size:11px'>%s</span>" %
                (tr("Sensor: %s") % info + more))
        else:
            _set_text(self.lbl_mouse, self._row(tr("Maus:"), tr("bewege die Maus …")))
        if k:
            _set_text(self.lbl_key, 
                self._row(tr("Tastatur:"), _fmt_ms(k[0], 1),
                          "(%s%.0f Hz)%s" % ("" if k[5] else "≥", k[1], "" if k[3] else tr(" · zuletzt"))) +
                "<br><span style='color:#6b7385; font-size:11px'>%s</span>" %
                (tr("Verbindung: %s · Abfrage-Verzögerung Ø %s · max %s") %
                 ((k[4] or tr("unbekannt")) + (tr(" · laut Gerät") if k[6] == "usb" else tr(" · gemessen")),
                  _fmt_ms(k[0] / 2.0, 1), _fmt_ms(k[0], 1))))
        else:
            _set_text(self.lbl_key, self._row(tr("Tastatur:"), tr("halte 2 Tasten zugleich …")))
        if self.gpu_busy:
            val, extra = tr("misst …"), ""
        elif self.gpu and self.gpu.get("ok"):
            val, extra = "%.2f ms" % self.gpu["frame_ms"], "(%.0f FPS)" % self.gpu["fps"]
        elif self.gpu and self.gpu.get("fallback_ms"):
            val = "%.2f ms" % self.gpu["fallback_ms"]
            extra = tr("(%.0f FPS · Display)") % (1000.0 / self.gpu["fallback_ms"])
        else:
            val, extra = "–", ""
        _set_text(self.lbl_gpu, self._row("GPU:", val, extra) +
                             "<br><span style='color:#6b7385; font-size:11px'>%s</span>" % self.gpu_name)
        self.live["mouse"] = m if (m and not self.monitor.error) else None
        self.live["key"] = k
        self._refresh_ab()
        self._refresh_net()
        self._ft_tick = (self._ft_tick + 1) % 5
        if not self._ft_tick:
            self._refresh_fps_temp()
        self._game_tick = (self._game_tick + 1) % 10
        if not self._game_tick:
            self._game_check()
        self._hist_tick = (self._hist_tick + 1) % 10
        if not self._hist_tick:
            try:
                st = self.net.stats() or {}
                ping = st.get("cur") if st.get("status") == "ok" else None
            except Exception:
                ping = None
            self.history.append((time.time(), m[0] if m and m[3] else None, k[0] if k and k[3] else None, ping))

    def _refresh_ab(self):
        self.ab_tick = (self.ab_tick + 1) % 5          # alle 0,5 s reicht
        if self.ab_tick:
            return
        want = show_afterburner() and self.design["rows"].get("ab", True)
        if want == self.lbl_ab.isHidden():
            self.lbl_ab.setVisible(want)
            QTimer.singleShot(0, self.adjustSize)
        if not want:
            return
        try:
            vals = self.ab.read()
        except Exception:
            vals = None
        main, detail = afterburner_text(vals) if vals else ("", "")
        self.live["ab"] = (main, detail)
        if main or detail:
            txt = (self._row(tr("Afterburner:"), main or "–") +
                   ("<br><span style='color:#6b7385; font-size:11px'>%s</span>" % html.escape(detail)
                    if detail else ""))
        else:
            txt = ("<span style='color:#6b7385'>%s&nbsp;&nbsp;%s</span>" %
                   (tr("Afterburner:"), tr("nicht gestartet")))
        if txt != self.lbl_ab.text():
            lines_changed = txt.count("<br>") != self.lbl_ab.text().count("<br>")
            self.lbl_ab.setText(txt)
            if lines_changed:
                QTimer.singleShot(0, self.adjustSize)

    def _refresh_net(self):
        st = self.net.stats()
        self.live["net"] = st
        if st is None or (st["status"] == "ok" and not st.get("n")):
            self.lbl_net.setText(self._row(tr("Internet:"), tr("misst …")))
            return
        if st["status"] != "ok":
            self.lbl_net.setText(self._row(tr("Internet:"), html.escape(st["status"])))
            return
        cur = st["cur"]
        if cur is None:
            val = tr("Timeout")
        elif st["method"] == "ICMP":
            val = "&lt;1 ms" if cur < 1 else "%.0f ms" % cur
        else:
            val = "%.1f ms" % cur
        extra = ""
        if "avg" in st:
            extra = tr("(Ø %.1f · Jitter %.1f · Verlust %d %%)") % (st["avg"], st["jitter"], round(st["loss"]))
        self.lbl_net.setText(self._row(tr("Internet:"), val, extra) +
                             "<br><span style='color:#6b7385; font-size:11px'>→ %s · %s · %s</span>" %
                             (html.escape(st["target"]), html.escape(st["label"]), st["method"]))

    # --- V6.5: FPS, Temperatur, Spielerkennung, Ingame-Overlay, Design, Hotkeys ---
    def _refresh_fps_temp(self):
        dim = _DCOL["label"]
        st = FPS_MON.stats() if FPS_MON else None
        warn_drop = _ttt_get("FpsWarn", "1") == "1"
        self.live["fps"] = st
        if st:
            low = ("1%% Low %.0f · " % st["low1"]) if st["low1"] else ""
            val = "%.0f" % st["fps"]
            if st["drop"] and warn_drop:
                val = "<span style='color:#e5484d'>%s ⚠ %s</span>" % (val, tr("Einbruch"))
            txt = (self._row("FPS:", val, "(%sØ %.0f)" % (low, st["avg"] or st["fps"])) +
                   "<br><span style='color:#6b7385; font-size:11px'>%s</span>" %
                   html.escape(tr("Spiel: %s · Einbrüche: %d") % (st["app"], st["drops"])))
        else:
            why = tr("kein Spiel erkannt") if (FPS_MON and FPS_MON.available) else tr("RivaTuner/Afterburner nicht gestartet")
            txt = "<span style='color:%s'>FPS:&nbsp;&nbsp;%s</span>" % (dim, why)
        if txt != self.lbl_fps.text():
            self.lbl_fps.setText(txt)
            QTimer.singleShot(0, self.adjustSize)
        tm = TEMP_MON
        parts = []
        warns = tm.warnings() if tm else []
        hot = {w[0] for w in warns}
        self.live["temp"] = (tm.gpu if tm else None, tm.cpu if tm else None, warns)
        for nm, v in (("GPU", tm.gpu if tm else None), ("CPU", tm.cpu if tm else None)):
            if v is not None:
                s = "%s %.0f °C" % (nm, v)
                parts.append("<span style='color:#e5484d'>%s ⚠</span>" % s if nm in hot else s)
        if parts:
            txt = self._row(tr("Temperatur:"), " · ".join(parts))
            if warns:
                txt += "<br><span style='color:#e5484d; font-size:11px'>%s</span>" % html.escape(tr("Zu heiß! Lüftung/Staub prüfen oder Grafik runterdrehen."))
        else:
            txt = "<span style='color:%s'>%s&nbsp;&nbsp;%s</span>" % (dim, tr("Temperatur:"), tr("keine Daten (MSI Afterburner starten)"))
        if txt != self.lbl_temp.text():
            self.lbl_temp.setText(txt)
            QTimer.singleShot(0, self.adjustSize)
        if warns and time.time() - self._temp_warned > 300 and getattr(self, "tray", None) is not None:
            self._temp_warned = time.time()
            self.tray.showMessage("TimeTaskTweak", tr("Temperatur-Warnung: %s") %
                                  ", ".join("%s %.0f °C (Grenze %.0f)" % w for w in warns), QSystemTrayIcon.Warning, 6000)

    def _game_check(self):
        game = GAME_WATCH.game if GAME_WATCH else None
        d = self.design
        if game and not self._game:
            if d["hide_on_game"] and self.isVisible():
                self.hide()
                self._auto_hidden = True
                if getattr(self, "tray", None) is not None:
                    self.tray.update_menu()
                    if not self._game_hint_shown:
                        self._game_hint_shown = True
                        hk = hk_settings()
                        self.tray.showMessage("TimeTaskTweak", tr("%s erkannt – großes Fenster ausgeblendet. Ingame-Overlay ein/aus: %s") %
                                              (game, hk.get("ingame") or "–"), QSystemTrayIcon.Information, 4000)
        elif self._game and not game:
            if self._auto_hidden:
                self._auto_hidden = False
                self.show()
                if getattr(self, "tray", None) is not None:
                    self.tray.update_menu()
        self._game = game
        self._update_mini()

    def _update_mini(self):
        want = self.mini_user and ((self._game and self.design["mini_on"]) or self.mini_force)
        if want and not self.mini.isVisible():
            self.mini.show()
        elif not want and self.mini.isVisible():
            self.mini.hide()

    def mini_html(self, mode):
        """Inhalt des Ingame-Overlays, bezogen auf das Programm im Vordergrund.
        Standard: Programm, FPS, Ping, Maus, Tastatur. Erweitert: zusätzlich Details, Temperaturen, Afterburner."""
        d = self.design
        rows = d["rows"]
        lc, vc = d["label"], d["value"]
        px = round(12 * d["scale"] / 100)
        ext = mode == "extended"
        lines = []

        def item(label, value, color=None):
            return "<span style='color:%s'>%s</span> <b style='color:%s'>%s</b>" % (lc, label, color or vc, value)

        def small(text):
            return "<span style='color:%s; font-size:%dpx'>%s</span>" % (lc, max(9, px - 2), html.escape(text))
        _pid, fg = foreground_proc()
        if fg:
            lines.append(["<b style='color:%s'>▶ %s</b>" % (d["accent"], html.escape(fg))])
        st = self.live.get("fps")
        if rows.get("fps", True):
            if st:
                drop = st["drop"] and _ttt_get("FpsWarn", "1") == "1"
                ln = [item("FPS", "%.0f%s" % (st["fps"], " ⚠" if drop else ""), "#e5484d" if drop else None)]
                if st["low1"]:
                    ln.append(item("1% Low", "%.0f" % st["low1"]))
                if st["avg"]:
                    ln.append(item("Ø", "%.0f" % st["avg"]))
            else:
                ln = [item("FPS", "–"), small(tr("kein 3D-Programm") if (FPS_MON and FPS_MON.available)
                                              else tr("RivaTuner nicht gestartet"))]
            lines.append(ln)
        net = self.live.get("net")
        if rows.get("net", True):
            if net and net.get("status") == "ok" and net.get("n"):
                cur = net.get("cur")
                ln = [item("Ping", ("&lt;1 ms" if cur < 1 else "%.0f ms" % cur) if cur is not None else "Timeout",
                           "#e5484d" if cur is None else None)]
                if "avg" in net:
                    ln.append(item("Ø", "%.0f" % net["avg"]))
                    ln.append(item(tr("Jitter"), "%.1f" % net["jitter"]))
                    ln.append(item(tr("Verlust"), "%d %%" % round(net["loss"]), "#e5484d" if net["loss"] > 0 else None))
                lines.append(ln)
                if ext:
                    lines.append([small("→ %s · %s · %s" % (net.get("target", ""), net.get("label", ""), net.get("method", "")))])
            else:
                lines.append([item("Ping", "…")])
        m = self.live.get("mouse")
        if rows.get("mouse", True):
            if m:
                lines.append([item(tr("Maus"), "%.2f ms" % m[0]), item("", "%.0f Hz" % m[1]),
                              small(" · ".join(x for x in (m[4], m[5]) if x) + ("" if m[3] else tr(" · zuletzt")))])
            else:
                lines.append([item(tr("Maus"), "–")])
        k = self.live.get("key")
        if rows.get("key", True):
            if k:
                ln = [item(tr("Tastatur"), ("%.2f ms" if k[0] < 1 else "%.1f ms") % k[0]), item("", "%s%.0f Hz" % ("" if k[5] else "≥", k[1]))]
                if ext:
                    ln.append(small(tr("Verzögerung Ø %.1f ms") % (k[0] / 2.0)))
                ln.append(small((k[4] or "") + ("" if k[3] else tr(" · zuletzt"))))
                lines.append(ln)
            else:
                lines.append([item(tr("Tastatur"), "–")])
        temp = self.live.get("temp")
        if rows.get("temp", True) and temp:
            hot = {w[0] for w in temp[2]}
            ln = [item(nm, "%.0f °C" % v, "#e5484d" if nm in hot else None)
                  for nm, v in (("GPU", temp[0]), ("CPU", temp[1])) if v is not None and (ext or nm in hot)]
            if ln:
                lines.append(ln)
        ab = self.live.get("ab")
        if ext and rows.get("ab", True) and ab and show_afterburner():
            if ab[0]:
                lines.append([item("GPU", html.escape(ab[0]))])
            if ab[1]:
                lines.append([small(ab[1])])
        sep = "&nbsp;&nbsp;"
        body = "<br>".join(sep.join(x for x in ln if x) for ln in lines)
        return "<div style=\"font: %dpx 'Segoe UI'\">%s</div>" % (px, body or "TimeTaskTweak")

    def apply_design(self, reposition=False):
        d = self.design = design_get()
        _DCOL.update(label=d["label"], value=d["value"], accent=d["accent"])
        self._alpha = d["alpha"]
        sc = d["scale"] / 100.0
        self.setFixedWidth(round(400 * sc))
        css = "font: %dpx 'Segoe UI';" % round(13 * sc)
        for lb in (self.lbl_mouse, self.lbl_key, self.lbl_gpu, self.lbl_fps, self.lbl_temp, self.lbl_ab, self.lbl_net):
            lb.setStyleSheet(css)
        self.lbl_title.setStyleSheet("color:%s; font: 600 %dpx 'Segoe UI';" % (d["accent"], round(13 * sc)))
        r = d["rows"]
        self.lbl_mouse.setVisible(r.get("mouse", True))
        self.lbl_key.setVisible(r.get("key", True))
        self.lbl_gpu.setVisible(r.get("gpu", True))
        self.lbl_fps.setVisible(r.get("fps", True))
        self.lbl_temp.setVisible(r.get("temp", True))
        self.lbl_net.setVisible(r.get("net", True))
        self.cmb_app.setVisible(r.get("net", True))
        self.lbl_ab.setVisible(show_afterburner() and r.get("ab", True))
        self.lbl_fps.setText("")
        self.lbl_temp.setText("")
        self.update()
        self.mini.update()
        self._update_mini()
        QTimer.singleShot(0, self.adjustSize)
        if reposition:
            QTimer.singleShot(50, lambda: self.move(self.design_target().topLeft()))

    def design_target(self):
        d = self.design
        self.adjustSize()
        w, h = self.width(), self.height()
        geo = QGuiApplication.primaryScreen().availableGeometry()
        if d["pos"] == "free" and d.get("x") is not None:
            pt = QPointF(d["x"] + 10, d["y"] + 10).toPoint()
            if any(sc.availableGeometry().contains(pt) for sc in QGuiApplication.screens()):
                return QRect(d["x"], d["y"], w, h)
        c = d["pos"] if d["pos"] in ("tl", "tr", "bl", "br") else "tr"
        x = geo.left() + 20 if c in ("tl", "bl") else geo.right() - w - 20
        y = geo.top() + 20 if c in ("tl", "tr") else geo.bottom() - h - 20
        return QRect(x, y, w, h)

    def restart_hotkeys(self):
        try:
            if self.hotkeys is None:
                self.hotkeys = HotkeyManager(lambda a: self.bridge.hotkey.emit(a))
            self.hotkeys.start()
            if self.hotkeys.failed and getattr(self, "tray", None) is not None:
                self.tray.showMessage("TimeTaskTweak", tr("Hotkey schon von einem anderen Programm belegt: %s") %
                                      ", ".join(self.hotkeys.failed), QSystemTrayIcon.Warning, 5000)
        except Exception:
            pass

    def _info(self, text):
        if getattr(self, "tray", None) is not None:
            self.tray.showMessage("TimeTaskTweak", text, QSystemTrayIcon.Information, 3000)
        self.log.appendPlainText(text)

    def _on_hotkey(self, action):
        if action == "overlay":
            self._auto_hidden = False
            self.toggle_visible()
        elif action == "ingame":
            if self.mini.isVisible():
                self.mini_user = False
                self.mini_force = False
            else:
                self.mini_user = True
                self.mini_force = not (self._game and self.design["mini_on"])
            self._update_mini()
            self._info(tr("Ingame-Overlay: %s") % (tr("an") if self.mini.isVisible() else tr("aus")) +
                       ("" if self._game else "  (" + tr("kein Spiel erkannt") + ")"))
        elif action == "gameboost":
            tw = next(t for t in TWEAKS if t.tid == "game_boost")
            want = not gb_enabled()

            def work():
                ok, msg = set_tweak(tw, want)
                self.bridge.info.emit(tr("Spielmodus: %s") % (tr("an") if want else tr("aus")))
                self.bridge.states.emit(get_states())
            threading.Thread(target=work, daemon=True).start()
        elif action.startswith("profile"):
            target = hk_settings().get(action + "_target", "")
            gid, _, name = target.partition("|")
            if gid not in SL_GAMES or not name:
                return

            def work():
                try:
                    n = sl_apply(gid, name)
                    self.bridge.info.emit(tr("Profil „%s“ für %s angewendet (%d Dateien).") % (name, SL_GAMES[gid]["name"], n))
                except Exception as e:
                    self.bridge.info.emit(tr("Profil nicht angewendet: %s") % e)
            threading.Thread(target=work, daemon=True).start()

    def _gaming_on(self):
        self.btn_gaming.setEnabled(False)

        def work():
            try:
                res = gaming_preset_apply(lambda tw, ok, msg: self.bridge.toggle_done.emit(tw.tid, True, ok, msg))
                self.bridge.info.emit(tr("Gaming-Einstellungen aktiv (%d geändert). Mit „Rückgängig“ zurück.") % len(res))
            except Exception as e:
                self.bridge.info.emit(tr("Fehler") + ": " + str(e))
            self.bridge.states.emit(get_states())
            self.bridge.bulk_done.emit()
        threading.Thread(target=work, daemon=True).start()

    def _gaming_undo(self):
        self.btn_gaming_undo.setEnabled(False)

        def work():
            try:
                res = gaming_preset_undo(lambda tw, ok, msg: self.bridge.toggle_done.emit(tw.tid, False, ok, msg))
                self.bridge.info.emit(tr("Vorheriger Zustand wiederhergestellt (%d geändert).") % len(res))
            except Exception as e:
                self.bridge.info.emit(str(e))
            self.bridge.states.emit(get_states())
            self.bridge.bulk_done.emit()
        threading.Thread(target=work, daemon=True).start()


    def _refresh_apps(self):
        cur = self.cmb_app.currentData() or "auto|"
        apps = net_apps()
        self.cmb_app.blockSignals(True)
        self.cmb_app.clear()
        self.cmb_app.addItem(tr("Automatisch: Programm im Vordergrund"), "auto|")
        self.cmb_app.addItem(tr("Internet allgemein (1.1.1.1)"), "internet|1.1.1.1")
        self.cmb_app.addItem(tr("Eigenes Ziel …"), "custom|")
        for n, c in apps:
            self.cmb_app.addItem(_conn_label(n, c), "app|" + n)
        idx = self.cmb_app.findData(cur)
        if idx < 0 and cur.startswith("app|"):
            self.cmb_app.addItem(tr("%s  ·  keine Verbindung") % cur[4:], cur)
            idx = self.cmb_app.count() - 1
        self.cmb_app.setCurrentIndex(max(idx, 0))
        self.cmb_app.blockSignals(False)

    def _net_selected(self, idx):
        kind, _, value = (self.cmb_app.itemData(idx) or "internet|1.1.1.1").partition("|")
        self.edt_host.setVisible(kind == "custom")
        if kind == "custom":
            self.net.set_mode(("custom", self.edt_host.text().strip()))
            self.edt_host.setFocus()
        else:
            self.net.set_mode((kind, value))
        QTimer.singleShot(0, self.adjustSize)

    def _custom_host(self):
        self.net.set_mode(("custom", self.edt_host.text().strip()))

    def start_gpu(self):
        if self.gpu_busy:
            return
        self.gpu_busy = True
        threading.Thread(target=self._gpu_worker, daemon=True).start()

    def _gpu_worker(self):
        if self.gpu_name == tr("GPU wird erkannt …"):
            self.bridge.gpu_name.emit(detect_gpu_name())
        self.bridge.gpu_result.emit(run_gpu_bench())

    def _set_gpu_name(self, name):
        self.gpu_name = name

    def _set_gpu_result(self, res):
        if not res.get("ok"):
            hz = QGuiApplication.primaryScreen().refreshRate() or 60.0
            res = dict(res, fallback_ms=1000.0 / hz)
        self.gpu = res
        self.gpu_busy = False

    def remeasure(self):
        self.monitor.reset()
        self.net.clear()
        self.start_gpu()

    # --- Tweaks ---
    def _tweak_backup(self):
        os.makedirs(TB_DIR, exist_ok=True)
        p, _ = QFileDialog.getSaveFileName(self, tr("Tweaks sichern"),
                                           os.path.join(TB_DIR, "Tweaks_%s.json" % time.strftime("%Y-%m-%d_%H-%M")),
                                           "TimeTaskTweak (*.json)")
        if not p:
            return
        try:
            tweak_backup_save(p)
            self.log.appendPlainText(tr("Sicherung gespeichert: %s") % p)
        except Exception as e:
            self.log.appendPlainText(tr("Fehler") + ": " + str(e))

    def _tweak_restore(self):
        os.makedirs(TB_DIR, exist_ok=True)
        p, _ = QFileDialog.getOpenFileName(self, tr("Wiederherstellen"), TB_DIR, "TimeTaskTweak (*.json)")
        if not p:
            return
        try:
            data = tweak_backup_load(p)
        except Exception as e:
            self.log.appendPlainText(tr("Fehler") + ": " + str(e))
            return
        self.btn_all_on.setEnabled(False)
        self.btn_all_off.setEnabled(False)
        want = data["states"]

        def work():
            cur = get_states()
            for tw in TWEAKS:
                w = want.get(tw.tid)
                if w is None or cur.get(tw.tid) is None or cur.get(tw.tid) == w or tw.unavailable_reason():
                    continue
                ok, msg = set_tweak(tw, bool(w))
                self.bridge.toggle_done.emit(tw.tid, bool(w), ok, msg)
            self.bridge.states.emit(get_states())
            self.bridge.bulk_done.emit()
        threading.Thread(target=work, daemon=True).start()
        self.log.appendPlainText(tr("Sicherung vom %s wird angewendet …") % data.get("time", "?"))

    def open_ab_settings(self):
        AfterburnerDialog(self).exec()
        self.refresh_states()

    # V6.7: Fenstergröße an den Bildschirm anpassen. Vorher hatte die Tweak-Liste eine feste Höhe nach
    # einer Schätzung für den Hauptbildschirm; bei Skalierung 125-150 %, kleinen Bildschirmen oder dem
    # Fenster auf einem zweiten Monitor ragte das Fenster unten aus dem Bild und die Liste ließ sich nicht
    # (bis zum Ende) scrollen.
    def _screen_geo(self):
        sc = QGuiApplication.screenAt(self.geometry().center()) or self.screen() or QGuiApplication.primaryScreen()
        return sc.availableGeometry()

    def adjustSize(self):
        scroll = getattr(self, "scroll", None)
        panel = getattr(self, "panel", None)
        pscroll = getattr(self, "pscroll", None)
        keep = scroll.verticalScrollBar().value() if scroll is not None else None
        pkeep = pscroll.verticalScrollBar().value() if pscroll is not None else None
        if scroll is not None and pscroll is not None and pscroll.isVisible():
            geo = self._screen_geo()
            inner = scroll.widget()
            want = inner.sizeHint().height() if inner is not None else 300
            outside = max(0, self._content_height() - pscroll.height())     # alles außer dem Panel
            room = geo.height() - outside - 16                                # Platz fürs Panel
            other = max(0, panel.sizeHint().height() - scroll.height())       # Panel ohne Liste
            if room - other >= 220:
                # genug Platz: nur die Liste scrollt, Knöpfe bleiben sichtbar
                scroll.setFixedHeight(int(max(110, min(want, room - other, 560))))
                pscroll.setFixedHeight(int(min(room, other + scroll.height())))
            else:
                # kleiner Bildschirm: Liste ganz zeigen und das ganze Panel scrollen
                scroll.setFixedHeight(int(want))
                pscroll.setFixedHeight(int(max(120, room)))
        self._fit_to_content()
        self._sync_native_size()
        if keep is not None:          # Liste nicht unter dem Mauszeiger verrutschen lassen
            scroll.verticalScrollBar().setValue(keep)
            pscroll.verticalScrollBar().setValue(pkeep)
        self._keep_on_screen()

    # V6.7.2: QWidget.adjustSize() rechnet Zeilen mit Zeilenumbruch (z. B. die lange Tastatur-Zeile) nicht
    # mit ein. Das Fenster war dann ~15 px zu klein, Windows hat es selbst vergrößert, und Qts Größe passte
    # nicht mehr zur echten Fenstergröße. Folge: das durchsichtige Fenster zeichnete sich nicht mehr neu,
    # die App wirkte beim Schalten und nach den Einstellungen eingefroren.
    def _content_height(self, w=None):
        lay = self.layout()
        w = w or max(self.minimumWidth(), self.sizeHint().width())
        if lay is not None and lay.hasHeightForWidth():
            return lay.totalHeightForWidth(w)
        return self.sizeHint().height()

    def _fit_to_content(self):
        w = max(self.minimumWidth(), self.sizeHint().width())
        h = max(self._content_height(w), self.minimumSizeHint().height())
        if (w, h) != (self.width(), self.height()):
            self.resize(w, h)

    def _native_height(self):
        try:
            r = wt.RECT()
            if ctypes.windll.user32.GetWindowRect(int(self.winId()), ctypes.byref(r)):
                return round((r.bottom - r.top) / max(1.0, self.devicePixelRatioF()))
        except Exception:
            pass
        return None

    def _sync_native_size(self):
        # Sicherheitsnetz: weicht die echte Fensterhöhe trotzdem ab, übernimmt Qt die echte Höhe.
        nh = self._native_height()
        if nh is not None and abs(nh - self.height()) > 1:
            self.resize(self.width(), nh)

    def _keep_on_screen(self):
        if not self.isVisible():
            return
        geo = self._screen_geo()
        r = self.frameGeometry()
        x = min(max(r.left(), geo.left()), max(geo.left(), geo.right() - r.width() + 1))
        y = min(max(r.top(), geo.top()), max(geo.top(), geo.bottom() - r.height() + 1))
        if (x, y) != (r.left(), r.top()):
            self.move(x, y)

    def toggle_panel(self):
        show = not self.pscroll.isVisible()
        self.pscroll.setVisible(show)
        self.btn_tweaks.setText("Tweaks ▴" if show else "Tweaks ▾")
        QTimer.singleShot(0, self.adjustSize)

    def refresh_states(self):
        threading.Thread(target=lambda: self.bridge.states.emit(get_states()), daemon=True).start()

    def _apply_states(self, states):
        for tid, (sw, st, tw) in self.rows.items():
            s = states.get(tid)
            reason = tw.unavailable_reason()
            if reason or s is None:
                sw.setEnabled(False)
                sw.set_state(False)
                st.setText(reason or tr("unbekannt"))
                st.setStyleSheet("color:#6b7385; font: 600 10px 'Segoe UI';")
            else:
                sw.setEnabled(True)
                sw.set_state(s)
                st.setText(tr("AN") if s else tr("AUS"))
                st.setStyleSheet("color:%s; font: 700 11px 'Segoe UI';" %
                                 ("#2ecc71" if s else "#e5484d"))

    def _toggle(self, tw, want):
        self.rows[tw.tid][0].setEnabled(False)
        threading.Thread(target=self._toggle_worker, args=(tw, want), daemon=True).start()

    def _toggle_worker(self, tw, want):
        ok, msg = set_tweak(tw, want)
        self.bridge.toggle_done.emit(tw.tid, want, ok, msg)
        self.bridge.states.emit(get_states())

    def _toggle_done(self, tid, want, ok, msg):
        tw = self.rows[tid][2]
        text = "%s %s: %s" % ("✔" if ok else "✘", tw.title, tr("an") if want else tr("aus"))
        if ok and tw.restart:
            text += tr("  (Neustart nötig)")
        if msg:
            text += "  – " + msg
        self.log.appendPlainText(text)

    def _bulk(self, want):
        self.btn_all_on.setEnabled(False)
        self.btn_all_off.setEnabled(False)
        threading.Thread(target=self._bulk_worker, args=(want,), daemon=True).start()

    def _bulk_worker(self, want):
        states = get_states()
        for tw in TWEAKS:
            s = states.get(tw.tid)
            if s is None or tw.unavailable_reason():
                continue
            if want and (s or tw.controversial):
                continue
            if not want and not s:
                continue
            ok, msg = set_tweak(tw, want)
            self.bridge.toggle_done.emit(tw.tid, want, ok, msg)
        self.bridge.states.emit(get_states())
        self.bridge.bulk_done.emit()

    def _bulk_done(self):
        self.btn_all_on.setEnabled(True)
        self.btn_all_off.setEnabled(True)
        self.btn_gaming.setEnabled(True)
        self.btn_gaming_undo.setEnabled(True)

    def update_autostart_button(self):
        on = autostart_enabled()
        tray = getattr(self, "tray", None)
        if tray is not None and hasattr(tray, "act_autostart"):
            tray.act_autostart.setChecked(on)

    def toggle_autostart(self, parent=None):
        want = not autostart_enabled()
        err = set_autostart(want)
        self.update_autostart_button()
        if err:
            box = QMessageBox(parent or self)
            box.setWindowTitle("TimeTaskTweak")
            box.setIcon(QMessageBox.Warning)
            box.setText(err)
            box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            box.exec()
            return
        tray = getattr(self, "tray", None)
        if tray is not None:
            tray.showMessage("TimeTaskTweak",
                             tr("Autostart ist an: TimeTaskTweak startet mit Windows im Hintergrund.") if want
                             else tr("Autostart ist aus: TimeTaskTweak startet nicht mehr mit Windows."),
                             QSystemTrayIcon.Information, 3000)

    def hide_to_tray(self):
        self.hide()
        tray = getattr(self, "tray", None)
        if tray is not None:
            tray.update_menu()
            if not getattr(self, "_tray_hint_shown", False):
                self._tray_hint_shown = True
                tray.showMessage("TimeTaskTweak",
                                 tr("TimeTaskTweak läuft im Hintergrund. Rechtsklick auf das Symbol: Anzeigen oder Beenden."),
                                 QSystemTrayIcon.Information, 4000)

    # --- Zweiter Programmstart: dieses Fenster nach vorne holen ---
    def allow_show_msg(self):
        self._show_msg = _show_msg_id()
        try:
            # auch Nachrichten von einer Instanz ohne Adminrechte annehmen, wenn diese hier Admin ist
            ctypes.windll.user32.ChangeWindowMessageFilterEx(wt.HWND(int(self.winId())), self._show_msg, 1, None)
        except Exception:
            pass

    def nativeEvent(self, event_type, message):
        try:
            msg = getattr(self, "_show_msg", 0)
            if msg and wt.MSG.from_address(int(message)).message == msg:
                QTimer.singleShot(0, self.bring_to_front)
                return True, 0
        except Exception:
            pass
        return False, 0          # alle anderen Nachrichten normal von Qt verarbeiten lassen

    def bring_to_front(self):
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        self.activateWindow()
        _keep = getattr(self, "_keep_on_screen", None)
        if _keep:
            _keep()
        if getattr(self, "tray", None) is not None:
            self.tray.update_menu()

    def toggle_visible(self):
        if self.isVisible():
            self.hide_to_tray()
        else:
            self.show()
            self.raise_()
            if getattr(self, "tray", None) is not None:
                self.tray.update_menu()

    def relaunch_admin(self):
        params = "--relaunch" if FROZEN else '"%s" --relaunch' % os.path.abspath(__file__)
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        if rc > 32:
            self.app.quit()

    # --- Verschieben per Maus ---
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._press_pos = self.pos()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _e):
        if self._drag is not None and self.pos() != getattr(self, "_press_pos", self.pos()):
            self.design["pos"], self.design["x"], self.design["y"] = "free", self.x(), self.y()
            design_save(self.design)          # verschoben -> Position merken
        self._drag = None


DLG_CSS = """
QDialog { background: #12161f; }
QLabel { color: #e8ecf4; font-family: 'Segoe UI'; }
QPlainTextEdit { background: rgba(0,0,0,0.35); color: #dfe5f2; border: 1px solid rgba(255,255,255,0.12);
                 border-radius: 8px; font: 13px 'Segoe UI'; padding: 6px; }
""" + BTN_CSS


class HistoryChart(QWidget):
    """Einfaches Liniendiagramm für einen Messwert über die Zeit."""

    def __init__(self, title, unit, color):
        super().__init__()
        self.title, self.unit, self.color = title, unit, QColor(color)
        self.points = []                 # [(t, value or None)]
        self.span = 300
        self.setMinimumHeight(110)

    def set_data(self, points, span):
        self.points, self.span = points, span
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(46, 22, -8, -16)
        p.fillRect(self.rect(), QColor(0, 0, 0, 70))
        vals = [v for _t, v in self.points if v is not None]
        p.setPen(QColor("#e8ecf4"))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        head = self.title
        if vals:
            avg = sum(vals) / len(vals)
            head += "   Ø %.1f %s · max %.1f %s · %s %d" % (avg, self.unit, max(vals), self.unit,
                                                          tr("Spitzen"), sum(1 for v in vals if v > avg * 2 and v > 1))
        p.drawText(8, 15, head)
        if not vals:
            p.setPen(QColor("#6b7385"))
            p.drawText(r, Qt.AlignCenter, tr("noch keine Werte"))
            return
        vmax = max(vals) * 1.15 or 1.0
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor("#6b7385"))
        for i in range(3):
            y = r.bottom() - r.height() * i / 2
            p.drawLine(r.left(), int(y), r.right(), int(y))
            p.drawText(4, int(y) + 4, "%.0f" % (vmax * i / 2))
        now = self.points[-1][0]
        pen = QPen(self.color, 1.6)
        p.setPen(pen)
        prev = None
        avg = sum(vals) / len(vals)
        for t, v in self.points:
            if v is None:
                prev = None
                continue
            x = r.right() - (now - t) / self.span * r.width()
            if x < r.left():
                continue
            y = r.bottom() - min(v, vmax) / vmax * r.height()
            pt = QPointF(x, y)
            if prev is not None:
                p.drawLine(prev, pt)
            if v > avg * 2 and v > 1:
                p.setBrush(QColor("#e5484d"))
                p.drawEllipse(pt, 2.5, 2.5)
                p.setBrush(Qt.NoBrush)
            prev = pt
        p.setPen(QColor("#6b7385"))
        p.drawText(r.left(), self.rect().bottom() - 2, tr("vor %d min") % (self.span // 60))
        p.drawText(r.right() - 30, self.rect().bottom() - 2, tr("jetzt"))


class HistoryDialog(QDialog):
    """Latenz-Verlauf: Maus, Tastatur und Ping der letzten Minuten, mit Spitzen."""

    def __init__(self, overlay):
        super().__init__(overlay)
        self.ov = overlay
        self.setWindowTitle(tr("Latenz-Verlauf") + " – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumSize(620, 470)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        top = QHBoxLayout()
        h = QLabel("📈 " + tr("Latenz-Verlauf"))
        h.setStyleSheet("font: 600 16px 'Segoe UI';")
        top.addWidget(h, 1)
        self.cmb = QComboBox()
        self.cmb.setStyleSheet(COMBO_CSS)
        for m in (5, 15, 30, 60):
            self.cmb.addItem(tr("letzte %d min") % m, m * 60)
        self.cmb.currentIndexChanged.connect(self._update)
        top.addWidget(self.cmb)
        lay.addLayout(top)
        sub = QLabel(tr("Rote Punkte = Spitzen (mehr als doppelt so hoch wie der Durchschnitt). Aufgezeichnet wird, solange TimeTaskTweak läuft."))
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#8a93a6; font: 11px 'Segoe UI';")
        lay.addWidget(sub)
        self.c_mouse = HistoryChart(tr("Maus"), "ms", "#7fb2ff")
        self.c_key = HistoryChart(tr("Tastatur"), "ms", "#2ecc71")
        self.c_ping = HistoryChart("Ping", "ms", "#f5a524")
        for c in (self.c_mouse, self.c_key, self.c_ping):
            lay.addWidget(c, 1)
        row = QHBoxLayout()
        b = QPushButton(tr("Als CSV speichern …"))
        b.clicked.connect(self._export)
        row.addWidget(b)
        row.addStretch(1)
        bc = QPushButton(tr("Schließen"))
        bc.clicked.connect(self.accept)
        row.addWidget(bc)
        lay.addLayout(row)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update)
        self.timer.start(1000)
        self._update()

    def _update(self):
        span = self.cmb.currentData() or 300
        now = time.time()
        pts = [x for x in self.ov.history if now - x[0] <= span]
        self.c_mouse.set_data([(x[0], x[1]) for x in pts], span)
        self.c_key.set_data([(x[0], x[2]) for x in pts], span)
        self.c_ping.set_data([(x[0], x[3]) for x in pts], span)

    def _export(self):
        p, _ = QFileDialog.getSaveFileName(self, tr("Als CSV speichern …"),
                                           os.path.join(_documents_dir(), "TimeTaskTweak-Verlauf_%s.csv" % time.strftime("%Y-%m-%d_%H-%M")),
                                           "CSV (*.csv)")
        if not p:
            return
        with open(p, "w", encoding="utf-8-sig") as f:
            f.write("Zeit;Maus ms;Tastatur ms;Ping ms\n")
            for t, m, k, pg in self.ov.history:
                f.write("%s;%s;%s;%s\n" % (time.strftime("%H:%M:%S", time.localtime(t)),
                                           "" if m is None else ("%.2f" % m).replace(".", ","),
                                           "" if k is None else ("%.2f" % k).replace(".", ","),
                                           "" if pg is None else ("%.1f" % pg).replace(".", ",")))


class GameBoostDialog(QDialog):
    """Einstellungen für den Spielmodus: welche Programme gedrosselt werden."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Spielmodus") + " – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumSize(460, 440)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        h = QLabel("🎮 " + tr("Spielmodus"))
        h.setStyleSheet("font: 600 16px 'Segoe UI';")
        lay.addWidget(h)
        sub = QLabel(tr("Sobald ein Spiel läuft, bekommen diese Programme die Priorität „Niedriger als normal“. "
                        "Nach dem Spiel (oder beim Beenden von TimeTaskTweak) wird alles zurückgesetzt. "
                        "Nichts wird beendet. Ein Programm pro Zeile."))
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#8a93a6; font: 12px 'Segoe UI';")
        lay.addWidget(sub)
        self.ed = QPlainTextEdit("\n".join(gb_list()))
        lay.addWidget(self.ed, 1)
        self.lbl = QLabel()
        self.lbl.setWordWrap(True)
        self.lbl.setStyleSheet("color:#8a93a6; font: 11px 'Segoe UI';")
        lay.addWidget(self.lbl)
        game, names = GAME_BOOST.status() if GAME_BOOST else (None, [])
        if game:
            self.lbl.setText(tr("Aktiv: %s läuft – gedrosselt: %s") % (game, ", ".join(names) or "–"))
        else:
            self.lbl.setText(tr("Gerade läuft kein Spiel – nichts gedrosselt."))
        row = QHBoxLayout()
        bd = QPushButton(tr("Standardliste"))
        bd.clicked.connect(lambda: self.ed.setPlainText("\n".join(GB_DEFAULT)))
        row.addWidget(bd)
        row.addStretch(1)
        bs = QPushButton(tr("Speichern"))
        bs.setStyleSheet("QPushButton{background:#1f9d55;color:white;font-weight:600;"
                         "border:none;border-radius:8px;padding:7px 16px;}")
        bs.clicked.connect(self._save)
        row.addWidget(bs)
        bc = QPushButton(tr("Abbrechen"))
        bc.clicked.connect(self.reject)
        row.addWidget(bc)
        lay.addLayout(row)

    def _save(self):
        gb_save_list(self.ed.toPlainText().splitlines())
        if GAME_BOOST is not None:
            GAME_BOOST.restore()            # neue Liste gilt ab dem nächsten Durchlauf
        self.accept()


class MiniOverlay(QWidget):
    """Kleines Ingame-Overlay (wie bei NVIDIA): immer im Vordergrund, klick-durchlässig, nimmt keinen Fokus.
    Kein Eingriff in das Spiel (keine Injection) – funktioniert über Spielen im Fenster- oder randlosen Vollbildmodus."""

    def __init__(self, overlay):
        super().__init__()
        self.ov = overlay
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool |
                            Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        self.lbl = QLabel()
        self.lbl.setTextFormat(Qt.RichText)
        lay.addWidget(self.lbl)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_content)
        # Manche randlosen Spiele setzen sich selbst laufend nach ganz oben ("immer im Vordergrund").
        # Dann prüfen wir alle 30 ms und holen das Overlay nur zurück, wenn es wirklich verdeckt ist (kostet praktisch nichts).
        self.ztimer = QTimer(self)
        self.ztimer.timeout.connect(self._keep_above)
        self._n = 0

    def showEvent(self, e):
        super().showEvent(e)
        self.timer.start(500)
        self.ztimer.start(30)
        self._hook_zorder(True)
        self.update_content()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()
        self.ztimer.stop()
        self._hook_zorder(False)

    _WINEVENTPROC = ctypes.WINFUNCTYPE(None, wt.HANDLE, wt.DWORD, wt.HWND, wt.LONG, wt.LONG, wt.DWORD, wt.DWORD)

    def _hook_zorder(self, on):
        """Windows meldet uns sofort, wenn sich die Fensterreihenfolge ändert (EVENT_OBJECT_REORDER).
        WINEVENT_OUTOFCONTEXT: läuft nur in unserem Prozess, nichts wird in das Spiel geladen."""
        try:
            u32 = ctypes.windll.user32
            if on and not getattr(self, "_zhook", None):
                self._zcb = self._WINEVENTPROC(lambda *_a: self._keep_above())
                u32.SetWinEventHook.restype = wt.HANDLE
                u32.SetWinEventHook.argtypes = [wt.DWORD, wt.DWORD, wt.HMODULE, self._WINEVENTPROC,
                                                wt.DWORD, wt.DWORD, wt.DWORD]
                self._zhook = u32.SetWinEventHook(0x8004, 0x8004, None, self._zcb, 0, 0, 0x0000 | 0x0002)
            elif not on and getattr(self, "_zhook", None):
                u32.UnhookWinEvent.argtypes = [wt.HANDLE]
                u32.UnhookWinEvent(self._zhook)
                self._zhook = None
        except Exception:
            pass

    def _keep_above(self):
        """Nur wenn das Vordergrundfenster selbst 'topmost' ist und über uns liegt, neu nach oben holen."""
        try:
            u32 = ctypes.windll.user32
            u32.GetForegroundWindow.restype = wt.HWND
            u32.GetWindow.restype = wt.HWND
            u32.GetWindow.argtypes = [wt.HWND, wt.UINT]
            u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
            fg = u32.GetForegroundWindow()
            me = int(self.winId())
            if not fg or int(fg) == me or not (u32.GetWindowLongW(fg, -20) & 0x8):   # WS_EX_TOPMOST
                return
            h = u32.GetWindow(wt.HWND(me), 3)          # GW_HWNDPREV: liegt das Spiel über uns?
            for _ in range(64):
                if not h:
                    return
                if int(h) == int(fg):
                    self._topmost()
                    return
                h = u32.GetWindow(h, 3)
            self._topmost()
        except Exception:
            pass

    def paintEvent(self, _e):
        d = self.ov.design
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(10, 12, 18, min(230, d["alpha"])))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(self.rect(), 8, 8)

    def update_content(self):
        d = self.ov.design
        txt = self.ov.mini_html(d["mini_mode"])
        if txt != self.lbl.text():
            self.lbl.setText(txt)
            self.adjustSize()
        self.place()
        self._topmost()

    def _topmost(self):
        """Fenster an die Spitze der 'immer im Vordergrund'-Ebene holen (randlose Spiele setzen sich oft selbst dorthin).
        Wichtig: HWND_TOPMOST (-1) muss als Zeiger übergeben werden, sonst schlägt der Aufruf unter 64 Bit still fehl."""
        try:
            u32 = ctypes.windll.user32
            u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
            u32.SetWindowPos.restype = wt.BOOL
            # SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_SHOWWINDOW
            u32.SetWindowPos(wt.HWND(int(self.winId())), wt.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0040)
        except Exception:
            pass

    def _game_screen(self):
        """Bildschirm, auf dem das Spiel (Vordergrundfenster) läuft – sonst der Hauptbildschirm."""
        try:
            u32 = ctypes.windll.user32
            u32.GetForegroundWindow.restype = wt.HWND
            hwnd = u32.GetForegroundWindow()
            r = wt.RECT()
            if hwnd and u32.GetWindowRect(hwnd, ctypes.byref(r)):
                cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2
                for sc in QGuiApplication.screens():
                    g, f = sc.geometry(), sc.devicePixelRatio()
                    if g.x() * f <= cx < (g.x() + g.width()) * f and g.y() * f <= cy < (g.y() + g.height()) * f:
                        return sc
        except Exception:
            pass
        return QGuiApplication.primaryScreen()

    def place(self):
        geo = self._game_screen().geometry()
        c = self.ov.design["mini_corner"]
        m = 12
        x = geo.left() + m if c in ("tl", "bl") else geo.right() - self.width() - m
        y = geo.top() + m if c in ("tl", "tr") else geo.bottom() - self.height() - m
        if (x, y) != (self.x(), self.y()):
            self.move(x, y)


def _color_btn(color):
    b = QPushButton()
    b.setFixedWidth(60)
    b.setProperty("color", color)
    b.setStyleSheet("background:%s; border:1px solid rgba(255,255,255,0.3); border-radius:6px; min-height:22px;" % color)
    return b


class SettingsDialog(QDialog):
    """Einstellungen: Overlay-Design, Ingame-Overlay, Hotkeys, Warnungen."""

    def __init__(self, overlay):
        super().__init__(overlay)
        self.ov = overlay
        self.setWindowTitle(tr("Einstellungen") + " – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS + "QCheckBox{color:#e8ecf4;font:12px 'Segoe UI';} QTabWidget::pane{border:1px solid rgba(255,255,255,0.12);border-radius:8px;}"
                           "QTabBar::tab{background:rgba(255,255,255,0.06);color:#cfd6e4;padding:6px 12px;border-radius:6px;margin:2px;}"
                           "QTabBar::tab:selected{background:rgba(127,178,255,0.3);color:white;}"
                           "QSpinBox,QLineEdit{background:rgba(0,0,0,0.35);color:#e8ecf4;border:1px solid rgba(255,255,255,0.15);border-radius:6px;padding:3px;}" + SPIN_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumWidth(560)
        self.d = design_get()
        self.hk = hk_settings()
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        tabs.addTab(self._tab_general(), tr("Allgemein"))
        tabs.addTab(self._tab_ingame(), tr("Ingame-Overlay"))
        tabs.addTab(self._tab_design(), tr("Design"))
        tabs.addTab(self._tab_hotkeys(), tr("Hotkeys"))
        tabs.addTab(self._tab_warn(), tr("Warnungen"))
        lay.addWidget(tabs)
        row = QHBoxLayout()
        b_def = QPushButton(tr("Standard"))
        b_def.setToolTip(tr("Design auf Standard zurücksetzen"))
        b_def.clicked.connect(self._defaults)
        row.addWidget(b_def)
        row.addStretch(1)
        b_ok = QPushButton(tr("Speichern"))
        b_ok.setStyleSheet("QPushButton{background:#1f9d55;color:white;font-weight:600;border-radius:8px;padding:6px 14px;}")
        b_ok.clicked.connect(self._save)
        b_c = QPushButton(tr("Abbrechen"))
        b_c.clicked.connect(self.reject)
        row.addWidget(b_ok)
        row.addWidget(b_c)
        lay.addLayout(row)

    @staticmethod
    def _hint(text):
        lb = QLabel(text)
        lb.setWordWrap(True)
        lb.setStyleSheet("color:#8a93a6; font: 11px 'Segoe UI';")
        return lb

    def _corner_combo(self, cur, with_free=False):
        c = QComboBox()
        c.setStyleSheet(COMBO_CSS)
        items = [("tl", tr("oben links")), ("tr", tr("oben rechts")), ("bl", tr("unten links")), ("br", tr("unten rechts"))]
        if with_free:
            items.append(("free", tr("frei (wo du es hinziehst)")))
        for k, v in items:
            c.addItem(v, k)
        c.setCurrentIndex(max(0, c.findData(cur)))
        return c

    def _tab_general(self):
        """V6.8: Autostart. Wirkt sofort beim Klick (nicht erst mit „Speichern“)."""
        w = QWidget()
        f = QFormLayout(w)
        self.btn_auto = QPushButton()
        self.btn_auto.setCheckable(True)
        self.btn_auto.setMinimumHeight(34)
        self.btn_auto.setToolTip(tr("TimeTaskTweak beim Windows-Start automatisch im Hintergrund (Infobereich) starten."))
        self.btn_auto.clicked.connect(self._toggle_auto)
        f.addRow(self.btn_auto)
        f.addRow(self._hint(tr("Ist der Autostart an, startet TimeTaskTweak beim Anmelden ohne Intro im Hintergrund "
                               "(Symbol im Infobereich, Doppelklick öffnet das Fenster). Die Änderung gilt sofort. "
                               "Keine Administratorrechte nötig.")))
        self._show_auto()
        return w

    def _show_auto(self):
        on = autostart_enabled()
        self.btn_auto.setChecked(on)
        self.btn_auto.setText("🚀 " + (tr("Mit Windows starten: AN") if on else tr("Mit Windows starten: AUS")))
        self.btn_auto.setStyleSheet(
            "QPushButton{background:#1f9d55;color:white;font-weight:600;border-radius:8px;padding:6px 14px;}" if on else
            "QPushButton{background:#b3261e;color:white;font-weight:600;border-radius:8px;padding:6px 14px;}")

    def _toggle_auto(self):
        self.ov.toggle_autostart(self)
        self._show_auto()

    def _tab_ingame(self):
        w = QWidget()
        f = QFormLayout(w)
        self.cb_hide = QCheckBox(tr("Großes Fenster beim Spielstart automatisch ausblenden"))
        self.cb_hide.setChecked(self.d["hide_on_game"])
        f.addRow(self.cb_hide)
        self.cb_mini = QCheckBox(tr("Stattdessen Ingame-Overlay einblenden"))
        self.cb_mini.setChecked(self.d["mini_on"])
        f.addRow(self.cb_mini)
        self.cmb_corner = self._corner_combo(self.d["mini_corner"])
        f.addRow(tr("Ecke:"), self.cmb_corner)
        self.cmb_mode = QComboBox()
        self.cmb_mode.setStyleSheet(COMBO_CSS)
        self.cmb_mode.addItem(tr("Standard (Programm, FPS, Ping, Maus, Tastatur)"), "standard")
        self.cmb_mode.addItem(tr("Erweitert (alle gewählten Werte inkl. Afterburner)"), "extended")
        self.cmb_mode.setCurrentIndex(max(0, self.cmb_mode.findData(self.d["mini_mode"])))
        f.addRow(tr("Umfang:"), self.cmb_mode)
        f.addRow(self._hint(tr("Ein- und ausschalten im Spiel mit dem Hotkey (Standard: Strg+Umschalt+F9). "
                               "Das Overlay ist ein eigenes Fenster über dem Spiel, es greift nicht ins Spiel ein (kein Anti-Cheat-Risiko). "
                               "Es funktioniert bei Fenster- und randlosem Vollbild. Bei exklusivem Vollbild verdeckt das Spiel jedes fremde Fenster – "
                               "dann im Spiel auf „Randloses Fenster“ umstellen. FPS kommen aus RivaTuner (wird mit MSI Afterburner installiert).")))
        return w

    def _tab_design(self):
        w = QWidget()
        f = QFormLayout(w)
        self.cmb_pos = self._corner_combo(self.d["pos"], with_free=True)
        f.addRow(tr("Position (großes Fenster):"), self.cmb_pos)
        self.sp_scale = QSpinBox()
        self.sp_scale.setRange(70, 160)
        self.sp_scale.setSingleStep(10)
        self.sp_scale.setSuffix(" %")
        self.sp_scale.setValue(self.d["scale"])
        f.addRow(tr("Größe:"), self.sp_scale)
        self.sp_alpha = QSpinBox()
        self.sp_alpha.setRange(30, 100)
        self.sp_alpha.setSuffix(" %")
        self.sp_alpha.setValue(round(self.d["alpha"] * 100 / 255))
        f.addRow(tr("Deckkraft Hintergrund:"), self.sp_alpha)
        self.colors = {}
        for key, label in (("accent", tr("Akzentfarbe:")), ("value", tr("Farbe der Werte:")), ("label", tr("Farbe der Beschriftung:"))):
            b = _color_btn(self.d[key])
            b.clicked.connect(lambda _c=False, k=key, btn=b: self._pick(k, btn))
            self.colors[key] = b
            f.addRow(label, b)
        f.addRow(QLabel(tr("Angezeigte Werte:")))
        self.rows = {}
        names = [("mouse", tr("Maus")), ("key", tr("Tastatur")), ("gpu", "GPU"), ("fps", tr("FPS und 1%-Lows")),
                 ("temp", tr("Temperatur")), ("ab", "MSI Afterburner"), ("net", tr("Internet / Ping"))]
        grid = QGridLayout()
        for i, (k, n) in enumerate(names):
            cb = QCheckBox(n)
            cb.setChecked(self.d["rows"].get(k, True))
            self.rows[k] = cb
            grid.addWidget(cb, i // 2, i % 2)
        f.addRow(grid)
        return w

    def _pick(self, key, btn):
        c = QColorDialog.getColor(QColor(btn.property("color")), self, tr("Farbe wählen"))
        if c.isValid():
            btn.setProperty("color", c.name())
            btn.setStyleSheet("background:%s; border:1px solid rgba(255,255,255,0.3); border-radius:6px; min-height:22px;" % c.name())

    def _tab_hotkeys(self):
        w = QWidget()
        f = QFormLayout(w)
        f.addRow(self._hint(tr("Klick ins Feld und drück die Tastenkombination. Leer lassen = kein Hotkey. "
                               "Die Hotkeys funktionieren auch im Spiel.")))
        self.hk_edits = {}
        for action, label in (("overlay", tr("Großes Fenster ein/aus:")), ("ingame", tr("Ingame-Overlay ein/aus:")),
                              ("gameboost", tr("Spielmodus ein/aus:"))):
            e = QKeySequenceEdit(QKeySequence(self.hk.get(action, "")))
            self.hk_edits[action] = e
            f.addRow(label, e)
        self.hk_targets = {}
        profs = [("", tr("– kein Profil –"))]
        for gid, g in SL_GAMES.items():
            for p in sl_profiles(gid):
                profs.append(("%s|%s" % (gid, p), "%s – %s" % (g["name"], p)))
        for i in (1, 2, 3):
            act = "profile%d" % i
            h = QHBoxLayout()
            c = QComboBox()
            c.setStyleSheet(COMBO_CSS)
            for data, text in profs:
                c.addItem(text, data)
            c.setCurrentIndex(max(0, c.findData(self.hk.get(act + "_target", ""))))
            e = QKeySequenceEdit(QKeySequence(self.hk.get(act, "")))
            self.hk_edits[act] = e
            self.hk_targets[act] = c
            h.addWidget(c, 2)
            h.addWidget(e, 1)
            f.addRow(tr("Setting-Locker-Profil %d:") % i, h)
        f.addRow(self._hint(tr("Ein Profil kann nur angewendet werden, solange das Spiel geschlossen ist (sonst überschreibt es das Spiel).")))
        return w

    def _tab_warn(self):
        w = QWidget()
        f = QFormLayout(w)
        lim = temp_limits()
        self.cb_temp = QCheckBox(tr("Bei zu hoher Temperatur warnen (Overlay wird rot + Hinweis)"))
        self.cb_temp.setChecked(lim["on"])
        f.addRow(self.cb_temp)
        self.sp_gpu = QSpinBox()
        self.sp_gpu.setRange(50, 110)
        self.sp_gpu.setSuffix(" °C")
        self.sp_gpu.setValue(int(lim["gpu"]))
        f.addRow(tr("GPU-Grenze:"), self.sp_gpu)
        self.sp_cpu = QSpinBox()
        self.sp_cpu.setRange(50, 110)
        self.sp_cpu.setSuffix(" °C")
        self.sp_cpu.setValue(int(lim["cpu"]))
        f.addRow(tr("CPU-Grenze:"), self.sp_cpu)
        self.cb_drop = QCheckBox(tr("Bei FPS-Einbrüchen warnen (unter 60 % des Durchschnitts)"))
        self.cb_drop.setChecked(_ttt_get("FpsWarn", "1") == "1")
        f.addRow(self.cb_drop)
        f.addRow(self._hint(tr("Temperaturen kommen aus MSI Afterburner. Ohne Afterburner wird bei NVIDIA-Karten die GPU-Temperatur über den Treiber gelesen.")))
        return w

    def _defaults(self):
        d = json.loads(json.dumps(DESIGN_DEFAULT))
        self.cmb_pos.setCurrentIndex(self.cmb_pos.findData(d["pos"]))
        self.sp_scale.setValue(d["scale"])
        self.sp_alpha.setValue(round(d["alpha"] * 100 / 255))
        for k, b in self.colors.items():
            b.setProperty("color", d[k])
            b.setStyleSheet("background:%s; border:1px solid rgba(255,255,255,0.3); border-radius:6px; min-height:22px;" % d[k])
        for k, cb in self.rows.items():
            cb.setChecked(True)

    def _save(self):
        d = self.d
        d["hide_on_game"] = self.cb_hide.isChecked()
        d["mini_on"] = self.cb_mini.isChecked()
        d["mini_corner"] = self.cmb_corner.currentData()
        d["mini_mode"] = self.cmb_mode.currentData()
        d["pos"] = self.cmb_pos.currentData()
        d["scale"] = self.sp_scale.value()
        d["alpha"] = round(self.sp_alpha.value() * 255 / 100)
        for k, b in self.colors.items():
            d[k] = b.property("color")
        d["rows"] = {k: cb.isChecked() for k, cb in self.rows.items()}
        design_save(d)
        for act, e in self.hk_edits.items():
            self.hk[act] = e.keySequence().toString(QKeySequence.PortableText).split(",")[0].strip()
        for act, c in self.hk_targets.items():
            self.hk[act + "_target"] = c.currentData() or ""
        hk_save(self.hk)
        _ttt_set("TempWarn", "1" if self.cb_temp.isChecked() else "0")
        _ttt_set("TempGpu", self.sp_gpu.value())
        _ttt_set("TempCpu", self.sp_cpu.value())
        _ttt_set("FpsWarn", "1" if self.cb_drop.isChecked() else "0")
        self.ov.apply_design(reposition=True)
        self.ov.restart_hotkeys()
        self.accept()


class NetCheckDialog(QDialog):
    """Netzwerk-Check: Ping, Paketverlust und Jitter zu Rechenzentren, auf denen Spiele laufen."""

    def __init__(self, overlay):
        super().__init__(overlay)
        self.setWindowTitle(tr("Netzwerk-Check") + " – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS + "QTableWidget{background:rgba(0,0,0,0.3);color:#e8ecf4;border:none;gridline-color:rgba(255,255,255,0.08);font:12px 'Segoe UI';}"
                           "QHeaderView::section{background:#1b2130;color:#8a93a6;border:none;padding:4px;}"
                           "QLineEdit{background:rgba(0,0,0,0.35);color:#e8ecf4;border:1px solid rgba(255,255,255,0.15);border-radius:6px;padding:4px;}")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumSize(700, 460)
        self.bridge = NetBridge()
        self.bridge.row.connect(self._row_done)
        self.bridge.done.connect(self._all_done)
        self._stop = threading.Event()
        lay = QVBoxLayout(self)
        h = QLabel("🌐 " + tr("Netzwerk-Check"))
        h.setStyleSheet("font: 600 16px 'Segoe UI';")
        lay.addWidget(h)
        lay.addWidget(SettingsDialog._hint(tr(
            "Misst je Ziel 20× Ping, Paketverlust und Jitter. Fortnite, VALORANT, Apex und viele andere Spiele laufen in diesen "
            "AWS-Rechenzentren. Die Spielserver selbst antworten nicht auf Ping, darum ist das ein guter Näherungswert. "
            "Wenn ICMP blockiert ist, wird der Verbindungsaufbau (TCP) gemessen – der ist etwas höher.")))
        self.tbl = QTableWidget(0, 7)
        self.tbl.setHorizontalHeaderLabels([tr("Ziel"), "Ø Ping", "Min", "Max", "Jitter", tr("Verlust"), tr("Bewertung")])
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.horizontalHeader().setStretchLastSection(True)
        self.tbl.setColumnWidth(0, 160)
        for c in range(1, 6):
            self.tbl.setColumnWidth(c, 72)
        self.setMinimumWidth(820)
        self.tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        lay.addWidget(self.tbl, 1)
        crow = QHBoxLayout()
        self.ed = QLineEdit(_ttt_get("NetTargets", "").replace("|", ", "))
        self.ed.setPlaceholderText(tr("Eigene Ziele, mit Komma getrennt (z. B. Server-IP aus dem Spiel)"))
        crow.addWidget(self.ed, 1)
        lay.addLayout(crow)
        row = QHBoxLayout()
        self.btn = QPushButton(tr("Test starten"))
        self.btn.clicked.connect(self.start)
        row.addWidget(self.btn)
        self.lbl = QLabel()
        self.lbl.setStyleSheet("color:#8a93a6;")
        row.addWidget(self.lbl, 1)
        bc = QPushButton(tr("Schließen"))
        bc.clicked.connect(self.reject)
        row.addWidget(bc)
        lay.addLayout(row)

    def start(self):
        custom = [x.strip() for x in self.ed.text().replace(";", ",").split(",") if x.strip()]
        _ttt_set("NetTargets", "|".join(custom))
        targets = [(n, h) for n, h in NET_TARGETS] + [(c, c) for c in custom]
        self.tbl.setRowCount(len(targets))
        for i, (n, _h) in enumerate(targets):
            self.tbl.setItem(i, 0, QTableWidgetItem(n))
            for c in range(1, 7):
                self.tbl.setItem(i, c, QTableWidgetItem("…" if c == 1 else ""))
        self.btn.setEnabled(False)
        self.lbl.setText(tr("Läuft … (ca. %d s)") % (len(targets) * 5))
        self._stop.clear()

        def work():
            try:
                icmp = _Icmp()
            except Exception:
                icmp = None
            for i, (_n, host) in enumerate(targets):
                if self._stop.is_set():
                    break
                self.bridge.row.emit(i, net_check_target(host, 20, icmp, self._stop))
            self.bridge.done.emit()
        threading.Thread(target=work, daemon=True).start()

    def _row_done(self, i, d):
        def it(c, text, color=None):
            item = QTableWidgetItem(text)
            if color:
                item.setForeground(QColor(color))
            self.tbl.setItem(i, c, item)
        color, verdict = net_rating(d)
        if "avg" in d:
            it(1, "%.0f ms" % d["avg"] + (" (TCP)" if d["method"] == "TCP" else ""))
            it(2, "%.0f" % d["min"])
            it(3, "%.0f" % d["max"])
            it(4, "%.1f ms" % d["jitter"])
        else:
            it(1, d.get("error") or "–")
        it(5, "%d %%" % round(d.get("loss", 100)))
        it(6, verdict, color)

    def _all_done(self):
        self.btn.setEnabled(True)
        self.lbl.setText(tr("Fertig. Grün = gut, Gelb = ok, Rot = schlecht. Wähle im Spiel die Region mit dem niedrigsten Ping."))

    def reject(self):
        self._stop.set()
        super().reject()


class NetBridge(QObject):
    row = Signal(int, dict)
    done = Signal()


class SensDialog(QDialog):
    """Sensitivity zwischen Spielen umrechnen (gleiches Gefühl = gleiche cm pro 360°)."""

    def __init__(self, overlay):
        super().__init__(overlay)
        self.setWindowTitle(tr("Sensitivity-Umrechner") + " – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS + "QDoubleSpinBox,QSpinBox{background:rgba(0,0,0,0.35);color:#e8ecf4;border:1px solid rgba(255,255,255,0.15);border-radius:6px;padding:4px;font:13px 'Segoe UI';}" + SPIN_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumWidth(480)
        lay = QVBoxLayout(self)
        h = QLabel("🎯 " + tr("Sensitivity-Umrechner"))
        h.setStyleSheet("font: 600 16px 'Segoe UI';")
        lay.addWidget(h)
        f = QFormLayout()
        self.src = QComboBox()
        self.src.setStyleSheet(COMBO_CSS)
        for g, n, _y in SENS_GAMES:
            self.src.addItem(tr(n), g)
        self.sens = QDoubleSpinBox()
        self.sens.setDecimals(3)
        self.sens.setRange(0.001, 1000)
        self.sens.setValue(1.0)
        self.dpi = QSpinBox()
        self.dpi.setRange(100, 32000)
        self.dpi.setSingleStep(100)
        self.dpi.setValue(int(_ttt_get("SensDpi", "800") or 800))
        f.addRow(tr("Von Spiel:"), self.src)
        f.addRow(tr("Deine Sensitivity:"), self.sens)
        f.addRow("DPI:", self.dpi)
        lay.addLayout(f)
        self.out = QLabel()
        self.out.setTextFormat(Qt.RichText)
        self.out.setStyleSheet("font: 13px 'Segoe UI';")
        lay.addWidget(self.out)
        lay.addWidget(SettingsDialog._hint(tr("Umgerechnet wird die Hüftfeuer-Empfindlichkeit (ohne Zielen/Scope), bei gleicher DPI. "
                                              "Fortnite: Wert des Sensitivity-Sliders in %. Rainbow Six Siege: mit Standard-Multiplikator 0,02.")))
        for wdg in (self.src,):
            wdg.currentIndexChanged.connect(self._calc)
        self.sens.valueChanged.connect(self._calc)
        self.dpi.valueChanged.connect(self._calc)
        bc = QPushButton(tr("Schließen"))
        bc.clicked.connect(self.accept)
        r = QHBoxLayout()
        r.addStretch(1)
        r.addWidget(bc)
        lay.addLayout(r)
        self._calc()

    def _calc(self):
        g = self.src.currentData()
        s = self.sens.value()
        dpi = self.dpi.value()
        _ttt_set("SensDpi", dpi)
        cm = cm_per_360(g, s, dpi)
        rows = ["<tr><td style='color:#8a93a6; padding-right:14px'>%s</td><td><b>%s</b></td></tr>" %
                (tr("cm pro 360°:"), "%.1f cm" % cm if cm else "–")]
        for gid, n, _y in SENS_GAMES:
            if gid == g:
                continue
            v = sens_convert(g, s, gid)
            rows.append("<tr><td style='color:#8a93a6; padding-right:14px'>%s</td><td style='color:#7fb2ff'><b>%s</b></td></tr>"
                        % (html.escape(tr(n)), ("%.3f" % v).rstrip("0").rstrip(".")))
        self.out.setText("<table cellspacing='4'>%s</table>" % "".join(rows))


class ShareCodeDialog(QDialog):
    """Profil-Code anzeigen oder einfügen."""

    def __init__(self, parent, code=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Profil-Code") + " – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumSize(520, 320)
        lay = QVBoxLayout(self)
        lay.addWidget(SettingsDialog._hint(
            tr("Dieser Code enthält das komplette Profil. Er ist in die Zwischenablage kopiert – einfach in Discord, WhatsApp usw. einfügen. "
               "Dein Freund fügt ihn im Setting Locker über „Code einfügen“ ein.") if code else
            tr("Füge hier den Code ein, den du bekommen hast (er beginnt mit TTT1:).")))
        self.ed = QPlainTextEdit()
        if code:
            self.ed.setPlainText(code)
            self.ed.setReadOnly(True)
        else:
            self.ed.setPlainText(QGuiApplication.clipboard().text() if QGuiApplication.clipboard().text().strip().startswith(SHARE_PREFIX) else "")
        lay.addWidget(self.ed, 1)
        r = QHBoxLayout()
        r.addStretch(1)
        if not code:
            b = QPushButton(tr("Importieren"))
            b.clicked.connect(self.accept)
            r.addWidget(b)
        bc = QPushButton(tr("Schließen") if code else tr("Abbrechen"))
        bc.clicked.connect(self.reject)
        r.addWidget(bc)
        lay.addLayout(r)

    def text(self):
        return self.ed.toPlainText()


class SetupBridge(QObject):
    progress = Signal(int, str)
    done = Signal(bool, str)


class SetupToolsDialog(QDialog):
    """Geführte Einrichtung von MSI Afterburner + RivaTuner (läuft mit Adminrechten, z. B. direkt nach der Installation).
    Fehlt etwas: offizielle MSI-Seite öffnen, Schritte anzeigen und warten, bis die Installation erkannt wird.
    Danach automatisch: Start-Aufgaben ohne Windows-Abfrage, Afterburner-Werte im Overlay an."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("TimeTaskTweak – MSI Afterburner + RivaTuner")
        self.setStyleSheet(DLG_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumWidth(540)
        lay = QVBoxLayout(self)
        h = QLabel(tr("MSI Afterburner + RivaTuner einrichten"))
        h.setStyleSheet("font: 600 15px 'Segoe UI';")
        lay.addWidget(h)
        info = QLabel(tr("TimeTaskTweak braucht MSI Afterburner und RivaTuner für FPS, 1%-Lows, Temperaturen und GPU-Werte. "
                         "Beide sind kostenlos und kommen direkt von MSI."))
        info.setWordWrap(True)
        info.setStyleSheet("color:#8a93a6; font: 12px 'Segoe UI';")
        lay.addWidget(info)
        self.steps = QLabel()
        self.steps.setTextFormat(Qt.RichText)
        self.steps.setWordWrap(True)
        self.steps.setStyleSheet("font: 13px 'Segoe UI';")
        lay.addWidget(self.steps)
        self.lbl = QLabel()
        self.lbl.setWordWrap(True)
        self.lbl.setStyleSheet("font: 12px 'Segoe UI';")
        lay.addWidget(self.lbl)
        row = QHBoxLayout()
        self.btn_page = QPushButton(tr("Offizielle MSI-Seite öffnen"))
        self.btn_page.clicked.connect(lambda: os.startfile(AB_PAGE))
        row.addWidget(self.btn_page)
        self.btn_force = QPushButton(tr("Ohne RivaTuner fertigstellen"))
        self.btn_force.setVisible(False)
        self.btn_force.clicked.connect(self._finish)
        row.addWidget(self.btn_force)
        row.addStretch(1)
        self.btn_close = QPushButton(tr("Abbrechen"))
        self.btn_close.clicked.connect(self.reject)
        row.addWidget(self.btn_close)
        lay.addLayout(row)
        self.br = SetupBridge()
        self.br.done.connect(self._done)
        self._ab_seen = None
        self._finished = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        QTimer.singleShot(100, self._begin)

    def _set_steps(self, ab, rtss, done=False):
        ok, todo = "<span style='color:#2ecc71'>✔</span>", "<span style='color:#f5a524'>●</span>"
        items = [
            (ab, tr("Auf der MSI-Seite „Download Afterburner“ klicken und die ZIP-Datei speichern.")),
            (ab, tr("ZIP öffnen und <b>MSIAfterburnerSetup.exe</b> starten, Windows-Abfrage mit „Ja“ bestätigen.")),
            (ab and rtss, tr("Im Setup immer „Weiter“ klicken. <b>Wichtig: „RivaTuner Statistics Server“ angehakt lassen</b> – "
                             "danach startet das RivaTuner-Setup, auch dort „Weiter“.")),
            (done, tr("Fertig – TimeTaskTweak erkennt die Installation von selbst und richtet den automatischen Start ein.")),
        ]
        self.steps.setText("<br>".join("%s&nbsp; %d. %s" % (ok if d else todo, i + 1, t) for i, (d, t) in enumerate(items)))
        QTimer.singleShot(0, self.adjustSize)

    def _begin(self):
        st = tools_state()
        if st["ab"] and st["rtss"]:
            self._finish()
            return
        self._set_steps(bool(st["ab"]), bool(st["rtss"]))
        self.lbl.setText(tr("Warte auf die Installation …"))
        self.lbl.setStyleSheet("color:#8a93a6;")
        if not st["ab"]:
            try:
                os.startfile(AB_PAGE)
            except Exception:
                pass
        self.timer.start(2000)

    def _poll(self):
        ab, rtss = bool(find_afterburner()), bool(find_rtss())
        self._set_steps(ab, rtss)
        if ab and rtss:
            QTimer.singleShot(3000, self._finish)      # Setup kurz fertig laufen lassen
            self.timer.stop()
            return
        if ab and not rtss:
            if self._ab_seen is None:
                self._ab_seen = time.time()
            elif time.time() - self._ab_seen > 30:
                self.lbl.setText(tr("Afterburner ist installiert, RivaTuner fehlt noch. Falls du es im Setup abgewählt hast: "
                                    "Afterburner-Setup noch einmal starten und „RivaTuner Statistics Server“ anhaken."))
                self.lbl.setStyleSheet("color:#f5a524;")
                self.btn_force.setVisible(True)

    def _finish(self):
        if self._finished:
            return
        self._finished = True
        self.timer.stop()
        self.btn_force.setVisible(False)
        self.lbl.setText(tr("Richte automatischen Start ein …"))

        def work():
            try:
                made = setup_tools()
                st = tools_state()
                msg = tr("Fertig! MSI Afterburner: %s · RivaTuner: %s.") % (
                    tr("installiert") if st["ab"] else tr("fehlt"), tr("installiert") if st["rtss"] else tr("fehlt"))
                if st["ab"] and st["rtss"]:
                    msg += " " + tr("Beide starten ab jetzt automatisch mit TimeTaskTweak.")
                elif st["ab"]:
                    msg += " " + tr("Afterburner startet ab jetzt automatisch mit TimeTaskTweak. Ohne RivaTuner gibt es keine FPS-Werte.")
                if len(made) < (1 if not st["rtss"] else 2):
                    msg += " " + tr("Hinweis: Der automatische Start ohne Windows-Abfrage konnte nicht vollständig eingerichtet werden.")
                self.br.done.emit(bool(st["ab"]), msg)
            except Exception as e:
                self.br.done.emit(False, str(e))
        threading.Thread(target=work, daemon=True).start()

    def _done(self, ok, msg):
        self._set_steps(True, bool(find_rtss()), done=ok) if ok else None
        self.lbl.setText(msg)
        QTimer.singleShot(0, self.adjustSize)
        self.lbl.setStyleSheet("color:%s;" % ("#2ecc71" if ok else "#f5a524"))
        self.btn_page.setVisible(not ok)
        self.btn_close.setText(tr("Schließen"))
        self.btn_close.clicked.disconnect()
        self.btn_close.clicked.connect(self.accept)


class SettingLockerDialog(QDialog):
    """Setting Locker: Einstellungen pro Spiel als Profile speichern und schnell wechseln."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Setting Locker – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS + """
QListWidget { background: rgba(0,0,0,0.35); color: #dfe5f2; border: 1px solid rgba(255,255,255,0.12);
              border-radius: 8px; font: 13px 'Segoe UI'; padding: 4px; }
QListWidget::item:selected { background: #2b5fb8; border-radius: 4px; }
QLineEdit { background: rgba(0,0,0,0.35); color: #dfe5f2; border: 1px solid rgba(255,255,255,0.12);
            border-radius: 6px; font: 12px 'Segoe UI'; padding: 5px; }
""")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumSize(820, 540)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        head = QLabel("🔒 Setting Locker")
        head.setStyleSheet("font: 600 16px 'Segoe UI';")
        lay.addWidget(head)
        sub = QLabel(tr("Grafik-Einstellungen und Tastenbelegung als Profil speichern und mit einem Klick wechseln."))
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#8a93a6; font: 12px 'Segoe UI';")
        lay.addWidget(sub)

        r = QHBoxLayout()
        r.addWidget(QLabel(tr("Spiel:")))
        self.cmb_game = QComboBox()
        self.cmb_game.setStyleSheet(COMBO_CSS)
        found = sl_installed()
        for gid, g in SL_GAMES.items():
            mark = "  ✓" if gid in found else "  –  " + tr("nicht gefunden")
            self.cmb_game.addItem(g["name"] + mark, gid)
        if found:
            self.cmb_game.setCurrentIndex(list(SL_GAMES).index(found[0]))
        self.cmb_game.currentIndexChanged.connect(self._reload)
        r.addWidget(self.cmb_game, 1)
        lay.addLayout(r)

        self.lbl_state = QLabel()
        self.lbl_state.setWordWrap(True)
        self.lbl_state.setStyleSheet("color:#8a93a6; font: 11px 'Segoe UI';")
        lay.addWidget(self.lbl_state)

        mid = QHBoxLayout()
        lcol = QVBoxLayout()
        lcol.addWidget(QLabel(tr("Profile:")))
        self.lst = QListWidget()
        self.lst.itemDoubleClicked.connect(lambda _i: self._apply())
        self.lst.currentItemChanged.connect(lambda *_a: self._show_details())
        lcol.addWidget(self.lst, 1)
        mid.addLayout(lcol, 2)
        rcol = QVBoxLayout()
        drow = QHBoxLayout()
        self.lbl_det = QLabel()
        drow.addWidget(self.lbl_det, 1)
        b_cur = QPushButton(tr("Aktuelle anzeigen"))
        b_cur.clicked.connect(lambda: (self.lst.setCurrentItem(None), self._show_details()))
        drow.addWidget(b_cur)
        rcol.addLayout(drow)
        self.txt_det = QPlainTextEdit()
        self.txt_det.setReadOnly(True)
        self.txt_det.setStyleSheet("font: 12px 'Consolas';")
        rcol.addWidget(self.txt_det, 1)
        mid.addLayout(rcol, 3)
        lay.addLayout(mid, 1)

        brow = QHBoxLayout()
        self.btn_apply = QPushButton(tr("Anwenden"))
        self.btn_apply.setStyleSheet("QPushButton{background:#1f9d55;color:white;font-weight:600;"
                                     "border:none;border-radius:8px;padding:7px 16px;}"
                                     "QPushButton:disabled{background:#2c3a33;color:#9aa8a0;}")
        self.btn_apply.clicked.connect(self._apply)
        brow.addWidget(self.btn_apply)
        b_del = QPushButton(tr("Löschen"))
        b_del.clicked.connect(self._delete)
        brow.addWidget(b_del)
        brow.addStretch(1)
        b_exp = QPushButton(tr("Exportieren …"))
        b_exp.setToolTip(tr("Ausgewähltes Profil als Datei speichern, z. B. um es mit Freunden zu teilen."))
        b_exp.clicked.connect(self._export)
        brow.addWidget(b_exp)
        b_imp = QPushButton(tr("Importieren …"))
        b_imp.setToolTip(tr("Profil-Datei (*.tttprofile) von einem Freund laden."))
        b_imp.clicked.connect(self._import)
        brow.addWidget(b_imp)
        b_open = QPushButton(tr("Ordner öffnen"))
        b_open.clicked.connect(self._open_dir)
        brow.addWidget(b_open)
        lay.addLayout(brow)
        crow = QHBoxLayout()
        crow.addStretch(1)
        b_code = QPushButton("🔗 " + tr("Als Code teilen"))
        b_code.setToolTip(tr("Profil als Text-Code in die Zwischenablage kopieren (zum Einfügen in Discord, WhatsApp …)."))
        b_code.clicked.connect(self._share_code)
        crow.addWidget(b_code)
        b_paste = QPushButton("📋 " + tr("Code einfügen"))
        b_paste.setToolTip(tr("Profil aus einem Code laden, den dir ein Freund geschickt hat."))
        b_paste.clicked.connect(self._paste_code)
        crow.addWidget(b_paste)
        lay.addLayout(crow)

        srow = QHBoxLayout()
        self.ed_name = QLineEdit()
        self.ed_name.setPlaceholderText(tr("Profilname, z. B. Turnier oder Max FPS"))
        srow.addWidget(self.ed_name, 1)
        b_save = QPushButton(tr("Aktuelle Einstellungen speichern"))
        b_save.clicked.connect(self._save)
        srow.addWidget(b_save)
        lay.addLayout(srow)

        lrow = QHBoxLayout()
        self.cb_lock = QCheckBox(tr("Fortnite-Einstellungen nach dem Anwenden sperren (schreibgeschützt, Experiment)"))
        self.cb_lock.setStyleSheet("QCheckBox { color: #f5a524; font: 12px 'Segoe UI'; }")
        self.cb_lock.setToolTip(tr("Setzt ClientSettings.Sav (Maus/Tasten) und GameUserSettings.ini (Grafik) schreibgeschützt, damit Fortnite sie beim Start nicht mit den Werten aus dem Epic-Konto überschreibt.\n"
                                   "Solange gesperrt, speichert Fortnite Änderungen im Spiel nicht dauerhaft. Mit „Sperre aufheben“ jederzeit rückgängig."))
        lrow.addWidget(self.cb_lock, 1)
        self.btn_unlock = QPushButton(tr("Sperre aufheben"))
        self.btn_unlock.clicked.connect(self._unlock)
        lrow.addWidget(self.btn_unlock)
        lay.addLayout(lrow)

        self.lbl_msg = QLabel()
        self.lbl_msg.setWordWrap(True)
        self.lbl_msg.setStyleSheet("font: 12px 'Segoe UI';")
        lay.addWidget(self.lbl_msg)

        bc = QPushButton(tr("Schließen"))
        bc.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(bc)
        lay.addLayout(row)
        self._reload()

    def _gid(self):
        return self.cmb_game.currentData()

    def _msg(self, text, ok=True):
        self.lbl_msg.setStyleSheet("font: 12px 'Segoe UI'; color:%s;" % ("#2ecc71" if ok else "#e5484d"))
        self.lbl_msg.setText(text)

    def _reload(self):
        gid = self._gid()
        found = sl_found(gid)
        state = tr("Einstellungen gefunden ✓") if found else tr("Keine Einstellungsdateien gefunden – Spiel installiert und einmal gestartet?")
        is_fn = gid == "fortnite"
        self.cb_lock.setVisible(is_fn)
        self.btn_unlock.setVisible(is_fn)
        if is_fn:
            lk = fn_lock_state()
            self.btn_unlock.setEnabled(bool(lk))
            self.cb_lock.setChecked(bool(lk))
            if lk:
                state += "  ·  🔒 " + tr("Fortnite-Einstellungen sind gesperrt")
                if fn_newer_tmp():
                    state += "\n⚠ " + tr("Fortnite konnte neuere Einstellungen wegen der Sperre nicht speichern. "
                                          "„Aktuelle Einstellungen speichern“ übernimmt automatisch diesen neuesten Stand.")
        self.lbl_state.setText(state + "\n" + tr(SL_GAMES[gid]["note"]))
        self.lst.clear()
        for n in sl_profiles(gid):
            label = tr("↺ Stand vor dem letzten Anwenden") if n == SL_AUTO else n
            it = QListWidgetItem(label)
            it.setData(Qt.UserRole, n)
            self.lst.addItem(it)
        self.lbl_msg.clear()
        self._show_details()

    def _show_details(self):
        """Rechts: automatisch ausgelesene Werte – aktuell im Spiel oder im ausgewählten Profil."""
        gid = self._gid()
        name = self._selected()
        if name:
            base = os.path.join(SL_DIR, gid, name)
            self.lbl_det.setText(tr("Im Profil gespeichert:"))
        else:
            base = None
            self.lbl_det.setText(tr("Aktuelle Einstellungen (automatisch ausgelesen):"))
        try:
            groups = sl_detect(gid, base)
        except Exception as e:
            groups = [("Fehler", [("", str(e))])]
        lines = []
        for title, items in groups:
            lines.append("■ " + tr(title))
            for k, v in items:
                lines.append("   %-24s %s" % (tr(k), v))
            lines.append("")
        self.txt_det.setPlainText("\n".join(lines).strip())

    def _selected(self):
        it = self.lst.currentItem()
        return it.data(Qt.UserRole) if it else None

    def _save(self):
        name = self.ed_name.text().strip()
        try:
            n = sl_save(self._gid(), name)
        except Exception as e:
            self._msg(str(e), False)
            return
        self.ed_name.clear()
        self._reload()
        self._msg(tr("Profil „%s“ gespeichert (%d Dateien).") % (_safe_name(name), n))

    def _apply(self):
        name = self._selected()
        if not name:
            self._msg(tr("Bitte ein Profil auswählen."), False)
            return
        want_lock = self.cb_lock.isChecked()
        try:
            n = sl_apply(self._gid(), name, lock=want_lock if self._gid() == "fortnite" else None)
        except Exception as e:
            self._msg(str(e), False)
            return
        self._reload()
        extra = ""
        if self._gid() == "fortnite" and want_lock:
            extra = "\n" + tr("Fortnite-Einstellungen wurden gesperrt (Experiment). Starte jetzt Fortnite und prüfe Grafik, Maus und Tasten.")
        elif self._gid() == "fortnite":
            extra = "\n" + tr("Hinweis: Ohne Sperre übernimmt Fortnite beim Login Maus, Tasten und einen Teil der Grafik aus deinem Epic-Konto.")
        elif self._gid() == "valorant":
            extra = "\n" + tr("Hinweis: Die Tastenbelegung übernimmt VALORANT aus deinem Riot-Konto.")
        self._msg(tr("Profil angewendet (%d Dateien). Starte jetzt das Spiel.") % n + extra)

    def _unlock(self):
        try:
            fn_set_lock(False)
        except OSError as e:
            self._msg(str(e), False)
            return
        self._reload()
        self._msg(tr("Sperre aufgehoben – Fortnite kann die Datei wieder speichern."))

    def _delete(self):
        name = self._selected()
        if not name:
            self._msg(tr("Bitte ein Profil auswählen."), False)
            return
        sl_delete(self._gid(), name)
        self._reload()
        self._msg(tr("Profil gelöscht."))

    def _export(self):
        name = self._selected()
        if not name:
            self._msg(tr("Bitte ein Profil auswählen."), False)
            return
        gname = SL_GAMES[self._gid()]["name"]
        p, _ = QFileDialog.getSaveFileName(self, tr("Exportieren …"),
                                           os.path.join(_documents_dir(), _safe_name("%s - %s" % (gname, name)) + ".tttprofile"),
                                           "TimeTaskTweak-Profil (*.tttprofile)")
        if not p:
            return
        try:
            sl_export(self._gid(), name, p)
        except Exception as e:
            self._msg(str(e), False)
            return
        self._msg(tr("Profil exportiert: %s") % p)

    def _import(self):
        p, _ = QFileDialog.getOpenFileName(self, tr("Importieren …"), _documents_dir(),
                                           "TimeTaskTweak-Profil (*.tttprofile);;*.*")
        if not p:
            return
        try:
            gid, name = sl_import(p)
        except Exception as e:
            self._msg(str(e), False)
            return
        self.cmb_game.setCurrentIndex(list(SL_GAMES).index(gid))
        self._reload()
        self._msg(tr("Profil „%s“ importiert.") % name)

    def _share_code(self):
        name = self._selected()
        if not name:
            self._msg(tr("Bitte ein Profil auswählen."), False)
            return
        try:
            code = sl_share_code(self._gid(), name)
        except Exception as e:
            self._msg(str(e), False)
            return
        QGuiApplication.clipboard().setText(code)
        self._msg(tr("Code kopiert (%d Zeichen).") % len(code))
        ShareCodeDialog(self, code).exec()

    def _paste_code(self):
        dlg = ShareCodeDialog(self)
        if not dlg.exec():
            return
        try:
            gid, name = sl_import_code(dlg.text())
        except Exception as e:
            self._msg(str(e), False)
            return
        self.cmb_game.setCurrentIndex(list(SL_GAMES).index(gid))
        self._reload()
        self._msg(tr("Profil „%s“ importiert.") % name)

    def _open_dir(self):
        d = os.path.join(SL_DIR, self._gid())
        os.makedirs(d, exist_ok=True)
        os.startfile(d)


class AfterburnerDialog(QDialog):
    """Unter-Interface für MSI Afterburner: Einstellungen, die bei jedem Start angewendet werden."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MSI Afterburner – TimeTaskTweak")
        self.setStyleSheet(DLG_CSS + """
QCheckBox { color: #e8ecf4; font: 13px 'Segoe UI'; spacing: 8px; }
QLineEdit { background: rgba(0,0,0,0.35); color: #dfe5f2; border: 1px solid rgba(255,255,255,0.12);
            border-radius: 6px; font: 12px 'Segoe UI'; padding: 5px; }
""")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumWidth(460)
        s = ab_settings()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        head = QLabel("MSI Afterburner")
        head.setStyleSheet("font: 600 16px 'Segoe UI';")
        lay.addWidget(head)
        sub = QLabel(tr("Diese Einstellungen werden bei jedem Start von TimeTaskTweak angewendet."))
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#8a93a6; font: 12px 'Segoe UI';")
        lay.addWidget(sub)

        # Pfad
        lay.addWidget(QLabel(tr("Afterburner-Programm:")))
        prow = QHBoxLayout()
        self.ed_path = QLineEdit(s["path"])
        self.ed_path.setPlaceholderText(tr("nicht gefunden – bitte auswählen"))
        prow.addWidget(self.ed_path, 1)
        b = QPushButton(tr("Durchsuchen …"))
        b.clicked.connect(self._browse)
        prow.addWidget(b)
        lay.addLayout(prow)

        # Optionen
        self.cb_show = QCheckBox(tr("Afterburner-Werte im Overlay anzeigen"))
        self.cb_show.setChecked(show_afterburner())
        lay.addWidget(self.cb_show)
        b_setup = QPushButton("⬇ " + tr("Afterburner + RivaTuner einrichten"))
        b_setup.setToolTip(tr("Führt durch die Installation von der offiziellen MSI-Seite (falls nötig) und richtet den Start ohne Windows-Abfrage ein."))
        b_setup.clicked.connect(relaunch_setup_tools)
        lay.addWidget(b_setup)
        self.cb_auto = QCheckBox(tr("Afterburner und RivaTuner mit TimeTaskTweak starten"))
        self.cb_auto.setChecked(s["autostart"])
        lay.addWidget(self.cb_auto)
        r = QHBoxLayout()
        r.addWidget(QLabel(tr("Profil beim Start anwenden:")))
        self.cmb_prof = QComboBox()
        self.cmb_prof.setStyleSheet(COMBO_CSS)
        self.cmb_prof.addItem(tr("keins"), 0)
        for i in range(1, 6):
            self.cmb_prof.addItem(tr("Profil %d") % i, i)
        self.cmb_prof.setCurrentIndex(s["profile"])
        r.addWidget(self.cmb_prof, 1)
        lay.addLayout(r)

        hint = QLabel(tr("Takt, Power-Limit und Lüfterkurve stellst du in Afterburner ein und speicherst sie dort "
                         "als Profil 1–5. TimeTaskTweak lädt dieses Profil dann bei jedem Start.\n"
                         "Nach „einrichten“ starten Afterburner und RivaTuner ohne Windows-Abfrage. "
                         "Nur das Laden eines Profils fragt Windows weiterhin nach (Afterburner braucht Adminrechte)."))
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#6b7385; font: 11px 'Segoe UI';")
        lay.addWidget(hint)

        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet("color:#8a93a6; font: 11px 'Segoe UI';")
        lay.addWidget(self.lbl_status)
        self._update_status()

        row = QHBoxLayout()
        bt = QPushButton(tr("Jetzt anwenden"))
        bt.clicked.connect(self._apply_now)
        row.addWidget(bt)
        row.addStretch(1)
        bs = QPushButton(tr("Speichern"))
        bs.setStyleSheet("QPushButton{background:#1f9d55;color:white;font-weight:600;"
                         "border:none;border-radius:8px;padding:7px 16px;}")
        bs.clicked.connect(self._save_close)
        row.addWidget(bs)
        bc = QPushButton(tr("Abbrechen"))
        bc.clicked.connect(self.reject)
        row.addWidget(bc)
        lay.addLayout(row)

    def _update_status(self):
        if afterburner_running():
            self.lbl_status.setText(tr("Status: Afterburner läuft ✓"))
        elif self.ed_path.text().strip():
            self.lbl_status.setText(tr("Status: Afterburner ist installiert, läuft aber nicht"))
        else:
            self.lbl_status.setText(tr("Status: Afterburner nicht gefunden"))

    def _browse(self):
        start = os.path.dirname(self.ed_path.text()) or r"C:\Program Files (x86)"
        p, _ = QFileDialog.getOpenFileName(self, "MSIAfterburner.exe", start, "MSIAfterburner.exe (MSIAfterburner.exe);;*.exe")
        if p:
            self.ed_path.setText(os.path.normpath(p))
            self._update_status()

    def _values(self):
        return {"path": self.ed_path.text().strip(), "autostart": self.cb_auto.isChecked(),
                "profile": self.cmb_prof.currentData() or 0}

    def _save(self):
        ab_save(self._values())
        _ttt_set("ShowAfterburner", "1" if self.cb_show.isChecked() else "0")

    def _apply_now(self):
        self._save()
        v = self._values()
        if not v["path"] or not os.path.isfile(v["path"]):
            self.lbl_status.setText(tr("Status: Afterburner nicht gefunden"))
            return
        args = "-Profile%d" % v["profile"] if v["profile"] else ""
        if afterburner_running() and not args:
            self._update_status()
            return
        ab_launch(v["path"], args)
        QTimer.singleShot(3000, self._update_status)

    def _save_close(self):
        self._save()
        self.accept()


class NotesDialog(QDialog):
    """Zeigt Patch Notes; optional mit Button 'Jetzt aktualisieren'."""

    def __init__(self, title, notes, with_update=False):
        super().__init__()
        self.setWindowTitle("TimeTaskTweak")
        self.setStyleSheet(DLG_CSS)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumSize(460, 360)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        head = QLabel(title)
        head.setStyleSheet("font: 600 16px 'Segoe UI';")
        lay.addWidget(head)
        sub = QLabel(tr("Patch Notes"))
        sub.setStyleSheet("color:#8a93a6; font: 12px 'Segoe UI';")
        lay.addWidget(sub)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setPlainText(notes)
        lay.addWidget(self.text, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_update = None
        if with_update:
            self.btn_update = QPushButton(tr("Jetzt aktualisieren"))
            self.btn_update.setStyleSheet("QPushButton{background:#1f9d55;color:white;font-weight:600;"
                                          "border:none;border-radius:8px;padding:7px 16px;}"
                                          "QPushButton:disabled{background:#2c3a33;color:#9aa8a0;}")
            self.btn_update.clicked.connect(self.accept)
            row.addWidget(self.btn_update)
            btn_later = QPushButton(tr("Später"))
            btn_later.clicked.connect(self.reject)
            row.addWidget(btn_later)
        else:
            btn_ok = QPushButton(tr("Schließen"))
            btn_ok.clicked.connect(self.accept)
            row.addWidget(btn_ok)
        lay.addLayout(row)


class UpdateBridge(QObject):
    latest = Signal(dict, bool)      # (release, manuell)
    check_failed = Signal(bool)
    whats_new = Signal(str, str)     # (version, notes)
    progress = Signal(int)
    installer_ready = Signal(str)
    failed = Signal(str)


class Updater(QObject):
    def __init__(self, app, tray_getter):
        super().__init__()
        self.app = app
        self.tray_getter = tray_getter
        self.b = UpdateBridge()
        self.b.latest.connect(self._on_latest)
        self.b.check_failed.connect(self._on_check_failed)
        self.b.whats_new.connect(self._show_notes)
        self.b.progress.connect(self._on_progress)
        self.b.installer_ready.connect(self._run_installer)
        self.b.failed.connect(self._on_failed)
        self.dlg = None
        self.busy = False
        self.pending_ver = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.check(False))
        self.timer.start(6 * 3600 * 1000)

    def _msg(self, text, box=False):
        """V6.7: Bei manueller Suche und bei Fehlern zusätzlich ein Fenster. Vorher kam nur eine
        Windows-Benachrichtigung; ist die abgeschaltet (Benachrichtigungen/Fokus-Assistent/
        Nicht stören) oder gibt es kein Tray-Symbol, sah man gar nichts."""
        tray = self.tray_getter()
        if tray is not None:
            tray.showMessage("TimeTaskTweak", text, QSystemTrayIcon.Information, 5000)
        if box or tray is None:
            mb = QMessageBox()
            mb.setWindowTitle("TimeTaskTweak")
            mb.setIcon(QMessageBox.Information)
            mb.setText(text)
            mb.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            mb.exec()

    # --- Prüfen ---
    def check(self, manual=False):
        if not UPDATER_ENABLED and not manual:
            return
        if self.busy:
            return
        threading.Thread(target=self._check_thread, args=(manual,), daemon=True).start()

    def _check_thread(self, manual):
        try:
            info = fetch_latest_release()
            self.b.latest.emit(info, manual)
        except Exception as e:
            self._last_err = update_error_text(e)
            self.b.check_failed.emit(manual)

    def _on_check_failed(self, manual):
        if manual:
            err = getattr(self, "_last_err", "")
            self._msg(tr("Update-Prüfung fehlgeschlagen (kein Internet oder GitHub nicht erreichbar).") +
                      ("\n\n" + err if err else ""), box=True)

    def _on_latest(self, info, manual):
        remote, local = _ver_tuple(info["version"]), _ver_tuple(APP_VERSION)
        # Eine Beta (z. B. 6.4 beta) bekommt das offizielle Release derselben Nummer (6.4) als Update angeboten
        if remote < local or (remote == local and not APP_BETA):
            if manual:
                self._msg(tr("Du hast die neueste Version (V%s).") % VERSION_LABEL, box=True)
            return
        if not UPDATER_ENABLED:
            self._msg(tr("Update verfügbar: V%s") % info["version"])
            return
        if not manual and self.pending_ver == info["version"]:
            return          # schon angezeigt und auf "Später" gedrückt
        self.pending_ver = info["version"]
        self._ask_update(info)

    def _ask_update(self, info):
        notes = pick_notes(info["body"])
        dlg = NotesDialog(tr("Update verfügbar: V%s") % info["version"], notes, with_update=True)
        self.dlg = dlg
        if not info["url"]:
            dlg.btn_update.setEnabled(False)
        if dlg.exec() == QDialog.Accepted:
            self.start_download(info)

    # --- Herunterladen & installieren ---
    def start_download(self, info):
        self.busy = True
        self._progress_dlg = NotesDialog(tr("Update verfügbar: V%s") % info["version"],
                                         pick_notes(info["body"]), with_update=True)
        d = self._progress_dlg
        d.btn_update.setEnabled(False)
        d.btn_update.setText(tr("Lade … %d %%") % 0)
        d.show()
        # V6.7: eigener Ordner + eindeutiger Name (eine alte, noch gesperrte Datei blockiert nicht mehr)
        folder = os.path.join(tempfile.gettempdir(), "TimeTaskTweak_Update")
        try:
            os.makedirs(folder, exist_ok=True)
            for old in os.listdir(folder):
                try:
                    os.remove(os.path.join(folder, old))
                except OSError:
                    pass
        except OSError:
            folder = tempfile.gettempdir()
        dest = os.path.join(folder, "TimeTaskTweak_Installer_v%s_%d.exe" % (info["version"], int(time.time())))

        def work():
            try:
                download_installer(info, dest, lambda p: self.b.progress.emit(p))
                self.b.installer_ready.emit(dest)
            except Exception as e:
                try:
                    os.remove(dest)
                except OSError:
                    pass
                self.b.failed.emit(update_error_text(e))
        threading.Thread(target=work, daemon=True).start()

    def _on_progress(self, pct):
        d = getattr(self, "_progress_dlg", None)
        if d is not None and d.btn_update is not None:
            d.btn_update.setText(tr("Lade …") if pct < 0 else tr("Lade … %d %%") % pct)

    def _on_failed(self, err):
        self.busy = False
        d = getattr(self, "_progress_dlg", None)
        if d is not None:
            d.close()
        self._msg(tr("Update fehlgeschlagen: %s") % err, box=True)

    def _run_installer(self, path):
        lang = {"de": "german", "en": "english", "ru": "russian"}[LANG]
        args = ["/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/RELAUNCH=1", "/LANG=" + lang]
        try:
            subprocess.Popen([path] + args, close_fds=True, creationflags=0x00000008 | 0x00000200)
        except OSError as e:
            # V6.7: Verlangt Windows Adminrechte (740) oder blockiert der normale Start, über die Shell
            # starten; dann fragt Windows selbst nach (UAC) statt still zu scheitern.
            if getattr(e, "winerror", None) == 225:
                self._on_failed(update_error_text(e))
                return
            verb = "runas" if getattr(e, "winerror", None) == 740 else "open"
            rc = ctypes.windll.shell32.ShellExecuteW(None, verb, path, subprocess.list2cmdline(args), None, 1)
            if rc <= 32:
                self._on_failed(update_error_text(e))
                return
        except Exception as e:
            self._on_failed(update_error_text(e))
            return
        self.app.quit()

    # --- Patch Notes der aktuellen Version ---
    def whats_new_check(self, force=False):
        last = _reg_get("LastVersion")
        if APP_BETA and not force:
            return                           # Beta: es gibt noch kein Release mit Patch Notes
        if not force:
            if last == APP_VERSION:
                return
            if last is None:                 # frische Installation: nichts "Neues"
                _reg_set("LastVersion", APP_VERSION)
                return

        def work():
            try:
                info = fetch_release_by_tag("v" + APP_VERSION)
                self.b.whats_new.emit(info["version"], pick_notes(info["body"]))
                if not force:
                    _reg_set("LastVersion", APP_VERSION)
            except Exception:
                if force:
                    self.b.check_failed.emit(True)
        threading.Thread(target=work, daemon=True).start()

    def _show_notes(self, ver, notes):
        NotesDialog(tr("Neu in Version V%s") % ver, notes).exec()


def make_tray_icon():
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QBrush(QColor(12, 16, 28)))
    p.setPen(QPen(QColor(0, 220, 255), 3))
    p.drawRoundedRect(3, 3, 58, 58, 14, 14)
    f = QFont("Segoe UI", 1)
    f.setPixelSize(26)
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor(0, 220, 255))
    p.drawText(QRect(0, 0, 64, 64), Qt.AlignCenter, "TTT")
    p.end()
    return QIcon(pm)


class TrayIcon(QSystemTrayIcon):
    def __init__(self, overlay, app):
        super().__init__(make_tray_icon(), app)
        self.overlay = overlay
        self.setToolTip("TimeTaskTweak V%s" % VERSION_LABEL)
        self.menu = QMenu()
        self.act_toggle = QAction(self.menu)
        self.act_toggle.triggered.connect(overlay.toggle_visible)
        act_quit = QAction(tr("Beenden"), self.menu)
        act_quit.triggered.connect(app.quit)
        self.menu.addAction(self.act_toggle)
        self.menu.addSeparator()
        self.act_update = QAction(tr("Nach Updates suchen"), self.menu)
        self.act_notes = QAction(tr("Patch Notes anzeigen"), self.menu)
        self.menu.addAction(self.act_update)
        self.act_diag = QAction(tr("Maus-Diagnose (10 s)"), self.menu)
        self.menu.addAction(self.act_notes)
        self.menu.addAction(self.act_diag)
        self.act_autostart = QAction(tr("Mit Windows starten"), self.menu)
        self.act_autostart.setCheckable(True)
        self.act_autostart.setChecked(autostart_enabled())
        self.act_autostart.triggered.connect(lambda: overlay.toggle_autostart())
        self.menu.addAction(self.act_autostart)
        self.menu.addSeparator()
        self.menu.addAction(act_quit)
        self.setContextMenu(self.menu)
        self.activated.connect(self._activated)
        self.update_menu()

    def update_menu(self):
        self.act_toggle.setText(tr("Overlay ausblenden") if self.overlay.isVisible()
                                else tr("Overlay anzeigen"))
        self.act_autostart.setChecked(autostart_enabled())

    def _activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.overlay.toggle_visible()


# V6.7.2: TimeTaskTweak darf nur einmal laufen. Ein zweiter Start holt das laufende Fenster nach vorne
# (auch aus dem Infobereich) und beendet sich. Erkannt wird das über einen benannten Mutex je
# Windows-Anmeldung; läuft die erste Instanz als Administrator, liefert Windows "Zugriff verweigert",
# was ebenfalls "läuft schon" bedeutet.
_INSTANCE_MUTEX = None
_SHOW_MSG_NAME = "TimeTaskTweak.ShowExisting"


def _show_msg_id():
    try:
        return ctypes.windll.user32.RegisterWindowMessageW(_SHOW_MSG_NAME)
    except Exception:
        return 0


def acquire_single_instance():
    """True: diese Instanz darf laufen. False: es läuft schon eine (sie wurde nach vorne geholt).
    Nach "Als Administrator neu starten" (--relaunch) oder einem Update beendet sich die alte
    Instanz gerade erst: dann wird kurz gewartet, statt sofort aufzugeben."""
    global _INSTANCE_MUTEX
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    relaunch = "--relaunch" in sys.argv
    deadline = time.monotonic() + (20.0 if relaunch else 3.0)
    signalled = False
    while True:
        h = k32.CreateMutexW(None, False, "Local\\TimeTaskTweak.SingleInstance")
        err = ctypes.get_last_error()
        if h and err != 183:                          # 183 = ERROR_ALREADY_EXISTS
            _INSTANCE_MUTEX = h
            return True
        if h:
            k32.CloseHandle(h)
        if not h and err not in (5, 183):             # anderer Fehler: lieber starten als gar nicht
            return True
        if not relaunch and not signalled:
            signalled = True
            msg = _show_msg_id()
            if msg:
                ctypes.windll.user32.PostMessageW(0xFFFF, msg, 0, 0)   # HWND_BROADCAST
        if time.monotonic() > deadline:
            return False
        time.sleep(0.25)


# V6.7.2: Hänger-Rekorder. Hängt das Programmfenster länger als 4 s, schreibt Python (aus einem eigenen,
# nicht blockierbaren Wächter-Thread) auf, woran jeder Programmteil gerade arbeitet:
# %APPDATA%\TimeTaskTweak\freeze_log.txt. Kostet praktisch nichts.
_FREEZE = {}


def install_freeze_recorder(app):
    try:
        import faulthandler
        os.makedirs(APP_DIR, exist_ok=True)
        path = os.path.join(APP_DIR, "freeze_log.txt")
        try:
            if os.path.getsize(path) > 512 * 1024:
                os.replace(path, path + ".old")
        except OSError:
            pass
        f = open(path, "a", encoding="utf-8")
        f.write("\n=== Start V%s %s ===\n" % (VERSION_LABEL, time.strftime("%Y-%m-%d %H:%M:%S")))
        f.flush()
        _FREEZE.update(file=f, last=time.monotonic(), fh=faulthandler)

        def beat():
            now = time.monotonic()
            gap = now - _FREEZE["last"]
            _FREEZE["last"] = now
            if gap > 4.0:
                f.write("--- Hänger bis %s, Dauer %.1f s ---\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), gap))
                f.flush()
            faulthandler.cancel_dump_traceback_later()
            faulthandler.dump_traceback_later(4.0, repeat=False, file=f)

        t = QTimer(app)
        t.timeout.connect(beat)
        t.start(1000)
        _FREEZE["timer"] = t
        beat()
        app.aboutToQuit.connect(faulthandler.cancel_dump_traceback_later)
    except Exception:
        pass


def main():
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("WBABY.TimeTaskTweak")
    except Exception:
        pass
    if "--setup-tools" not in sys.argv and not acquire_single_instance():
        sys.exit(0)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("TimeTaskTweak")
    install_ui_assets()
    install_freeze_recorder(app)
    if "--setup-tools" in sys.argv:            # Einrichtung Afterburner/RivaTuner (mit Adminrechten)
        SetupToolsDialog().exec()
        sys.exit(0)

    # V6.8: beim Windows-Start (--autostart) ohne Intro direkt in den Infobereich
    autostarted = "--autostart" in sys.argv
    autostart_refresh_path()

    monitor = InputMonitor()
    monitor.start()
    app.aboutToQuit.connect(monitor.stop)

    global GAME_BOOST
    GAME_BOOST = GameBoost()
    GAME_BOOST.start()
    app.aboutToQuit.connect(GAME_BOOST.stop)

    global FPS_MON, TEMP_MON, GAME_WATCH
    FPS_MON = FpsMonitor()
    FPS_MON.start()
    app.aboutToQuit.connect(FPS_MON.stop)
    TEMP_MON = TempMonitor()
    TEMP_MON.start()
    app.aboutToQuit.connect(TEMP_MON.stop)
    GAME_WATCH = GameWatcher()
    GAME_WATCH.start()
    app.aboutToQuit.connect(GAME_WATCH.stop)

    overlay = Overlay(monitor, app)
    app.aboutToQuit.connect(overlay.net.stop)
    overlay.restart_hotkeys()
    app.aboutToQuit.connect(lambda: overlay.hotkeys.stop() if overlay.hotkeys else None)
    tray = None
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = TrayIcon(overlay, app)
        overlay.tray = tray
        tray.show()
        app.aboutToQuit.connect(tray.hide)
        app.setWindowIcon(tray.icon())
    splash = Splash(getpass.getuser())
    keep = []

    def go():
        overlay.adjustSize()
        target = overlay.design_target()
        overlay.setGeometry(target)
        quiet = autostarted and tray is not None
        if quiet:
            overlay.setWindowOpacity(1.0)
            overlay.winId()                    # Fenster anlegen, ohne es zu zeigen
        else:
            overlay.setWindowOpacity(0.0)
            overlay.show()
        overlay.allow_show_msg()
        overlay.start_gpu()
        overlay.refresh_states()
        overlay.net.start()
        try:
            msg = " ".join(x for x in (tools_autostart(), ab_apply_on_start()) if x)
        except Exception as e:
            msg = str(e)
        if not autostarted:
            QTimer.singleShot(2500, ask_tools)
        if msg and tray is not None:
            tray.showMessage("TimeTaskTweak", msg, QSystemTrayIcon.Warning, 5000)
        if quiet:
            tray.update_menu()
            return
        splash.morph(target)

        def fade_in():
            a = QPropertyAnimation(overlay, b"windowOpacity")
            a.setDuration(350)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.start()
            keep.append(a)
        QTimer.singleShot(450, fade_in)

    updater = Updater(app, lambda: tray)
    overlay.updater = updater
    if tray is not None:
        tray.act_update.triggered.connect(lambda: updater.check(True))
        tray.act_notes.triggered.connect(lambda: updater.whats_new_check(True))

        def run_diag():
            tray.showMessage("TimeTaskTweak", tr("Bewege die Maus und klicke jetzt 10 Sekunden lang."),
                             QSystemTrayIcon.Information, 4000)

            def finish():
                try:
                    os.makedirs(APP_DIR, exist_ok=True)
                    path = os.path.join(APP_DIR, "mouse_diag.txt")
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(monitor.diag_report(10))
                    os.startfile(path)
                except Exception:
                    pass
            QTimer.singleShot(10000, finish)
        tray.act_diag.triggered.connect(run_diag)
    keep.append(updater)

    threading.Thread(target=restore_timer_helper, daemon=True).start()

    def start_updates():
        updater.whats_new_check()
        updater.check(False)
    QTimer.singleShot(6000, start_updates)

    def ask_tools():
        """Fehlen Afterburner/RivaTuner, einmal pro Start anbieten, sie einzurichten."""
        try:
            if _ttt_get("AB_Ask", "1") != "1":
                return
            st = tools_state()
            if st["ab"] and st["rtss"]:
                return
        except Exception:
            return
        box = QMessageBox(overlay)
        box.setWindowTitle("TimeTaskTweak")
        box.setIcon(QMessageBox.Information)
        box.setText(tr("Für FPS, 1%-Lows, Temperaturen und GPU-Werte braucht TimeTaskTweak MSI Afterburner und RivaTuner (kostenlos). "
                       "Jetzt einrichten? TimeTaskTweak öffnet die offizielle MSI-Seite und führt dich Schritt für Schritt durch."))
        b_yes = box.addButton(tr("Jetzt einrichten"), QMessageBox.AcceptRole)
        box.addButton(tr("Später"), QMessageBox.RejectRole)
        b_never = box.addButton(tr("Nicht mehr fragen"), QMessageBox.DestructiveRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec()
        if box.clickedButton() is b_yes:
            relaunch_setup_tools()
        elif box.clickedButton() is b_never:
            _ttt_set("AB_Ask", "0")

    if autostarted and tray is not None:
        QTimer.singleShot(0, go)
    else:
        splash.finished_intro.connect(go)
        splash.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
