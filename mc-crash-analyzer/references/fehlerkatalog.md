# Fehlerkatalog

Für das Lesen von Logs ohne Skript. ID = Kennung im Skript-Output.

| ID | Woran man es erkennt | Ursache | Lösung |
|---|---|---|---|
| JAVA_TOO_OLD | `UnsupportedClassVersionError … class file version 69.0 … up to 65.0` | Java zu alt | Java nach Tabelle unten installieren/auswählen |
| JAVA_MISMATCH | Java-Version im Crash-Report kleiner als nötig | Falsche Java im Launcher | Java im Launcher umstellen |
| MOD_MISSING_DEP | Fabric: `requires … of X, which is missing` | Abhängigkeit fehlt (oft fabric-api) | Fehlende Mod installieren |
| MOD_WRONG_VERSION | Fabric: `but only the wrong version is present` | Versionen passen nicht | Updaten oder downgraden |
| MOD_INCOMPATIBLE | Fabric: `is incompatible with` | Mods schließen sich aus | Eine davon entfernen |
| FORGE_DEP | `Mod ID: 'x', Requested by: 'y', … Actual version: '[MISSING]'` | Forge/NeoForge-Abhängigkeit fehlt/falsch | Installieren/aktualisieren |
| DUPLICATE_MOD | `Found duplicate mods`, `DuplicateModsFoundException` | Mod doppelt im Ordner | Ältere Datei löschen |
| MIXIN_FAIL | `Mixin apply … failed`, `InvalidInjectionException`, `MixinTransformerError` | Mod für andere MC-Version oder Kollision | Mod aktualisieren oder testweise entfernen |
| WRONG_LOADER / WRONG_MC_VERSION | Hinweise auf Forge-Mod in Fabric (oder umgekehrt), `requires … minecraft` | Falsche Datei geladen | Richtige Loader-/MC-Version laden |
| OUT_OF_MEMORY | `OutOfMemoryError`, `Could not reserve enough space` | Zu wenig RAM | RAM im Launcher erhöhen (max. ~Hälfte des PC-RAMs) |
| GPU_DRIVER | `EXCEPTION_ACCESS_VIOLATION` + `atio6axx`/`nvoglv64`/`ig…icd64` | Grafiktreiber | Treiber vom Hersteller, GPU auf „Hohe Leistung“, Shader aus |
| OPENGL_MISSING | `Pixel format not accelerated`, `GLFW error 65542` | Kein richtiger Treiber / Remote-Desktop | Herstellertreiber installieren |
| JVM_CRASH | hs_err-Datei ohne Treiber-Bezug | Natives Problem | Overlays aus, Java neu, Treiber |
| CONFIG_CORRUPT | `ParsingException`, `Failed loading config file` | Config beschädigt | Datei im config-Ordner löschen |
| CORRUPT_JAR | `ZipException`, `invalid LOC header` | Kaputter Download | Neu herunterladen |
| TICKING | `Description: Ticking entity/block entity` | Objekt in der Welt crasht | Backup, Mod updaten, Objekt entfernen |
| OPTIFINE_CONFLICT | OptiFine/OptiFabric + Sodium/Iris | Inkompatibel | Sodium + Iris statt OptiFine |
| FILE_ACCESS | `AccessDeniedException` | Antivirus/OneDrive/Prozess sperrt | Prozess beenden, Ordner ausnehmen |
| PORT_IN_USE | `FAILED TO BIND TO PORT` | Server läuft schon | Alten Prozess beenden / Port ändern |
| EULA | `You need to agree to the EULA` | EULA nicht bestätigt | `eula=true` in eula.txt |

## Java nach Minecraft-Version (Stand Nov. 2026)

| Minecraft | Mindest-Java |
|---|---|
| bis 1.16.5 | 8 |
| 1.17.x | 16 |
| 1.18 – 1.20.4 | 17 |
| 1.20.5 – 1.21.x | 21 |
| 26.1 und neuer | 25 |

Class-File-Version → Java: 52 = 8 · 55 = 11 · 60 = 16 · 61 = 17 · 65 = 21 · 69 = 25

## Erste Fehlermeldung finden
Im Crash-Report steht sie direkt unter `Description:`. In `latest.log` nach der ersten Zeile mit `ERROR` oder `Exception` suchen und die `Caused by:`-Kette nach unten lesen. Die **letzte** `Caused by:`-Zeile ist meist die eigentliche Ursache.
