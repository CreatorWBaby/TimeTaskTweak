# Changelog

Pro Version ein Abschnitt `## Vx.y` mit den Teilen `[de]`, `[en]`, `[ru]`.
Der GitHub-Build übernimmt den Abschnitt der Release-Version als Patch Notes.

## V6.8.5
[de]
- Fix: Einstellungen wie Ingame-Overlay, Design und Hotkeys gingen bei jedem Update verloren. Sie bleiben jetzt erhalten.
- Verbessert: Das Ein- und Ausschalten des Ingame-Overlays per Hotkey wird gespeichert und gilt auch nach einem Neustart.
- Verbessert: Die Auswahl unter Einstellungen › Ingame-Overlay gilt sofort und bleibt auch ohne Klick auf „Speichern“ erhalten.
[en]
- Fix: Settings such as the in-game overlay, design and hotkeys were lost with every update. They are now kept.
- Improved: Turning the in-game overlay on or off with the hotkey is saved and still applies after a restart.
- Improved: The selection under Settings › In-game overlay applies immediately and is kept even without clicking "Save".
[ru]
- Исправлено: настройки (игровой оверлей, дизайн, горячие клавиши) терялись при каждом обновлении. Теперь они сохраняются.
- Улучшено: включение и выключение игрового оверлея горячей клавишей сохраняется и действует после перезапуска.
- Улучшено: выбор в разделе «Настройки › Игровой оверлей» применяется сразу и сохраняется даже без нажатия «Сохранить».

## V6.8.4
[de]
- Fix: Nach einem Update erschien beim automatischen Neustart die Meldung „Failed to load Python DLL … python312.dll“. Das Programm startet nach dem Update jetzt wieder normal.
[en]
- Fix: After an update, the automatic restart showed the message "Failed to load Python DLL … python312.dll". The program now starts normally again after updating.
[ru]
- Исправлено: после обновления при автоматическом перезапуске появлялось сообщение «Failed to load Python DLL … python312.dll». Теперь после обновления программа снова запускается нормально.

## V6.8.3
[de]
- Neu: Neues Logo als App-Icon (EXE, Installer, Desktop, Fenster und Infobereich).
- Fix: Das Update V6.8.2 enthielt versehentlich noch das alte Programm mit dem alten Logo und wurde deshalb immer wieder angeboten.
- Verbessert: Der Installer frischt den Icon-Speicher von Windows auf, damit das neue Logo auf jedem PC erscheint.
[en]
- New: New logo as the app icon (EXE, installer, desktop, windows and system tray).
- Fix: Update V6.8.2 accidentally still contained the old program with the old logo and was therefore offered again and again.
- Improved: The installer refreshes the Windows icon cache so the new logo appears on every PC.
[ru]
- Новое: новый логотип в качестве значка приложения (EXE, установщик, рабочий стол, окна и область уведомлений).
- Исправлено: обновление V6.8.2 по ошибке содержало старую программу со старым логотипом и поэтому предлагалось снова и снова.
- Улучшено: установщик обновляет кэш значков Windows, чтобы новый логотип появился на каждом ПК.

## V6.8.1
[de]
- Entfernt: Der Setting Locker (Spiel-Einstellungen als Profile speichern, Export/Import, Code teilen, Fortnite-Sperre und die Profil-Tastenkürzel). Spiele wie Fortnite holen Maus und Tasten beim Login aus dem Konto, deshalb konnte er nicht zuverlässig funktionieren. Bereits gespeicherte Profile in Dokumente\TimeTaskTweak\Setting Locker werden nicht gelöscht.
[en]
- Removed: Setting Locker (saving game settings as profiles, export/import, share codes, Fortnite lock and the profile hotkeys). Games like Fortnite load mouse and keys from the account at login, so it could not work reliably. Profiles already saved in Documents\TimeTaskTweak\Setting Locker are not deleted.
[ru]
- Удалено: Setting Locker (сохранение настроек игр как профилей, экспорт/импорт, коды, блокировка Fortnite и горячие клавиши профилей). Игры вроде Fortnite при входе загружают мышь и клавиши из аккаунта, поэтому он не мог работать надёжно. Уже сохранённые профили в Документы\TimeTaskTweak\Setting Locker не удаляются.

## V6.8
[de]
- Neu: Schalter „🚀 Mit Windows starten“ (in den Einstellungen ⚙ › Allgemein und im Rechtsklick-Menü des Symbols im Infobereich). Er zeigt an, ob TimeTaskTweak beim Windows-Start mitstartet, und schaltet das per Klick ein oder aus. Beim Autostart läuft das Programm ohne Intro direkt im Hintergrund (Infobereich). Keine Administratorrechte nötig.
- Neu: Der Installer bietet „TimeTaskTweak mit Windows starten“ als Häkchen an (Standard: aus). Bei Updates bleibt die im Programm gewählte Einstellung erhalten; beim Deinstallieren wird der Autostart entfernt.
[en]
- New: "🚀 Start with Windows" switch (in Settings ⚙ › General and in the right-click menu of the tray icon). It shows whether TimeTaskTweak starts with Windows and turns that on or off with one click. When started automatically, the program skips the intro and runs in the background (system tray). No administrator rights needed.
- New: The installer offers "Start TimeTaskTweak with Windows" as a checkbox (default: off). Updates keep the setting chosen in the program; uninstalling removes the autostart.
[ru]
- Новое: переключатель «🚀 Запуск с Windows» (в настройках ⚙ › Общие и в меню правой кнопки значка в области уведомлений). Он показывает, запускается ли TimeTaskTweak вместе с Windows, и включает или выключает это одним щелчком. При автозапуске программа без заставки сразу работает в фоне (область уведомлений). Права администратора не нужны.
- Новое: установщик предлагает флажок «Запускать TimeTaskTweak вместе с Windows» (по умолчанию выключен). При обновлениях сохраняется настройка из программы; при удалении автозапуск убирается.

## V6.7.3
[de]
- Verbessert: Mäuse und Tastaturen mit hoher Abfragerate bis 8000 Hz. Mausberichte werden schneller gelesen (weniger Rechenzeit pro Bericht), damit das Programm auch bei 8000 Berichten pro Sekunde flüssig bleibt.
- Fix: Bei 4000/8000 Hz zeigte die Maus manchmal krumme Werte wie 5677 Hz, weil der Sensor bei normaler Bewegung Abfragen auslässt. Jetzt wird die richtige Rate erkannt.
- Die Anzeige zeigt bei hohen Raten drei Nachkommastellen (z. B. 0.125 ms bei 8000 Hz).
[en]
- Improved: mice and keyboards with high polling rates up to 8000 Hz. Mouse reports are read faster (less CPU time per report), so the program stays smooth even at 8000 reports per second.
- Fix: At 4000/8000 Hz the mouse sometimes showed odd values like 5677 Hz, because the sensor skips polls during normal movement. The correct rate is now detected.
- High rates are shown with three decimals (e.g. 0.125 ms at 8000 Hz).
[ru]
- Улучшено: мыши и клавиатуры с высокой частотой опроса до 8000 Гц. Отчёты мыши читаются быстрее (меньше процессорного времени на отчёт), поэтому программа работает плавно даже при 8000 отчётах в секунду.
- Исправлено: при 4000/8000 Гц мышь иногда показывала странные значения вроде 5677 Гц, потому что сенсор пропускает опросы при обычном движении. Теперь частота определяется правильно.
- При высокой частоте показываются три знака после запятой (например, 0.125 мс при 8000 Гц).

## V6.7.2
[de]
- Fix: Das Fenster fror gelegentlich ein: Schalter und Einstellungen wirkten, aber die Anzeige blieb stehen. Ursache war eine um wenige Pixel falsch berechnete Fensterhöhe (bei umgebrochenen Zeilen). Die Höhe wird jetzt richtig berechnet und mit der echten Fenstergröße abgeglichen.
- Neu: Die Abfragerate der Tastatur wird bei USB-Tastaturen (auch mit Funk-Empfänger) direkt aus dem Gerät gelesen. Sie steht sofort da, ohne Tippen, und ist auf jedem PC gleich genau. Bisher wurde sie aus den Abständen zwischen Tastendrücken geschätzt, das hing von PC, Tippweise und Tastatur ab.
- Fix: Gaming-Tastaturen, die sich über mehrere Kanäle melden (z. B. 6-Tasten- und N-Tasten-Modus), werden als eine Tastatur gezählt. Virtuelle Tastaturen von Programmen werden ignoriert.
- Bei Bluetooth- und PS/2-Tastaturen wird wie bisher gemessen (mehrere Tasten zugleich drücken).
- Neu: TimeTaskTweak kann nicht mehr doppelt geöffnet werden. Ein zweiter Start holt das laufende Fenster nach vorne, auch aus dem Infobereich.
- Neu: Hängt das Programmfenster länger als 4 Sekunden, wird automatisch festgehalten, woran es hängt (%APPDATA%\TimeTaskTweak\freeze_log.txt). Damit lassen sich seltene Hänger gezielt beheben.
[en]
- Fix: The window occasionally froze: switches and settings took effect, but the display stopped updating. The cause was a window height miscalculated by a few pixels (with wrapped lines). The height is now calculated correctly and matched with the real window size.
- New: For USB keyboards (including wireless receivers) the polling rate is read directly from the device. It shows instantly, without typing, and is equally accurate on every PC. Before, it was estimated from the gaps between key presses, which depended on the PC, typing style and keyboard.
- Fix: Gaming keyboards that report over several channels (e.g. 6-key and N-key mode) are counted as one keyboard. Virtual keyboards created by software are ignored.
- Bluetooth and PS/2 keyboards are still measured (press several keys at once).
- New: TimeTaskTweak can no longer be opened twice. Starting it again brings the running window to the front, also from the tray.
- New: If the program window hangs for more than 4 seconds, the cause is recorded automatically (%APPDATA%\TimeTaskTweak\freeze_log.txt), so rare hangs can be fixed.
[ru]
- Исправлено: окно иногда «зависало»: переключатели и настройки срабатывали, но изображение не обновлялось. Причина — высота окна, рассчитанная с ошибкой в несколько пикселей (при переносе строк). Теперь высота считается правильно и сверяется с реальным размером окна.
- Новое: у USB-клавиатур (в том числе с беспроводным приёмником) частота опроса читается прямо из устройства. Она видна сразу, без нажатий, и одинаково точна на любом ПК. Раньше она оценивалась по интервалам между нажатиями и зависела от ПК, манеры печати и клавиатуры.
- Исправлено: игровые клавиатуры, которые передают данные по нескольким каналам (например, режимы 6 клавиш и N клавиш), считаются одной клавиатурой. Виртуальные клавиатуры программ игнорируются.
- Клавиатуры Bluetooth и PS/2 по-прежнему измеряются (нажмите несколько клавиш одновременно).
- Новое: TimeTaskTweak больше нельзя открыть дважды. Повторный запуск выводит уже открытое окно на передний план, в том числе из области уведомлений.
- Новое: если окно программы зависает дольше 4 секунд, причина автоматически записывается (%APPDATA%\TimeTaskTweak\freeze_log.txt), чтобы редкие зависания можно было исправить.

## V6.7.1
[de]
- Fix: Auf Laptops und Bildschirmen mit wenig Höhe (z. B. 1366×768 oder Full HD mit 125–150 % Skalierung) passte das Tweaks-Panel nicht ins Fenster, die Schalter-Liste lag teilweise außerhalb des Bildschirms und ließ sich nicht scrollen. Jetzt scrollt in dem Fall das ganze Panel, und das Fenster bleibt immer auf dem Bildschirm.
[en]
- Fix: On laptops and short screens (e.g. 1366×768 or Full HD at 125–150 % scaling) the Tweaks panel did not fit, the switch list was partly off screen and could not be scrolled. Now the whole panel scrolls in that case and the window always stays on screen.
[ru]
- Исправлено: на ноутбуках и невысоких экранах (например, 1366×768 или Full HD с масштабом 125–150 %) панель твиков не помещалась, список переключателей частично уходил за экран и не прокручивался. Теперь в этом случае прокручивается вся панель, а окно всегда остаётся на экране.

## V6.7
[de]
- Fix: Maus-Polling-Rate auf anderen PCs und Mäusen. Bisher wurde aus den schnellsten Abständen zwischen zwei Mausberichten gerechnet; auf PCs, die die Berichte unregelmäßig verarbeiten (ausgelastet, langsamer, andere Treiber), kamen dadurch zu hohe oder springende Werte heraus (z. B. 1300 Hz statt 1000 Hz). Jetzt wird zusätzlich gezählt, wie viele Berichte pro Zeitfenster ankommen, und das Ergebnis auf die übliche Rate (125/250/500/1000/2000/4000/8000 Hz) gerundet.
- Fix: Grafiktabletts, Touchscreens, Remote-Desktop/Parsec, virtuelle Maschinen und künstliche Eingaben (Makros, Maus-Software, Steam Input) verfälschen die Messung nicht mehr.
- Fix: Die Maus-Messung bleibt nicht mehr hängen, wenn eine Maustaste über einem Admin-Fenster oder im UAC-Dialog losgelassen wurde.
- Fix: Hersteller-/Modellkennung (VID:PID) bei Bluetooth-Mäusen wird richtig angezeigt.
- Fix: Updater auf anderen PCs. Fehlen Windows Stammzertifikate oder blockt ein Proxy die Verbindung, lädt TimeTaskTweak über das in Windows eingebaute curl. Ist die GitHub-Schnittstelle gesperrt oder ausgelastet, wird die neueste Version über die normale Release-Seite ermittelt. Verlangt der Installer Adminrechte, fragt Windows jetzt nach, statt dass das Update still scheitert.
- Fix: Updater-Meldungen ("neueste Version", Fehler) erscheinen jetzt als Fenster mit verständlichem Grund. Vorher kam nur eine Windows-Benachrichtigung, die bei abgeschalteten Benachrichtigungen niemand sah.
- Fix: Tweaks-Liste lässt sich auf allen Bildschirmen scrollen. Die Höhe passt sich jetzt an Bildschirm, Skalierung (125/150 %) und zweiten Monitor an, das Fenster bleibt komplett im Bild. Breitere, besser sichtbare Bildlaufleiste.
- Fix: Schalter zeigen auf Windows in anderen Sprachen den richtigen Zustand (Energieplan, Dynamic Tick). Ein hängendes powercfg/bcdedit blockiert die Schalter nicht mehr.
- Schneller: Spielerkennung und Game Boost lesen die Prozessliste direkt statt alle paar Sekunden tasklist zu starten. Die GPU-Temperatur ohne Afterburner kommt direkt vom NVIDIA-Treiber statt über nvidia-smi (das konnte in Spielen kurze Ruckler machen). Das Fenster wird nur noch neu gezeichnet, wenn sich ein Wert ändert.
- Fix: Tastatur-Polling-Rate. Bisher wurde vor allem die eigene Tipp-Geschwindigkeit gemessen (oft 125-250 Hz, egal welche Tastatur). Jetzt wird der Takt gesucht, auf den die Tastenereignisse fallen; automatische Wiederholung, künstliche Eingaben und Hilfs-Tasten mancher Laptops zählen nicht mehr. Ist der Takt noch nicht sicher, steht "≥" vor dem Wert. Tipp: zwei Tasten möglichst gleichzeitig drücken.
- Fix: Die Tweak-Liste verrutscht nach einem Klick auf einen Schalter nicht mehr, der nächste Klick trifft wieder die richtige Zeile. "Timer-Auflösung 0,5 ms" springt nach einem Neustart nicht mehr still auf AUS, der Hintergrundprozess startet wieder mit.
- Fix: Symbole gut erkennbar. Die Knöpfe oben (Werkzeuge, Einstellungen, Updates, Schließen) und die Zahnräder bei den Tweaks werden jetzt selbst gezeichnet statt als Schriftzeichen. Vorher waren sie je nach PC abgeschnitten, winzig oder nur ein farbiges Kästchen. Auswahllisten und Zahlenfelder in den Einstellungen zeigen wieder ihre Pfeile, das Neustart-Zeichen ↻ ist größer und gut sichtbar.
[en]
- Fix: mouse polling rate on other PCs and mice. It used to be computed from the fastest gaps between two mouse reports; on PCs that process reports unevenly (busy, slower, different drivers) this gave values that were too high or jumped around (e.g. 1300 Hz instead of 1000 Hz). Now it also counts how many reports arrive per time window and rounds to the usual rate (125/250/500/1000/2000/4000/8000 Hz).
- Fix: drawing tablets, touchscreens, Remote Desktop/Parsec, virtual machines and synthetic input (macros, mouse software, Steam Input) no longer distort the measurement.
- Fix: the mouse measurement no longer gets stuck when a mouse button was released over an admin window or in the UAC prompt.
- Fix: vendor/model ID (VID:PID) of Bluetooth mice is shown correctly.
- Fix: updater on other PCs. If Windows is missing root certificates or a proxy blocks the connection, TimeTaskTweak downloads via Windows' built-in curl. If the GitHub API is blocked or rate-limited, the latest version is taken from the normal release page. If the installer needs admin rights, Windows now asks instead of the update failing silently.
- Fix: updater messages ("latest version", errors) now show as a window with a clear reason. Before, only a Windows notification appeared, which nobody saw with notifications turned off.
- Fix: the tweaks list can be scrolled on every screen. Its height now adapts to the screen, scaling (125/150 %) and a second monitor, and the window stays fully visible. Wider, more visible scrollbar.
- Fix: switches show the correct state on Windows in other languages (power plan, dynamic tick). A hanging powercfg/bcdedit no longer blocks the switches.
- Faster: game detection and Game Boost read the process list directly instead of starting tasklist every few seconds. Without Afterburner the GPU temperature comes straight from the NVIDIA driver instead of nvidia-smi (which could cause short stutters in games). The window only redraws when a value changes.
- Fix: keyboard polling rate. It mostly measured your own typing speed before (often 125-250 Hz, whatever the keyboard). Now it looks for the clock the key events fall on; auto-repeat, synthetic input and helper keys of some laptops no longer count. While the rate is not certain yet, "≥" is shown before the value. Tip: press two keys as simultaneously as you can.
- Fix: the tweaks list no longer shifts after clicking a switch, so the next click hits the right row again. "Timer resolution 0.5 ms" no longer silently turns OFF after a restart; the background process starts again.
- Fix: icons are easy to recognize. The buttons at the top (tools, settings, updates, close) and the gear buttons in the tweaks are now drawn by the app instead of using font characters. Before, depending on the PC, they were cut off, tiny or just a colored box. Drop-down lists and number fields in the settings show their arrows again, and the restart mark ↻ is bigger and easy to see.
[ru]
- Исправлено: частота опроса мыши на других ПК и мышах. Раньше она считалась по самым коротким интервалам между отчётами мыши; на ПК, которые обрабатывают отчёты неравномерно (загруженные, более медленные, другие драйверы), значения получались завышенными или скакали (например, 1300 Гц вместо 1000 Гц). Теперь дополнительно считается число отчётов за интервал времени, а результат округляется до обычной частоты (125/250/500/1000/2000/4000/8000 Гц).
- Исправлено: графические планшеты, сенсорные экраны, удалённый рабочий стол/Parsec, виртуальные машины и искусственный ввод (макросы, ПО мыши, Steam Input) больше не искажают измерение.
- Исправлено: измерение мыши больше не зависает, если кнопку мыши отпустили над окном администратора или в окне UAC.
- Исправлено: идентификатор производителя/модели (VID:PID) Bluetooth-мышей отображается правильно.
- Исправлено: обновление на других ПК. Если в Windows нет корневых сертификатов или прокси блокирует соединение, TimeTaskTweak загружает через встроенный в Windows curl. Если API GitHub заблокирован или перегружен, последняя версия определяется через обычную страницу релизов. Если установщику нужны права администратора, Windows теперь спрашивает, а обновление не обрывается молча.
- Исправлено: сообщения обновления («последняя версия», ошибки) теперь показываются окном с понятной причиной. Раньше было только уведомление Windows, которое при выключенных уведомлениях никто не видел.
- Исправлено: список твиков прокручивается на любом экране. Высота подстраивается под экран, масштаб (125/150 %) и второй монитор, окно остаётся полностью видимым. Полоса прокрутки шире и заметнее.
- Исправлено: переключатели показывают верное состояние в Windows на других языках (схема питания, dynamic tick). Зависший powercfg/bcdedit больше не блокирует переключатели.
- Быстрее: распознавание игр и Game Boost читают список процессов напрямую, а не запускают tasklist каждые несколько секунд. Без Afterburner температура GPU берётся прямо из драйвера NVIDIA, а не через nvidia-smi (это могло вызывать короткие подтормаживания в играх). Окно перерисовывается только при изменении значений.
- Исправлено: частота опроса клавиатуры. Раньше в основном измерялась скорость набора (часто 125-250 Гц для любой клавиатуры). Теперь ищется такт, на который приходятся события клавиш; автоповтор, искусственный ввод и служебные клавиши некоторых ноутбуков больше не учитываются. Пока частота не определена точно, перед значением стоит «≥». Совет: нажимайте две клавиши как можно одновременнее.
- Исправлено: список твиков больше не сдвигается после нажатия на переключатель, следующий клик снова попадает в нужную строку. «Разрешение таймера 0,5 мс» больше не выключается молча после перезагрузки, фоновый процесс запускается снова.
- Исправлено: значки хорошо различимы. Кнопки вверху (инструменты, настройки, обновления, закрыть) и шестерёнки у твиков теперь рисуются самой программой, а не символами шрифта. Раньше, в зависимости от ПК, они обрезались, были крошечными или выглядели как цветной квадрат. Выпадающие списки и числовые поля в настройках снова показывают стрелки, значок перезагрузки ↻ стал крупнее и заметнее.

## V6.6
[de]
- Fix: Wallpaper Engine wird nicht mehr als Spiel erkannt. Das Ingame-Overlay springt nicht mehr an, das große Fenster wird nicht mehr ausgeblendet, FPS/Ping beziehen sich nicht mehr auf den Hintergrund, und der Spielmodus startet nicht wegen Wallpaper Engine. Erkannt werden alle Wallpaper-Engine-Programme (auch Web-, Video- und Anwendungs-Hintergründe, die Wallpaper Engine startet).
- Fix: SoundID Reference (Sonarworks) wird ebenfalls nicht mehr als Spiel bzw. als FPS-Quelle erkannt.
[en]
- Fix: Wallpaper Engine is no longer detected as a game. The in-game overlay no longer pops up, the main window no longer hides, FPS/ping no longer refer to the wallpaper, and game mode no longer starts because of Wallpaper Engine. All Wallpaper Engine programs are recognized (including web, video and application wallpapers it starts).
- Fix: SoundID Reference (Sonarworks) is no longer detected as a game or FPS source either.
[ru]
- Исправлено: Wallpaper Engine больше не определяется как игра. Внутриигровой оверлей больше не появляется, главное окно не скрывается, FPS/пинг не относятся к обоям, а игровой режим не запускается из-за Wallpaper Engine. Распознаются все программы Wallpaper Engine (включая веб-, видео- и программные обои, которые он запускает).
- Исправлено: SoundID Reference (Sonarworks) также больше не определяется как игра или источник FPS.

## V6.5
[de]
- Enthält auch alle Neuerungen aus V6.4 (Spielmodus, Latenz-Verlauf, Profil-Export/Import, Apex/Overwatch 2/R6 Siege, Tweak-Sicherung).
- Neu: Ingame-Overlay wie bei NVIDIA: Startet ein Spiel, wird das große Fenster ausgeblendet und ein kleines Overlay in einer Ecke deiner Wahl eingeblendet – Standard (FPS, Ping, Maus) oder Erweitert (alle gewählten Werte inkl. Afterburner). Ein/aus per Hotkey (Strg+Umschalt+F9). Kein Eingriff ins Spiel, funktioniert bei Fenster- und randlosem Vollbild.
- Neu: FPS, 1%-Lows und Ø im Overlay (aus RivaTuner/MSI Afterburner), mit Warnung bei FPS-Einbrüchen.
- Neu: Temperatur-Warnung für GPU und CPU mit einstellbaren Grenzen.
- Neu: Hotkeys für großes Fenster, Ingame-Overlay, Spielmodus und bis zu 3 Setting-Locker-Profile.
- Neu: Sensitivity-Umrechner (CS2, VALORANT, Fortnite, Apex, Overwatch 2, CoD/Warzone, R6 Siege) mit cm/360°.
- Neu: Netzwerk-Check: Ping, Paketverlust und Jitter zu den Rechenzentren der Spieleserver, mit Ampel-Bewertung.
- Neu: Gaming-Einstellungen mit einem Klick (Windows-Spielmodus, Höchstleistung, Game-DVR aus, Hintergrund-Apps aus, Spielmodus) – mit „Rückgängig“.
- Neu: Overlay-Design: Position, Größe, Deckkraft, Farben und welche Werte angezeigt werden.
- Neu: Setting-Locker-Profile als Text-Code teilen (z. B. über Discord), ohne Server.
- Fix: Ingame-Overlay bleibt jetzt auch über Spielen, die sich selbst ständig „immer im Vordergrund“ setzen.
- Fix: Setting Locker: Die automatische Sicherung vor dem Anwenden schlug still fehl, wenn eine gesperrte (schreibgeschützte) Fortnite-Datei im Profil lag.
- Fix: Energieplan „Ultimative Leistung“ wird als Höchstleistung erkannt (vorher Fehler bei den Gaming-Einstellungen).
- Fix: Netzwerk-Check zeigt alle Spalten ohne Scrollen.
- Fix: Temperatur: Bei Prozessor-Grafik plus Grafikkarte wird jetzt die Grafikkarte gemessen, und die CPU-Temperatur aus Afterburner wird angezeigt.
- Neu: Einrichtung von MSI Afterburner + RivaTuner bei der Installation (oder später im Programm): TimeTaskTweak öffnet die offizielle MSI-Seite, führt Schritt für Schritt durch das Setup (RivaTuner angehakt lassen), erkennt die fertige Installation und richtet den automatischen Start ohne Windows-Abfrage ein. Ein automatischer Download ist nicht möglich, weil der MSI-Server direkte Downloads blockiert.
- Fix: Geführte Afterburner-Einrichtung zeigt den letzten Schritt als erledigt, den Text vollständig und meldet ehrlich, wenn RivaTuner fehlt.
[en]
- Also includes everything from V6.4 (game mode, latency history, profile export/import, Apex/Overwatch 2/R6 Siege, tweak backup).
- New: in-game overlay like NVIDIA's: when a game starts, the main window hides and a small overlay appears in a corner of your choice – standard (FPS, ping, mouse) or extended (all chosen values incl. Afterburner). Toggle with a hotkey (Ctrl+Shift+F9). Does not touch the game; works in windowed and borderless fullscreen.
- New: FPS, 1% lows and average in the overlay (from RivaTuner/MSI Afterburner), with a warning on FPS drops.
- New: temperature warning for GPU and CPU with adjustable limits.
- New: hotkeys for the main window, in-game overlay, game mode and up to 3 Setting Locker profiles.
- New: sensitivity converter (CS2, VALORANT, Fortnite, Apex, Overwatch 2, CoD/Warzone, R6 Siege) with cm/360°.
- New: network check: ping, packet loss and jitter to the game server data centers, with a traffic-light rating.
- New: one-click gaming settings (Windows Game Mode, high performance, Game DVR off, background apps off, game mode) – with "Undo".
- New: overlay design: position, size, opacity, colors and which values are shown.
- New: share Setting Locker profiles as a text code (e.g. via Discord), no server needed.
- Fix: the in-game overlay now stays above games that keep setting themselves "always on top".
- Fix: Setting Locker: the automatic backup before applying silently failed when a locked (read-only) Fortnite file was in the profile.
- Fix: the "Ultimate Performance" power plan is recognised as high performance (gaming settings showed an error before).
- Fix: the network check shows all columns without scrolling.
- Fix: temperature: with integrated graphics plus a graphics card, the graphics card is now measured, and the CPU temperature from Afterburner is shown.
- New: setup of MSI Afterburner + RivaTuner during installation (or later in the program): TimeTaskTweak opens the official MSI page, guides you step by step through the setup (keep RivaTuner ticked), detects the finished installation and sets up the automatic start without the Windows prompt. An automatic download is not possible because the MSI server blocks direct downloads.
[ru]
- Также включает всё из V6.4 (игровой режим, история задержек, экспорт/импорт профилей, Apex/Overwatch 2/R6 Siege, резервная копия твиков).
- Новое: игровой оверлей как у NVIDIA: при запуске игры главное окно скрывается, а в выбранном углу появляется маленький оверлей – стандартный (FPS, пинг, мышь) или расширенный (все выбранные значения, вкл. Afterburner). Вкл/выкл горячей клавишей (Ctrl+Shift+F9). Не вмешивается в игру; работает в оконном и безрамочном режиме.
- Новое: FPS, 1% low и среднее в оверлее (из RivaTuner/MSI Afterburner) с предупреждением о просадках.
- Новое: предупреждение о температуре GPU и CPU с настраиваемыми порогами.
- Новое: горячие клавиши для главного окна, игрового оверлея, игрового режима и до 3 профилей Setting Locker.
- Новое: конвертер чувствительности (CS2, VALORANT, Fortnite, Apex, Overwatch 2, CoD/Warzone, R6 Siege) с см/360°.
- Новое: проверка сети: пинг, потери и джиттер до дата-центров игровых серверов с оценкой-светофором.
- Новое: игровые настройки в один клик (игровой режим Windows, высокая производительность, Game DVR выкл., фоновые приложения выкл., игровой режим) – с «Отменить».
- Новое: оформление оверлея: положение, размер, прозрачность, цвета и отображаемые значения.
- Новое: делитесь профилями Setting Locker текстовым кодом (например, в Discord), без сервера.
- Исправлено: игровой оверлей теперь остаётся поверх игр, которые постоянно ставят себя «поверх всех окон».
- Исправлено: Setting Locker: автоматическая копия перед применением не создавалась, если в профиле был защищённый от записи файл Fortnite.
- Исправлено: схема питания «Максимальная производительность» распознаётся как высокая производительность.
- Исправлено: проверка сети показывает все столбцы без прокрутки.
- Исправлено: температура: при встроенной графике и видеокарте теперь измеряется видеокарта, а температура CPU из Afterburner отображается.
- Новое: установка MSI Afterburner + RivaTuner при установке программы (или позже): TimeTaskTweak открывает официальную страницу MSI, проводит по шагам через установщик (оставьте RivaTuner отмеченным), распознаёт завершённую установку и настраивает автозапуск без запроса Windows. Автоматическая загрузка невозможна, так как сервер MSI блокирует прямые загрузки.

## V6.4
[de]
- Neu: Spielmodus (Tweaks › Spielmodus, ⚙ für die Liste): Solange ein Spiel läuft, bekommen Hintergrundprogramme (OneDrive, Browser, Spotify, Launcher …) eine niedrigere Priorität. Nach dem Spiel wird alles automatisch zurückgesetzt. Nichts wird beendet.
- Neu: Latenz-Verlauf (📈 im Overlay): Maus, Tastatur und Ping der letzten 5–60 Minuten als Diagramm, Ausreißer rot markiert, Export als CSV.
- Neu: Setting Locker – Profile als Datei exportieren und importieren (z. B. zum Teilen mit Freunden).
- Neu: Setting Locker unterstützt jetzt auch Apex Legends, Overwatch 2 und Rainbow Six Siege (automatische Erkennung; Hinweise, wo die Cloud Werte überschreiben kann).
- Neu: Alle Tweaks mit einem Klick sichern (💾) und wiederherstellen (↺). Sicherungen liegen unter Dokumente\TimeTaskTweak\Tweak-Backups.
[en]
- New: Game mode (Tweaks › Game mode, ⚙ for the list): while a game is running, background programs (OneDrive, browsers, Spotify, launchers …) get a lower priority. Everything is restored automatically after the game. Nothing is closed.
- New: Latency history (📈 in the overlay): mouse, keyboard and ping of the last 5–60 minutes as a chart, spikes marked red, CSV export.
- New: Setting Locker – export and import profiles as a file (e.g. to share with friends).
- New: Setting Locker now also supports Apex Legends, Overwatch 2 and Rainbow Six Siege (auto-detect; notes where the cloud may overwrite values).
- New: back up (💾) and restore (↺) all tweaks with one click. Backups are stored in Documents\TimeTaskTweak\Tweak-Backups.
[ru]
- Новое: Игровой режим (Твики › Игровой режим, ⚙ для списка): пока запущена игра, фоновые программы (OneDrive, браузеры, Spotify, лаунчеры …) получают пониженный приоритет. После игры всё автоматически возвращается. Ничего не закрывается.
- Новое: История задержек (📈 в оверлее): мышь, клавиатура и пинг за последние 5–60 минут в виде графика, выбросы отмечены красным, экспорт в CSV.
- Новое: Setting Locker – экспорт и импорт профилей в файл (например, чтобы поделиться с друзьями).
- Новое: Setting Locker теперь поддерживает Apex Legends, Overwatch 2 и Rainbow Six Siege (автоопределение; подсказки, где облако может перезаписать значения).
- Новое: сохранение (💾) и восстановление (↺) всех твиков одним кликом. Резервные копии лежат в Документы\TimeTaskTweak\Tweak-Backups.

## V6.3
[de]
- Neu: Setting Locker (Tweaks › 🔒 Setting Locker): Grafik-Einstellungen und Tastenbelegung für Fortnite, Counter-Strike 2, VALORANT und Call of Duty: Warzone als Profile speichern und mit einem Klick wechseln. Vor jedem Anwenden wird der aktuelle Stand automatisch gesichert. Installierte Spiele und ihre Einstellungen (Auflösung, FPS-Limit, Grafikstufen, Empfindlichkeit, Tastenbelegung) werden automatisch erkannt und angezeigt. Fortnite: Maus und Tasten lassen sich per Sperre (Experiment) gegen das Überschreiben aus dem Epic-Konto schützen.
[en]
- New: Setting Locker (Tweaks › 🔒 Setting Locker): save graphics settings and keybinds for Fortnite, Counter-Strike 2, VALORANT and Call of Duty: Warzone as profiles and switch with one click. The current state is backed up automatically before every apply. Installed games and their settings (resolution, FPS limit, quality levels, sensitivity, keybinds) are detected and shown automatically. Fortnite: mouse and keybinds can be protected from being overwritten by your Epic account with a lock (experiment).
[ru]
- Новое: Setting Locker (Твики › 🔒 Setting Locker): сохраняйте настройки графики и раскладку для Fortnite, Counter-Strike 2, VALORANT и Call of Duty: Warzone как профили и переключайтесь одним кликом. Перед каждым применением текущее состояние сохраняется автоматически. Установленные игры и их настройки (разрешение, лимит FPS, качество графики, чувствительность, раскладка) определяются и показываются автоматически. Fortnite: мышь и клавиши можно защитить от перезаписи из аккаунта Epic блокировкой (эксперимент).

## V6.2
[de]
- Neu: MSI-Afterburner-Werte im Overlay (GPU-Temperatur, Auslastung, Takt, VRAM, Lüfter, Power, FPS, CPU). Einschalten unter Tweaks › MSI Afterburner.
- Neu: Afterburner-Einstellungen (⚙ unter Tweaks › MSI Afterburner): Afterburner mit TimeTaskTweak starten und ein Afterburner-Profil (1–5) bei jedem Start anwenden.
- Installer: Eine bereits installierte Version wird vor der Installation automatisch deinstalliert (deine Tweaks bleiben erhalten).
[en]
- New: MSI Afterburner values in the overlay (GPU temperature, usage, clock, VRAM, fan, power, FPS, CPU). Turn on under Tweaks › MSI Afterburner.
- New: Afterburner settings (⚙ under Tweaks › MSI Afterburner): start Afterburner with TimeTaskTweak and apply an Afterburner profile (1–5) on every start.
- Installer: an already installed version is uninstalled automatically before installing (your tweaks are kept).
[ru]
- Новое: значения MSI Afterburner в оверлее (температура, загрузка и частота GPU, видеопамять, вентилятор, мощность, FPS, CPU). Включается в Твики › MSI Afterburner.
- Новое: настройки Afterburner (⚙ в Твики › MSI Afterburner): запуск Afterburner вместе с TimeTaskTweak и применение профиля Afterburner (1–5) при каждом запуске.
- Установщик: уже установленная версия автоматически удаляется перед установкой (ваши твики сохраняются).

## V6.1
[de]
- Neu: Update über GitHub – das Programm sucht beim Start nach neuen Versionen und zeigt die Patch Notes.
- Neu: Läuft im Hintergrund (Symbol im Infobereich), ✕ blendet das Overlay nur aus.
- Maus: Messung als Gesamtgerät, Tastendrücke verfälschen die Polling-Rate nicht mehr.
- Tastatur: Polling-Rate als Gesamtgerät, Anzeige der Verbindungsart und Abfrage-Verzögerung.
[en]
- New: updates via GitHub – the program checks for new versions on start and shows the patch notes.
- New: runs in the background (system tray icon); ✕ only hides the overlay.
- Mouse: measured as a whole device; button presses no longer distort the polling rate.
- Keyboard: polling rate as a whole device, shows connection type and polling delay.
[ru]
- Новое: обновление через GitHub – программа проверяет новые версии при запуске и показывает список изменений.
- Новое: работа в фоне (значок в области уведомлений), ✕ только скрывает оверлей.
- Мышь: измерение для устройства целиком, нажатия кнопок больше не искажают частоту опроса.
- Клавиатура: частота опроса для всего устройства, показ типа подключения и задержки опроса.

## V6.0
[de]
- Erste Veröffentlichung.
[en]
- First release.
[ru]
- Первый выпуск.
