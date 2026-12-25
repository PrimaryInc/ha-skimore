"""Copy the integration to Home Assistant as a separate "skimore_dev" integration.

The dev copy has its own domain, card (custom:skimore-card-dev), websocket command, storage,
entities and event, so it runs beside the released one without touching it.

    python3 dev/deploy_dev.py [/Volumes/config]

Python changes need a Home Assistant restart. Card-only changes only need a browser refresh.
"""
import json, pathlib, sys

SRC = pathlib.Path(__file__).resolve().parent.parent / "custom_components/skimore"
CONFIG = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/Volumes/config")
DST = CONFIG / "custom_components/skimore_dev"

# (file name, old, new). Every "old" must be found, so a rename cannot be silently missed.
RENAMES = [
    ("const.py", 'DOMAIN = "skimore"', 'DOMAIN = "skimore_dev"'),
    ("__init__.py", "skimore-card.js", "skimore-card-dev.js"),
    ("skimore-card.js", '"skimore-destination"', '"skimore-dev-destination"'),
    ("skimore-card.js", '"skimore-lang"', '"skimore-dev-lang"'),
    ("skimore-card.js", 'const TAG = "skimore-card"', 'const TAG = "skimore-card-dev"'),
    ("skimore-card.js", '"skimore/data"', '"skimore_dev/data"'),
    ("skimore-card.js", 'name: "Skimore"', 'name: "Skimore (DEV)"'),
    ("config_flow.py", 'title="Skimore"', 'title="Skimore (DEV)"'),
    ("sensor.py", "name=DESTINATIONS[slug],", 'name=f"{DESTINATIONS[slug]} (DEV)",'),
    ("strings.json", '"title": "Skimore"', '"title": "Skimore (DEV)"'),
    ("en.json", '"title": "Skimore"', '"title": "Skimore (DEV)"'),
]

if not (CONFIG / "custom_components").is_dir():
    sys.exit(f"SHARE NOT MOUNTED: {CONFIG}")

files = {}
for f in SRC.rglob("*"):
    if f.is_file() and "__pycache__" not in f.parts and not f.name.startswith("."):
        files[f.relative_to(SRC)] = f.read_bytes()

for name, old, new in RENAMES:
    path = next(p for p in files if p.name == name)
    if old.encode() not in files[path]:
        sys.exit(f"Rename not found in {name}: {old}")
    files[path] = files[path].replace(old.encode(), new.encode())

manifest = json.loads(files[pathlib.Path("manifest.json")])
manifest.update(domain="skimore_dev", name="Skimore (DEV)", version=manifest["version"] + "-dev")
files[pathlib.Path("manifest.json")] = (json.dumps(manifest, indent=2) + "\n").encode()

for relative, data in files.items():
    if relative.name == "skimore-card.js":
        relative = relative.with_name("skimore-card-dev.js")
    target = DST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)  # plain writes: rsync fails on the SMB share
    if target.read_bytes() != data:
        sys.exit(f"Copy did not verify: {relative}")
print(f"Deployed {len(files)} files to {DST} ({manifest['version']})")
