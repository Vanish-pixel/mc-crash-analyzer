"""Regressionstests: python3 tests/test_analyze.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mc-crash-analyzer" / "scripts"))
from analyze import analyze, load, redact  # noqa: E402

EXPECTED = {
    "01-fabric-fehlende-mod.log": {"MOD_MISSING_DEP", "MOD_WRONG_VERSION"},
    "02-java-zu-alt.log": {"JAVA_TOO_OLD"},
    "03-forge-abhaengigkeit.log": {"FORGE_DEP"},
    "04-hs_err_pid12345.log": {"GPU_DRIVER"},
    "05-crash-ticking-entity.txt": {"TICKING"},
    "06-mixin-config.log": {"MIXIN_FAIL"},
    "07-oom.log": {"OUT_OF_MEMORY"},
    "08-config.log": {"CONFIG_CORRUPT"},
}

logs = Path(__file__).parent / "logs"
failed = 0
for name, ids in EXPECTED.items():
    rep = analyze(load([str(logs / name)]))
    got = {f.id for f in rep.findings}
    ok = ids <= got
    failed += not ok
    print(f"{'✅' if ok else '❌'} {name}: erwartet {sorted(ids)}, gefunden {sorted(got)}")

leak = redact((logs / "03-forge-abhaengigkeit.log").read_text() + (logs / "05-crash-ticking-entity.txt").read_text())
for secret in ("MaxMuster", "0a1b2c3d-1111", "192.168.178.45"):
    if secret in leak:
        failed += 1
        print(f"❌ Schwärzen: {secret} noch sichtbar")
print("✅ Schwärzen ok" if not any(s in leak for s in ("MaxMuster", "0a1b2c3d-1111", "192.168.178.45")) else "")
sys.exit(1 if failed else 0)
