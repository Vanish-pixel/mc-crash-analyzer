---
name: mc-crash-analyzer
description: Diagnose Minecraft Java Edition crashes and launch failures from crash reports, latest.log, hs_err_pid files or launcher logs (Fabric, Quilt, Forge, NeoForge, vanilla, any launcher) and explain the fix in plain language, with personal data redacted. Use when someone pastes or uploads a Minecraft crash report or log, says Minecraft crashes, won't start, closes on launch, shows "exit code 1", or asks which mod causes a crash. Works in German and English.
---

# mc-crash-analyzer

Findet die wahrscheinlichste Ursache eines Minecraft-Absturzes und erklärt die Lösung so, dass auch Spieler ohne Technikwissen sie umsetzen können. Gedacht für Spieler, Server-Admins und Support-Teams von Launchern und Modpacks.

## Ablauf

1. **Logs besorgen.** Am besten der neueste Crash-Report **und** `latest.log`. Bei einem Absturz ohne Crash-Report auch `hs_err_pid*.log` und das Launcher-Log. Wo die Dateien liegen: `references/log-pfade.md`. Fehlt etwas, frag gezielt nach genau dieser Datei, statt „schick mal Logs“.
2. **Analysieren:**
   ```bash
   python3 scripts/analyze.py crash-report.txt latest.log          # Deutsch
   python3 scripts/analyze.py crash-report.txt --lang en           # Englisch
   python3 scripts/analyze.py <instanz-ordner>/                    # nimmt die neuesten Logs automatisch
   ```
   Ohne Python/Shell: Die Logs selbst lesen und mit `references/fehlerkatalog.md` abgleichen. Die Regeln dort entsprechen dem Skript.
3. **Ergebnis prüfen, nicht blind übernehmen.** Das Skript ist musterbasiert. Lies die erste echte Fehlermeldung im Log (meist die erste `Exception`/`Error` mit `Caused by:` darunter) und prüfe, ob die Diagnose dazu passt. Bei mehreren Ursachen: die zuerst auftretende zählt, Folgefehler ignorieren.
4. **Antworten** in der Sprache des Nutzers, kurz und in dieser Reihenfolge:
   - **Was ist passiert** (ein Satz, ohne Fachchinesisch)
   - **Lösung** als nummerierte Schritte mit konkreten Namen: welche Mod, welche Version, welcher Ordner, welche Einstellung
   - **Wenn das nicht hilft:** der nächste Schritt (z. B. Mod testweise entfernen, Halbierungsmethode)
5. **Unklare Fälle:** Halbierungsmethode vorschlagen. Die Hälfte der Mods raus, testen, dann in der fehlerhaften Hälfte weiter halbieren. Vorher ein Backup von Welt und Instanz anlegen.

## Datenschutz
Logs enthalten Nutzernamen, Windows-Benutzerpfade, Session-Tokens, IP-Adressen und UUIDs. Das Skript schwärzt sie in jeder Ausgabe. Wer Logs öffentlich teilen will (Discord, Forum, GitHub-Issue), nutzt:
```bash
python3 scripts/analyze.py latest.log --redact-only > latest-geschwaerzt.log
```
Zitierst du Logzeilen in deiner Antwort, nimm sie aus der geschwärzten Fassung. Bitte Nutzer nie um ihr Passwort, ihren Access-Token oder Zugriff auf ihren Account.

## Was der Skill erkennt
Falsche Java-Version (inkl. Java 25 für Minecraft 26.x), fehlende oder falsche Mod-Abhängigkeiten (Fabric/Quilt und Forge/NeoForge), inkompatible Mods, doppelte Mods, Mixin-Fehler, Mods für den falschen Loader oder die falsche Minecraft-Version, zu wenig RAM, Grafiktreiber-Abstürze (AMD, NVIDIA, Intel), fehlendes OpenGL, JVM-Abstürze, kaputte Config-Dateien, beschädigte Mod-Downloads, „Ticking entity“-Weltfehler, OptiFine-Konflikte, Dateizugriffsprobleme sowie Server-Fehler (Port belegt, EULA). Dazu listet er verdächtige Mods aus dem Stacktrace.

## Grenzen
- Er nennt die **wahrscheinlichste** Ursache, keine Garantie. Bei exotischen Fehlern hilft nur Lesen und Halbieren.
- Er ändert nichts am System. Mods löschen, Treiber installieren und Welten reparieren erledigt der Nutzer, vorher immer mit Backup.
- Bei Weltschäden („Ticking entity“) zuerst ein Backup. Werkzeuge wie MCA Selector oder NBTExplorer nur mit Kopie der Welt benutzen.
