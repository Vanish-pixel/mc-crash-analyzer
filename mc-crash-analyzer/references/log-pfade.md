# Wo liegen die Logs?

In jedem Spielordner (bei Launchern mit Instanzen: im Instanzordner):

| Datei | Ordner | Wann wichtig |
|---|---|---|
| `crash-JJJJ-MM-TT_hh.mm.ss-client.txt` / `-server.txt` | `crash-reports/` | Minecraft hat einen Crash-Report geschrieben |
| `latest.log` | `logs/` | Immer. Enthält Startfehler, Mod-Abhängigkeiten, Mixin-Fehler |
| `debug.log` | `logs/` | Forge/NeoForge, ausführlicher als latest.log |
| `hs_err_pid<Zahl>.log` | Spielordner selbst | Java ist hart abgestürzt (Treiber, RAM, native Bibliotheken) |
| Launcher-Log | siehe unten | Spiel startet gar nicht, „Exit Code 1“ ohne Crash-Report |

Ältere Logs liegen als `.log.gz` im selben Ordner; das Skript kann sie direkt lesen.

## Standard-Spielordner

| Launcher | Windows | macOS | Linux |
|---|---|---|---|
| Offizieller Launcher | `%APPDATA%\.minecraft` | `~/Library/Application Support/minecraft` | `~/.minecraft` |
| Prism Launcher | `%APPDATA%\PrismLauncher\instances\<Instanz>\minecraft` | `~/Library/Application Support/PrismLauncher/instances/…` | `~/.local/share/PrismLauncher/instances/…` |
| Modrinth App | `%APPDATA%\ModrinthApp\profiles\<Profil>` | `~/Library/Application Support/ModrinthApp/profiles/…` | `~/.local/share/ModrinthApp/profiles/…` |
| CurseForge | `Dokumente\curseforge\minecraft\Instances\<Instanz>` (Standard, kann geändert sein) | — | — |

Der schnellste Weg ist fast immer die Launcher-Oberfläche: Bei der Instanz gibt es meist „Ordner öffnen“ bzw. „Open folder“ oder „Logs“. Bei anderen Launchern, auch NoRisk Client, in den Einstellungen der Instanz bzw. des Profils nach „Ordner öffnen“ oder „Logs“ suchen.

`%APPDATA%` öffnen: Windows-Taste + R → `%APPDATA%` eingeben → Enter.

## Logs teilen
Erst schwärzen (`analyze.py <datei> --redact-only`), dann z. B. über [mclo.gs](https://mclo.gs) als Link teilen statt als Screenshot.
