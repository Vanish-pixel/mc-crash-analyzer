#!/usr/bin/env python3
"""mc-crash-analyzer · Minecraft-Crashes verstehen und beheben.

    python3 analyze.py crash-2026-11-29_14.03.22-client.txt
    python3 analyze.py latest.log hs_err_pid1234.log          # mehrere Dateien zusammen
    python3 analyze.py logs/ --lang en                         # ganzer Ordner
    python3 analyze.py crash.txt --json                        # maschinenlesbar
    python3 analyze.py crash.txt --redact-only > teilbar.txt   # nur schwärzen, zum Teilen

Keine Abhängigkeiten (Python 3.9+). Läuft komplett offline, lädt nichts hoch.
Liest Crash-Reports, latest.log/debug.log, hs_err_pid*.log und Launcher-Logs von
Vanilla, Fabric, Quilt, Forge und NeoForge.

Ohne Gewähr: Die Diagnose ist musterbasiert und nennt die WAHRSCHEINLICHSTE Ursache.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

# ---------------------------------------------------------------- Java-Versionen
CLASS_TO_JAVA = {52: 8, 53: 9, 54: 10, 55: 11, 56: 12, 57: 13, 58: 14, 59: 15, 60: 16,
                 61: 17, 62: 18, 63: 19, 64: 20, 65: 21, 66: 22, 67: 23, 68: 24, 69: 25, 70: 26}


def java_for_mc(mc: str | None) -> int | None:
    """Mindest-Java für eine Minecraft-Version (Stand Nov. 2026)."""
    if not mc:
        return None
    m = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?", mc)
    if not m:
        return None
    a, b, c = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if a >= 26:                       # neues Jahres-Schema, ab 26.1
        return 25
    if a == 1:
        if b >= 21 or (b == 20 and c >= 5):
            return 21
        if b >= 18:
            return 17
        if b == 17:
            return 16
        return 8
    return None


# ---------------------------------------------------------------- Datenmodell
@dataclass
class Finding:
    id: str
    severity: str                     # "ursache" | "verdacht" | "hinweis"
    title: dict
    detail: dict
    fix: dict
    evidence: list = field(default_factory=list)
    mods: list = field(default_factory=list)


@dataclass
class Report:
    files: list
    minecraft: str | None = None
    loader: str | None = None
    loader_version: str | None = None
    java: str | None = None
    os: str | None = None
    gpu: str | None = None
    memory: str | None = None
    launcher: str | None = None
    mod_count: int | None = None
    description: str | None = None
    exception: str | None = None
    suspects: list = field(default_factory=list)
    findings: list = field(default_factory=list)


# ---------------------------------------------------------------- Schwärzen
REDACT = [
    (re.compile(r"(--(?:accessToken|session|xuid|clientId|uuid),?\s*)[^,\s\]]+"), r"\1<REDACTED>"),
    (re.compile(r"(?i)((?:access|refresh|session|auth)[_-]?token[\"'=:\s]+)[A-Za-z0-9._\-]{12,}"), r"\1<REDACTED>"),
    (re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}"), "<JWT>"),
    (re.compile(r"(?i)([A-Z]:\\Users\\)[^\\/\s,\]]+"), r"\1<USER>"),
    (re.compile(r"(/(?:home|Users)/)[^/\s,\]]+"), r"\1<USER>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<UUID>"),
    (re.compile(r"(?<![\w.\-])(?:\d{1,3}\.){3}\d{1,3}(?![\w\-]|\.\w)"), lambda m: m.group(0) if m.group(0).startswith(("127.", "0.0.0.0")) else "<IP>"),
    (re.compile(r"(?i)\b[\w.+-]+@(?:[\w-]+\.)+[a-z]{2,}\b"), "<EMAIL>"),
    (re.compile(r"(Setting user:\s*)\S+"), r"\1<PLAYER>"),
    (re.compile(r"(--username,?\s*)[^,\s\]]+"), r"\1<PLAYER>"),
]


def redact(text: str) -> str:
    for pat, rep in REDACT:
        text = pat.sub(rep, text)
    return text


# ---------------------------------------------------------------- Kontext auslesen
def grab(pattern: str, text: str, flags=re.M) -> str | None:
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else None


VANILLA_PKG = ("java.", "javax.", "jdk.", "sun.", "com.sun.", "net.minecraft.", "com.mojang.", "org.lwjgl.",
               "net.fabricmc.", "org.quiltmc.", "cpw.mods.", "net.minecraftforge.", "net.neoforged.",
               "org.spongepowered.", "it.unimi.", "io.netty.", "com.google.", "org.apache.", "org.slf4j.",
               "org.objectweb.", "kotlin.", "org.jetbrains.", "com.llamalad7.", "oshi.", "org.joml.",
               "MC-BOOTSTRAP", "TRANSFORMER/", "knot//", "LAYER ", "app//", "com.electronwill.")


def read_context(text: str, rep: Report) -> None:
    rep.minecraft = rep.minecraft or grab(r"Minecraft Version:\s*([\w.\-]+)", text) \
        or grab(r"Loading Minecraft ([\d.]+[\w.\-]*) with Fabric Loader", text) \
        or grab(r"--version,?\s*([\d.]+)", text) or grab(r"Minecraft Version ID:\s*([\w.\-]+)", text) \
        or grab(r"(?:Launching|Starting|Loading) Minecraft (\d+\.\d+(?:\.\d+)?)", text)
    fab = re.search(r"Loading Minecraft [\w.\-]+ with Fabric Loader ([\w.\-+]+)", text) or \
        re.search(r"fabricloader[\s:]+([\d][\w.\-+]*)", text)
    if "Quilt Loader" in text or "org.quiltmc" in text:
        rep.loader = rep.loader or "Quilt"
    if fab and not rep.loader:
        rep.loader, rep.loader_version = "Fabric", fab.group(1)
    if not rep.loader:
        neo = grab(r"(?:NeoForge|neoforge)[\s:-]+(?:version\s*)?(\d+\.\d+\.\d+[\w.\-]*)", text)
        forge = grab(r"(?:MinecraftForge v|Forge Mod Loader version |--fml\.forgeVersion,?\s*|Launched Version:\s*forge-)([\d.]+)", text)
        if neo:
            rep.loader, rep.loader_version = "NeoForge", neo
        elif forge or "net.minecraftforge" in text:
            rep.loader, rep.loader_version = "Forge", forge
    rep.java = rep.java or grab(r"Java Version:\s*([^\n]+)", text) or grab(r"Java is (?:OpenJDK|Java HotSpot)[^,]*, version ([\d._]+)", text) \
        or grab(r"JRE version: [^\(]*\(([\d._+]+)", text)
    rep.os = rep.os or grab(r"Operating System:\s*([^\n]+)", text) or grab(r"^OS:\s*([^\n]+)", text)
    rep.gpu = rep.gpu or grab(r"(?:Graphics card #0 name|GL Caps|Backend API|GL_RENDERER|OpenGL Renderer|Renderer):\s*([^\n]+)", text) \
        or grab(r"Graphics card #0 name:\s*([^\n]+)", text)
    rep.memory = rep.memory or grab(r"JVM Flags:[^\n]*?(-Xmx\S+)", text) or grab(r"(-Xmx\d+[MmGg])", text) \
        or grab(r"Memory:[^\n]*?up to [^\n]*?\(([\d]+ MiB)\)", text)
    rep.description = rep.description or grab(r"^Description:\s*([^\n]+)", text)
    if not rep.exception:
        m = re.search(r"^((?:[a-z][\w$]*\.)+[A-Z][\w$]*(?:Exception|Error|Throwable)[^\n]*)", text, re.M)
        rep.exception = m.group(1).strip()[:300] if m else None
    if "PrismLauncher" in text or "Prism Launcher" in text:
        rep.launcher = "Prism Launcher"
    elif "ModrinthApp" in text or "com.modrinth" in text or "theseus" in text.lower():
        rep.launcher = rep.launcher or "Modrinth App"
    elif re.search(r"norisk|NoRiskClient|nrc[-_]launcher", text, re.I):
        rep.launcher = rep.launcher or "NoRisk Client"
    elif "CurseForge" in text or "curseforge" in text:
        rep.launcher = rep.launcher or "CurseForge"
    mods = re.search(r"(?:Fabric Mods|Mod List|Loaded mods):\s*\n((?:[ \t]+[^\n]+\n)+)", text)
    if mods:
        lines = [l for l in mods.group(1).splitlines() if l.strip() and not re.match(r"\s*[A-Z][\w ]+:\s", l)]
        rep.mod_count = max(rep.mod_count or 0, len(lines))
    m = re.search(r"Loading (\d+) mods:", text)
    if m:
        rep.mod_count = max(rep.mod_count or 0, int(m.group(1)))


def suspects_from_stack(text: str) -> list[str]:
    """Mods, die im Stacktrace auftauchen – Jar-Namen, Mixin-Configs, fremde Pakete."""
    found: dict[str, int] = {}

    def add(name: str, w: int = 1):
        name = name.strip()
        if name and len(name) > 2:
            found[name] = found.get(name, 0) + w

    for m in re.finditer(r"~?\[([\w.+\-]+?)(?:-\d[\w.+\-]*)?\.jar[%:\]]", text):
        n = m.group(1)
        if not re.match(r"(?i)(minecraft|client|server|fabric-loader|fmlloader|forge|neoforge|java|jdk|lwjgl|datafixerupper|guava|netty|mixin|sponge-mixin|bootstraplauncher|securejarhandler|modlauncher|javafmllanguage|log4j)", n):
            add(n, 2)
    mix = re.search(r"Mixins in Stacktrace:\s*\n((?:[ \t]+[^\n]+\n)+)", text)
    if mix:
        for m in re.finditer(r"([\w.\-]+)\.mixins?\.json|\(([\w\-]+)\)|from mod ([\w\-]+)", mix.group(1)):
            add(next(g for g in m.groups() if g).replace(".mixins", ""), 3)
    for m in re.finditer(r"from mod ([\w\-]+)|mod ['\"]?([\w\-]+)['\"]? failed|\[mixin:([\w\-]+)", text):
        add(next(g for g in m.groups() if g), 3)
    for m in re.finditer(r"^\s+at ([a-z][\w]*\.[\w]+\.[\w.$]+)\(", text, re.M):
        frame = m.group(1)
        if frame.startswith(VANILLA_PKG):
            continue
        parts = frame.split(".")
        depth = 4 if len(parts) > 4 and parts[1] in ("github", "gitlab", "bitbucket") else 3
        pkg = ".".join(parts[:depth]) if parts[0] in ("com", "net", "org", "io", "dev", "me", "de") else ".".join(parts[:2])
        add(pkg, 1)
    ranked = [n for n, _ in sorted(found.items(), key=lambda kv: -kv[1])]
    out: list[str] = []
    for n in ranked:  # Paketnamen weglassen, wenn die Mod schon als Jar/ID gelistet ist
        if "." in n and any(n.split(".")[-1].lower() == o.lower() for o in ranked if "." not in o):
            continue
        out.append(n)
    return out[:6]


# ---------------------------------------------------------------- Regeln
def T(de: str, en: str) -> dict:
    return {"de": de, "en": en}


def rules(text: str, rep: Report) -> list[Finding]:
    f: list[Finding] = []

    # 1. Falsche Java-Version
    m = re.search(r"UnsupportedClassVersionError:?\s*(\S+)?[^\n]*class file version (\d+)\.\d+\)?,? this version of the Java Runtime only recognizes class file versions up to (\d+)", text)
    if m:
        need, have = CLASS_TO_JAVA.get(int(m.group(2)), "?"), CLASS_TO_JAVA.get(int(m.group(3)), "?")
        f.append(Finding("JAVA_TOO_OLD", "ursache",
            T(f"Java zu alt: Java {need} nötig, Java {have} läuft", f"Java too old: needs Java {need}, running Java {have}"),
            T(f"Eine Mod oder Minecraft selbst wurde für Java {need} gebaut ({m.group(1) or 'Klasse'}).", f"A mod or Minecraft itself was built for Java {need}."),
            T(f"Im Launcher Java {need} (oder neuer) auswählen bzw. installieren, z. B. Temurin/Microsoft OpenJDK {need}. Bei Prism/Modrinth: Instanz-Einstellungen → Java.",
              f"Select/install Java {need}+ in the launcher (e.g. Temurin or Microsoft OpenJDK {need})."),
            [m.group(0)[:200]]))
    need = java_for_mc(rep.minecraft)
    jv = grab(r"^(\d+)", rep.java or "") if rep.java else None
    if jv and jv == "1":
        jv = grab(r"^1\.(\d+)", rep.java or "")
    if need and jv and int(jv) < need and not any(x.id == "JAVA_TOO_OLD" for x in f):
        f.append(Finding("JAVA_MISMATCH", "verdacht",
            T(f"Minecraft {rep.minecraft} braucht mindestens Java {need}, gefunden: Java {jv}", f"Minecraft {rep.minecraft} needs Java {need}+, found Java {jv}"),
            T("Mit einer zu alten Java-Version startet Minecraft nicht oder stürzt früh ab.", "Too old Java prevents startup."),
            T(f"Java {need} im Launcher einstellen.", f"Set Java {need} in the launcher.")))

    # 2. Fabric/Quilt: fehlende oder inkompatible Mods
    if re.search(r"incompatible mod set|Incompatible mods found|Mod resolution failed|ModResolutionException", text):
        reqs = re.findall(r"Mod '([^']+)' \(([\w\-]+)\) ([\w.+\-]+) requires ([^\n]*?)of (?:mod )?'?([^',\n(]+?)'?(?: \(([\w\-]+)\))?,? which is missing", text)
        wrong = re.findall(r"Mod '([^']+)' \(([\w\-]+)\) ([\w.+\-]+) requires (?:version )?([^\n]+?) of (?:mod )?'?([^',\n(]+?)'?(?: \(([\w\-]+)\))?,? but (?:only the wrong version is present|version)[: ]*([\w.+\-]*)", text)
        breaks = re.findall(r"Mod '([^']+)' \(([\w\-]+)\) [\w.+\-]+ is incompatible with ([^\n]+?)(?:,|\.|$)", text, re.M)
        missing = sorted({(r[4].strip(" '"), r[0]) for r in reqs})
        for dep, by in missing:
            f.append(Finding("MOD_MISSING_DEP", "ursache",
                T(f"Fehlende Abhängigkeit: {dep} (benötigt von {by})", f"Missing dependency: {dep} (required by {by})"),
                T(f"{by} funktioniert nur, wenn {dep} ebenfalls installiert ist.", f"{by} only works with {dep} installed."),
                T(f"{dep} in passender Version für Minecraft {rep.minecraft or '?'} herunterladen (Modrinth/CurseForge) und in den mods-Ordner legen.",
                  f"Download {dep} for Minecraft {rep.minecraft or '?'} and put it in the mods folder."),
                mods=[by, dep]))
        for w in wrong:
            have = w[6] if len(w) > 6 and w[6] else "?"
            f.append(Finding("MOD_WRONG_VERSION", "ursache",
                T(f"Falsche Version: {w[0]} braucht {w[4].strip(' ')} {w[3].strip()} (vorhanden: {have})", f"Wrong version: {w[0]} needs {w[4]} {w[3]} (present: {have})"),
                T("Zwei Mods passen versionsmäßig nicht zusammen.", "Two mods have incompatible versions."),
                T(f"{w[4].strip()} auf die geforderte Version aktualisieren – oder {w[0]} auf eine ältere Version, die zur vorhandenen passt.", f"Update {w[4]} or downgrade {w[0]}."),
                mods=[w[0], w[4].strip()]))
        for b in breaks:
            f.append(Finding("MOD_INCOMPATIBLE", "ursache",
                T(f"Inkompatibel: {b[0]} verträgt sich nicht mit {b[2].strip()}", f"Incompatible: {b[0]} conflicts with {b[2]}"),
                T("Die Mod-Entwickler haben diese Kombination ausdrücklich ausgeschlossen.", "The mod authors declared this combination incompatible."),
                T(f"Eine der beiden Mods entfernen oder eine kompatible Version suchen.", "Remove one of them or find compatible versions."),
                mods=[b[0], b[2].strip()]))
        if not (missing or wrong or breaks):
            f.append(Finding("MOD_RESOLUTION", "ursache",
                T("Mod-Liste passt nicht zusammen (Fabric/Quilt-Auflösung fehlgeschlagen)", "Mod set could not be resolved"),
                T("Der Loader hat eine Unverträglichkeit gemeldet. Die Details stehen direkt unter der Fehlermeldung im Log.", "See details below the error in the log."),
                T("Den Block nach „incompatible mod set“ lesen: Dort steht, welche Mod was braucht.", "Read the block after the error message.")))

    # 3. Forge/NeoForge: fehlende Abhängigkeiten
    for mid, by, rng, actual in re.findall(r"Mod ID: '([\w\-]+)', Requested by: '([\w\-]+)', Expected range: '([^']+)', Actual version: '([^']+)'", text):
        missing = "MISSING" in actual.upper()
        f.append(Finding("FORGE_DEP", "ursache",
            T(f"{'Fehlende' if missing else 'Falsche'} Abhängigkeit: {mid} (benötigt von {by}, erwartet {rng}{'' if missing else ', vorhanden ' + actual})",
              f"{'Missing' if missing else 'Wrong'} dependency: {mid} (required by {by}, expected {rng})"),
            T(f"{by} braucht {mid} in Version {rng}.", f"{by} requires {mid} {rng}."),
            T(f"{mid} in passender Version installieren bzw. aktualisieren.", f"Install/update {mid}."),
            mods=[by, mid]))
    if re.search(r"Missing or unsupported mandatory dependencies", text) and not any(x.id == "FORGE_DEP" for x in f):
        f.append(Finding("FORGE_DEP", "ursache", T("Fehlende Pflicht-Abhängigkeiten (Forge/NeoForge)", "Missing mandatory dependencies"),
            T("Forge hat fehlende Mods gemeldet; die Liste steht im Log direkt darunter.", "See list in log."),
            T("Die genannten Mods installieren.", "Install the listed mods.")))

    # 4. Doppelte Mods
    for m in re.finditer(r"(?:Found duplicate mods?|Duplicate mods? found|Mod ID '?([\w\-]+)'? (?:is|was) (?:already )?(?:present|loaded) (?:multiple|more than once)|DuplicateModsFoundException)[^\n]*", text):
        f.append(Finding("DUPLICATE_MOD", "ursache", T("Eine Mod ist doppelt installiert", "Duplicate mod installed"),
            T("Zwei Dateien derselben Mod (oft alte und neue Version) liegen im mods-Ordner.", "Two files of the same mod are in the mods folder."),
            T("Im mods-Ordner nach doppelten Namen suchen und die ältere Datei löschen.", "Remove the older file."),
            [m.group(0)[:200]], mods=[m.group(1)] if m.group(1) else []))
        break

    # 5. Mixin-Fehler
    mx = re.search(r"Mixin (?:apply|transformation) (?:for|of) [^\n]*?(?:failed|from mod ([\w\-]+))[^\n]*|MixinApplyError[^\n]*|MixinTransformerError[^\n]*|InvalidInjectionException[^\n]*", text)
    if mx:
        cfg = re.findall(r"([\w.\-]+)\.mixins\.json|from mod ([\w\-]+)", text)
        names = sorted({a or b for a, b in cfg if (a or b)})[:4]
        f.append(Finding("MIXIN_FAIL", "ursache" if names else "verdacht",
            T("Mixin-Fehler: eine Mod konnte sich nicht in Minecraft einklinken" + (f" ({', '.join(names)})" if names else ""),
              "Mixin failure" + (f" ({', '.join(names)})" if names else "")),
            T("Meist ist die Mod für eine andere Minecraft-Version gebaut oder kollidiert mit einer anderen Mod, die dieselbe Stelle verändert.",
              "Usually the mod is for another Minecraft version or conflicts with another mod."),
            T("Prüfen, ob die genannte Mod genau zur Minecraft-Version passt, und sie aktualisieren. Hilft das nicht: testweise entfernen.",
              "Check the mod matches your Minecraft version; update or remove it."),
            [mx.group(0)[:200]], mods=names))

    # 6. Zu wenig RAM
    if re.search(r"java\.lang\.OutOfMemoryError|GC overhead limit exceeded|Could not reserve enough space for object heap|There is insufficient memory for the Java Runtime", text):
        f.append(Finding("OUT_OF_MEMORY", "ursache",
            T("Zu wenig Arbeitsspeicher für Minecraft", "Out of memory"),
            T(f"Java hatte nicht genug RAM ({rep.memory or 'Zuweisung unbekannt'}). Bei „could not reserve“ hat der PC selbst nicht genug freien Speicher oder es läuft 32-Bit-Java.",
              "Java ran out of memory, or the PC could not reserve the requested memory."),
            T("Im Launcher mehr RAM zuweisen (Vanilla 2–4 GB, Modpacks meist 6–8 GB, selten mehr). Nicht mehr als ca. die Hälfte des PC-RAMs. Andere Programme schließen, 64-Bit-Java nutzen.",
              "Allocate more RAM (vanilla 2–4 GB, modpacks 6–8 GB), max ~half of system RAM; use 64-bit Java.")))

    # 7. Grafiktreiber
    driver = None
    for pat, vendor in ((r"atio6axx|atioglxx|amdxx64|ati[go]6axx", "AMD"), (r"nvoglv(?:64|32)|nvd3dumx|libnvidia-glcore", "NVIDIA"),
                        (r"ig\d+icd(?:64|32)|igxelpicd|igvk64|iris_dri|i965_dri", "Intel")):
        if re.search(pat, text, re.I):
            driver = vendor
            break
    if driver and re.search(r"EXCEPTION_ACCESS_VIOLATION|SIGSEGV|Problematic frame|fatal error has been detected", text):
        f.append(Finding("GPU_DRIVER", "ursache",
            T(f"Absturz im {driver}-Grafiktreiber", f"Crash inside the {driver} graphics driver"),
            T("Der Fehler passiert im Treiber, nicht in Minecraft selbst. Häufig: veralteter Treiber, Shader/Iris, oder Minecraft läuft auf der falschen GPU.",
              "The crash happens inside the driver."),
            T(f"{driver}-Treiber direkt beim Hersteller aktualisieren (nicht über Windows Update). Bei Laptops Minecraft/javaw.exe in den Windows-Grafikeinstellungen auf „Hohe Leistung“ stellen. Testweise Shader deaktivieren.",
              f"Update the {driver} driver from the vendor; force the high-performance GPU; disable shaders to test.")))
    if re.search(r"Pixel format not accelerated|GLFW error 65542|does not appear to support OpenGL|OpenGL 3\.2 or higher is required|Couldn't set pixel format", text):
        f.append(Finding("OPENGL_MISSING", "ursache",
            T("Grafikkarte/Treiber unterstützt die nötige OpenGL-Version nicht", "OpenGL not supported by driver"),
            T("Oft fehlt der richtige Grafiktreiber (z. B. nur Windows-Standardtreiber) oder Minecraft läuft über Remote-Desktop/VM.", "Driver missing or running via RDP/VM."),
            T("Aktuellen Treiber vom Hersteller installieren; nicht per Remote-Desktop starten.", "Install the vendor driver; don't run via RDP.")))

    # 8. JVM-Absturz allgemein (hs_err)
    if re.search(r"A fatal error has been detected by the Java Runtime Environment", text) and not any(x.id == "GPU_DRIVER" for x in f):
        frame = grab(r"Problematic frame:\s*\n#\s*([^\n]+)", text)
        f.append(Finding("JVM_CRASH", "verdacht",
            T("Java selbst ist abgestürzt (hs_err-Datei)", "The Java VM crashed (hs_err file)"),
            T(f"Absturzstelle: {frame or 'unbekannt'}. Ursache liegt meist in nativen Bibliotheken (Treiber, Overlay-Software, Antivirus) statt in einer Mod.",
              f"Problematic frame: {frame or 'unknown'}."),
            T("Grafiktreiber aktualisieren, Overlays (Discord, RivaTuner, MSI Afterburner, OBS-Hook) testweise deaktivieren, Java neu installieren.",
              "Update drivers, disable overlays, reinstall Java."),
            [frame] if frame else []))

    # 9. Kaputte Konfigurationsdatei
    cfg = re.search(r"(?:ParsingException|Failed loading config file|Failed to load config|JsonSyntaxException|Configuration file \S+ is not correct|MalformedJsonException)[^\n]*", text)
    if cfg:
        fm = re.search(r"(?i)config(?:uration)? file\s+['\"]?([\w\-./\\]+\.(?:toml|json5?|properties|cfg|yml))", text)
        file = fm.group(1) if fm else None
        f.append(Finding("CONFIG_CORRUPT", "ursache",
            T(f"Kaputte Konfigurationsdatei{': ' + file if file else ''}", f"Corrupted config file{': ' + file if file else ''}"),
            T("Eine Config ist beschädigt (z. B. nach Absturz beim Speichern) oder enthält einen Tippfehler.", "A config file is broken."),
            T("Die genannte Datei im config-Ordner löschen oder umbenennen – sie wird beim nächsten Start neu erzeugt.", "Delete or rename it; it will be regenerated."),
            [cfg.group(0)[:200]]))

    # 10. Ticking entity / block entity / world
    if re.search(r"Ticking (?:entity|block entity|player|world)|Exception ticking world|Exception in server tick loop", text):
        etype = grab(r"Entity Type:\s*([^\n(]+)", text) or grab(r"Block type:\s*([^\n]+)", text) or grab(r"Name:\s*([\w:]+)\s*//", text)
        loc = grab(r"Entity's Exact location:\s*([^\n]+)", text) or grab(r"Block location:\s*([^\n]+)", text)
        f.append(Finding("TICKING", "ursache",
            T(f"Absturz beim Verarbeiten eines Objekts in der Welt{': ' + etype.strip() if etype else ''}", f"Ticking crash{': ' + etype.strip() if etype else ''}"),
            T(f"Ein Mob/Block in der Welt löst bei jedem Laden den Absturz aus{' (Position: ' + loc + ')' if loc else ''}.", f"An entity/block crashes the game when ticked{' at ' + loc if loc else ''}."),
            T("Zuerst ein Backup der Welt machen. Dann die zugehörige Mod aktualisieren. Hilft das nicht: das Objekt entfernen (z. B. mit NBTExplorer/MCA Selector, oder in Forge die Config-Option „removeErroringEntities“/„removeErroringBlockEntities“ in forge-server.toml).",
              "Back up the world, update the mod, or remove the entity/block (MCA Selector, NBTExplorer, Forge removeErroring* options)."),
            [x for x in (etype, loc) if x]))

    # 11. Server: Port belegt, EULA
    if re.search(r"FAILED TO BIND TO PORT|Address already in use: bind|BindException", text):
        f.append(Finding("PORT_IN_USE", "ursache", T("Server-Port ist schon belegt", "Server port already in use"),
            T("Läuft der Server schon (oder hängt noch im Hintergrund)? Ein anderes Programm nutzt denselben Port.", "Another process uses the port."),
            T("Alten Serverprozess beenden oder in server.properties einen anderen server-port setzen.", "Stop the old process or change server-port.")))
    if re.search(r"You need to agree to the EULA", text):
        f.append(Finding("EULA", "ursache", T("EULA nicht akzeptiert (Server)", "EULA not accepted"),
            T("Ein Minecraft-Server startet erst, wenn die EULA bestätigt wurde.", "Server requires EULA acceptance."),
            T("In eula.txt die Zeile auf eula=true ändern (bedeutet, dass du die Minecraft-EULA akzeptierst).", "Set eula=true in eula.txt.")))

    # 12. OptiFine mit Fabric/Sodium
    if re.search(r"optifine|optifabric", text, re.I) and re.search(r"sodium|iris|fabric", text, re.I) and re.search(r"(?i)exception|error|crash", text):
        f.append(Finding("OPTIFINE_CONFLICT", "verdacht", T("OptiFine/OptiFabric mit Fabric-Mods", "OptiFine/OptiFabric with Fabric mods"),
            T("OptiFine verändert Minecraft tiefgreifend und ist mit vielen Fabric-Mods (v. a. Sodium/Iris) inkompatibel.", "OptiFine conflicts with many Fabric mods."),
            T("OptiFine/OptiFabric entfernen und stattdessen Sodium + Iris (+ ggf. Ersatz-Mods für Zoom, Connected Textures) nutzen.", "Use Sodium + Iris instead.")))

    # 13. Beschädigte Mod-Datei / Datei gesperrt
    if re.search(r"ZipException|zip END header not found|invalid LOC header|Failed to read mod file|error in opening zip file|Not a valid zip|CorruptedModJar", text, re.I):
        jar = grab(r"([\w.+\-]+\.jar)", text)
        f.append(Finding("CORRUPT_JAR", "ursache", T(f"Beschädigte Mod-Datei{': ' + jar if jar else ''}", f"Corrupted mod file{': ' + jar if jar else ''}"),
            T("Ein Download wurde abgebrochen oder die Datei ist keine echte Mod (z. B. eine Webseite als .jar gespeichert).", "Broken or incomplete download."),
            T("Datei löschen und von Modrinth/CurseForge neu herunterladen.", "Delete and re-download.")))

    # 14. Mod für falschen Loader / falsche MC-Version
    if re.search(r"is a (?:Forge|NeoForge) mod|requires (?:Forge|NeoForge)|found a Forge mod|This mod is for Forge|mods\.toml found .* Fabric|Found Fabric mod in Forge", text, re.I):
        f.append(Finding("WRONG_LOADER", "ursache", T("Mod für den falschen Loader installiert", "Mod for the wrong loader"),
            T("Eine Forge/NeoForge-Mod liegt in einer Fabric-Instanz oder umgekehrt.", "Forge mod in Fabric instance or vice versa."),
            T("Bei Modrinth/CurseForge die Version mit dem passenden Loader-Filter herunterladen.", "Download the version for your loader.")))
    if re.search(r"requires (?:version )?[^\n]*of (?:mod )?'?minecraft'?", text, re.I):
        f.append(Finding("WRONG_MC_VERSION", "ursache", T("Mod für eine andere Minecraft-Version", "Mod for a different Minecraft version"),
            T("Mindestens eine Mod wurde für eine andere Minecraft-Version gebaut.", "A mod targets a different Minecraft version."),
            T(f"Nur Mod-Versionen für Minecraft {rep.minecraft or 'deine Version'} verwenden.", "Use mod versions for your Minecraft version.")))

    # 15. Antivirus / Zugriff verweigert
    if re.search(r"AccessDeniedException|Access is denied|Zugriff verweigert|being used by another process", text):
        f.append(Finding("FILE_ACCESS", "verdacht", T("Kein Zugriff auf Dateien", "File access denied"),
            T("Ein Antivirus, OneDrive-Synchronisierung oder ein noch laufendes Minecraft sperrt Dateien.", "Antivirus, OneDrive or another process locks files."),
            T("Minecraft-Prozesse beenden, Instanz nicht in OneDrive/Desktop-Sync-Ordnern ablegen, Launcher-Ordner im Antivirus ausnehmen.", "Close processes; avoid synced folders; add AV exclusion.")))

    return f


def analyze(texts: list[tuple[str, str]]) -> Report:
    rep = Report(files=[name for name, _ in texts])
    all_text = "\n".join(t for _, t in texts)
    for _, t in texts:
        read_context(t, rep)
    rep.findings = rules(all_text, rep)
    rep.suspects = suspects_from_stack(all_text)
    # Doppelte Funde zusammenführen
    seen, uniq = set(), []
    for x in rep.findings:
        key = (x.id, x.title["de"])
        if key not in seen:
            seen.add(key)
            uniq.append(x)
    order = {"ursache": 0, "verdacht": 1, "hinweis": 2}
    rep.findings = sorted(uniq, key=lambda x: order[x.severity])
    return rep


# ---------------------------------------------------------------- Ausgabe
LBL = {
    "de": {"head": "Minecraft-Crash-Analyse", "env": "Umgebung", "found": "Diagnose", "fix": "Lösung", "susp": "Verdächtige Mods im Stacktrace",
           "none": "Keine bekannte Ursache erkannt. Prüfe die Verdächtigen und die erste Fehlermeldung (siehe unten).",
           "exc": "Erste Fehlermeldung", "sev": {"ursache": "🔴 Wahrscheinliche Ursache", "verdacht": "🟠 Verdacht", "hinweis": "🔵 Hinweis"},
           "privacy": "Persönliche Daten (Nutzername, Token, IPs, UUIDs) wurden in dieser Ausgabe geschwärzt."},
    "en": {"head": "Minecraft crash analysis", "env": "Environment", "found": "Diagnosis", "fix": "Fix", "susp": "Suspect mods in stack trace",
           "none": "No known cause detected. Check the suspects and the first error (below).",
           "exc": "First error", "sev": {"ursache": "🔴 Likely cause", "verdacht": "🟠 Suspect", "hinweis": "🔵 Note"},
           "privacy": "Personal data (username, tokens, IPs, UUIDs) has been redacted."},
}


def to_markdown(rep: Report, lang: str) -> str:
    L = LBL[lang]
    out = [f"## {L['head']}", ""]
    env = [("Minecraft", rep.minecraft), ("Loader", " ".join(x for x in (rep.loader, rep.loader_version) if x) or None),
           ("Java", rep.java), ("OS", rep.os), ("GPU", rep.gpu), ("RAM", rep.memory), ("Launcher", rep.launcher),
           ("Mods", str(rep.mod_count) if rep.mod_count else None)]
    out.append(f"**{L['env']}:** " + " · ".join(f"{k} {v}" for k, v in env if v) if any(v for _, v in env) else "")
    out.append("")
    if rep.findings:
        out.append(f"### {L['found']}")
        for x in rep.findings:
            out += ["", f"**{L['sev'][x.severity]}: {x.title[lang]}**", x.detail[lang], f"➡️ {L['fix']}: {x.fix[lang]}"]
    else:
        out += [L["none"]]
    if rep.suspects:
        out += ["", f"**{L['susp']}:** " + ", ".join(rep.suspects)]
    if rep.description or rep.exception:
        out += ["", f"**{L['exc']}:** `{(rep.description + ' – ' if rep.description else '') + (rep.exception or '')}`"]
    out += ["", f"_{L['privacy']}_"]
    return redact("\n".join(out))


def load(paths: list[str]) -> list[tuple[str, str]]:
    files: list[Path] = []
    for p in paths:
        pp = Path(p)
        if pp.is_dir():
            cands = sorted(pp.rglob("*"), key=lambda q: q.stat().st_mtime if q.exists() else 0, reverse=True)
            picks = [q for q in cands if q.is_file() and re.search(r"(crash-.*\.txt|latest\.log|debug\.log|hs_err_pid\d+\.log|launcher.*\.log)$", q.name)]
            files += picks[:4]
        elif pp.is_file():
            files.append(pp)
    out = []
    for f in files:
        raw = f.read_bytes()
        if f.suffix == ".gz":
            import gzip
            raw = gzip.decompress(raw)
        out.append((f.name, raw.decode("utf-8", errors="replace")[-2_000_000:]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Minecraft-Crash-Analyse (offline)")
    ap.add_argument("paths", nargs="*", help="Crash-Report(s), Logs oder Ordner; ohne Angabe: stdin")
    ap.add_argument("--lang", choices=["de", "en"], default="de")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--redact-only", action="store_true", help="Nur schwärzen und ausgeben (zum Teilen)")
    a = ap.parse_args()
    texts = load(a.paths) if a.paths else [("stdin", sys.stdin.read())]
    if not texts:
        print("❌ Keine Logdateien gefunden.", file=sys.stderr)
        return 2
    if a.redact_only:
        for name, t in texts:
            print(f"===== {name} =====\n{redact(t)}")
        return 0
    rep = analyze(texts)
    if a.json:
        print(redact(json.dumps(asdict(rep), ensure_ascii=False, indent=2)))
    else:
        print(to_markdown(rep, a.lang))
    return 0


if __name__ == "__main__":
    sys.exit(main())
