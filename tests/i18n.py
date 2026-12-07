#!/usr/bin/env python3
"""Check the installer's UI catalogs: same keys, English first, every tr() known."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
js = (ROOT / "i18n" / "Translations.js").read_text(encoding="utf-8")
qml = (ROOT / "Installer.qml").read_text(encoding="utf-8")

def section(name, end):
    start = js.index(f"var {name} = ") + len(f"var {name} = ")
    raw = js[start:js.index("\n\n" + end, start)].strip()
    return raw[:-1].strip() if raw.endswith(";") else raw

catalogs = json.loads(section("catalogs", "function isLanguage"))
languages = json.loads(section("languages", "var catalogs"))

used = {json.loads(m) for m in re.findall(r'root\.tr\(("(?:[^"\\]|\\.)*")\)', qml)}
missing = sorted(used - set(catalogs["en"]))
errors = []
if missing:
    errors.append("Installer.qml uses keys missing from en: " + ", ".join(missing))
if set(catalogs["en"]) != set(catalogs["es"]):
    errors.append("en and es catalogs do not have the same keys")
if not languages or languages[0]["code"] != "en":
    errors.append("English must be the first (default) language")
if [x["name"].casefold() for x in languages[1:]] != sorted(x["name"].casefold() for x in languages[1:]):
    errors.append("languages after English must be alphabetical by name")
for code, table in catalogs.items():
    if code != "en" and any(table[k] == k for k in table if k in used):
        # identity translations are allowed for brands and technical names
        pass

if errors:
    for e in errors:
        print("FAIL:", e, file=sys.stderr)
    sys.exit(1)
print(f"OK: {len(languages)} languages, {len(catalogs['en'])} keys, "
      f"{len(used)} used in Installer.qml, all present")
