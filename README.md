# mc-crash-analyzer

> 🇬🇧 **English summary below** · Claude skill that diagnoses Minecraft crashes (Fabric, Forge, NeoForge, Quilt) and explains the fix – offline, logs redacted

**Minecraft stürzt ab? Crash-Report reinwerfen, Ursache und Lösung bekommen.** Ein Agent-Skill für Claude (und andere KI-Agents), der Crash-Reports und Logs liest, die wahrscheinlichste Ursache findet und die Lösung so erklärt, dass jeder sie umsetzen kann. Persönliche Daten werden dabei automatisch geschwärzt.

```
## Minecraft-Crash-Analyse

Umgebung: Minecraft 1.21.1 · Loader Fabric 0.16.9

🔴 Wahrscheinliche Ursache: Fehlende Abhängigkeit: fabric-api (benötigt von Mod Menu)
Mod Menu funktioniert nur, wenn fabric-api ebenfalls installiert ist.
➡️ Lösung: fabric-api in passender Version für Minecraft 1.21.1 herunterladen und in den mods-Ordner legen.

🔴 Wahrscheinliche Ursache: Falsche Version: Iris braucht sodium 0.6.0 or later (vorhanden: 0.5.11+mc1.21)
➡️ Lösung: sodium auf die geforderte Version aktualisieren …
```

## Was er erkennt

| | |
|---|---|
| **Java** | Falsche Java-Version, inklusive Java 25 für Minecraft 26.x |
| **Mods** | Fehlende/falsche Abhängigkeiten (Fabric, Quilt, Forge, NeoForge), Inkompatibilitäten, doppelte Mods, Mixin-Fehler, falscher Loader, falsche MC-Version, kaputte Downloads, OptiFine-Konflikte |
| **System** | Zu wenig RAM, Grafiktreiber-Abstürze (AMD, NVIDIA, Intel), fehlendes OpenGL, JVM-Abstürze (hs_err), gesperrte Dateien |
| **Welt & Config** | „Ticking entity“ mit Position, kaputte Config-Dateien |
| **Server** | Port belegt, EULA |
| **Extra** | Verdächtige Mods aus dem Stacktrace, Umgebung (MC, Loader, Java, GPU, RAM, Launcher) |

## Datenschutz

Läuft komplett lokal, nichts wird hochgeladen. Nutzernamen, Windows-Benutzerpfade, Access-Tokens, IP-Adressen, UUIDs und E-Mails werden in jeder Ausgabe geschwärzt. Zum öffentlichen Teilen von Logs:
```bash
python3 mc-crash-analyzer/scripts/analyze.py latest.log --redact-only > latest-geschwaerzt.log
```

## Installation

**Claude Code**
```bash
git clone https://github.com/Vanish-pixel/mc-crash-analyzer.git
cp -r mc-crash-analyzer/mc-crash-analyzer ~/.claude/skills/
```

**Claude.ai / Claude App**: Ordner `mc-crash-analyzer/` als ZIP in den Claude-Einstellungen bei den Skills hochladen.

Keine Abhängigkeiten, nur Python 3.9+.

## Nutzung

> „Mein Minecraft crasht beim Start, hier ist der Crash-Report.“

> „Welche Mod verursacht diesen Absturz?“ *(latest.log anhängen)*

### Ohne KI
```bash
python3 mc-crash-analyzer/scripts/analyze.py crash-2026-11-29_14.03.22-client.txt
python3 mc-crash-analyzer/scripts/analyze.py latest.log hs_err_pid1234.log --lang en
python3 mc-crash-analyzer/scripts/analyze.py ~/.minecraft/          # neueste Logs automatisch
python3 mc-crash-analyzer/scripts/analyze.py crash.txt --json
```

### Für Support-Teams
Ideal für Discord-Supportkanäle von Servern, Modpacks und Launchern: Log rein, geschwärzte Diagnose raus. Die Kennungen (`MOD_MISSING_DEP`, `GPU_DRIVER` …) eignen sich für Textbausteine und Statistiken.

## Tests
```bash
python3 tests/test_analyze.py
```

## Mitmachen

Neue Fehlermuster sind willkommen! Bitte mit einem **geschwärzten** Beispiel-Log in `tests/logs/` und einem Eintrag in `tests/test_analyze.py`.

## English

**mc-crash-analyzer** is an Agent Skill for Claude (and other agents that read `SKILL.md`) that diagnoses Minecraft Java Edition crashes from crash reports, `latest.log`, `hs_err_pid` files and launcher logs. It detects wrong Java versions (incl. Java 25 for 26.x), missing/incompatible mods on Fabric, Quilt, Forge and NeoForge, mixin failures, duplicate mods, out-of-memory, GPU driver crashes, corrupted configs, ticking-entity world crashes and common server errors – and explains the fix in plain German or English. Zero dependencies, fully offline, and it redacts usernames, tokens, IPs and UUIDs.

Keywords: Claude skill, agent skill, Minecraft crash, crash report analyzer, Fabric, Forge, NeoForge, modpack support, exit code 1, mod conflict.

Unabhängiges Projekt, nicht verbunden mit Mojang, Microsoft oder Anthropic. Minecraft ist eine Marke von Mojang AB.

## Lizenz

MIT © 2026 Vanish-pixel
