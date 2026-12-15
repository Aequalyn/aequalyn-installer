#!/usr/bin/env python3
"""python3 tests/test_default_browser.py -- the browser chosen in the installer becomes
the installed user's default (mimeapps.list), so xdg-open and Super/Mod+B
(aequalyn-browser, which reads the text/html default) open it from the first
login; Zen flips the default at first boot, only once it is really installed.
Runs the actual python apply.sh uses, on stand-in mimeapps.list files."""
import pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = (ROOT / "lib/apply.sh").read_text()
fails = n = 0


def ok(cond, what):
    global fails, n
    n += 1
    if not cond:
        fails += 1
        print("FAIL", what)


def heredoc(after):
    start = SRC.index(after)
    body = SRC[start:].split("\n", 1)[1]
    return body[:body.index("\nPY\n")]


# the mimeapps rewrite apply.sh runs right after install.sh copied the template
MIME_PY = heredoc('python3 - "$MIMEAPPS" "$BROWSER_DESKTOP" <<\'PY\'')
ok("x-scheme-handler/https" in MIME_PY, "the mimeapps rewrite covers https")

TEMPLATE = """[Default Applications]
x-scheme-handler/http=chromium.desktop
x-scheme-handler/https=chromium.desktop
text/html=chromium.desktop
inode/directory=org.gnome.Nautilus.desktop

[Added Associations]
text/html=chromium.desktop;
"""


def run_mimeapps(content, desktop):
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "mimeapps.list"
        p.write_text(content)
        r = subprocess.run([sys.executable, "-c", MIME_PY, str(p), desktop],
                           capture_output=True, text=True)
        ok(r.returncode == 0, f"the rewrite runs ({desktop}): {r.stderr.strip()}")
        return p.read_text() if p.exists() else ""


out = run_mimeapps(TEMPLATE, "firefox.desktop")
for m in ("text/html", "x-scheme-handler/http", "x-scheme-handler/https"):
    ok(f"{m}=firefox.desktop" in out.splitlines(), f"Firefox chosen: {m} defaults to Firefox")
ok("inode/directory=org.gnome.Nautilus.desktop" in out, "the file-manager default is untouched")
ok("[Added Associations]\ntext/html=chromium.desktop;" in out, "other sections are untouched")

out = run_mimeapps(TEMPLATE, "chromium.desktop")
ok(out == TEMPLATE, "Chromium chosen: the shipped defaults already say Chromium")

out = run_mimeapps("[Default Applications]\ninode/directory=org.gnome.Nautilus.desktop\n",
                   "firefox.desktop")
for m in ("text/html", "x-scheme-handler/http", "x-scheme-handler/https"):
    ok(f"{m}=firefox.desktop" in out.splitlines(), f"missing keys are inserted: {m}")

out = run_mimeapps("inode/directory=org.gnome.Nautilus.desktop\n", "firefox.desktop")
ok(out.startswith("[Default Applications]\n") and "text/html=firefox.desktop" in out,
   "no [Default Applications] section: one is created")

# the generated first-boot script: valid bash, brings Zen in, flips the default
fb = SRC[SRC.index("cat > /mnt/usr/local/bin/aequalyn-first-boot <<'EOF'"):]
fb = fb.split("\n", 1)[1][:fb.index("\nEOF\n")]
with tempfile.TemporaryDirectory() as t:
    p = pathlib.Path(t) / "aequalyn-first-boot"
    p.write_text(fb)
    r = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True)
    ok(r.returncode == 0, f"the generated first-boot script is valid bash: {r.stderr.strip()}")
ok('"$BROWSER_CHOICE" == "zen"' in fb and "AUR_PKGS=(zen-browser-bin)" in fb,
   "Zen chosen: first boot installs zen-browser-bin even without the AUR set")
ok("xdg-mime default zen.desktop text/html" in fb,
   "Zen installed: first boot makes it the default browser")
ok("/usr/share/applications/zen.desktop" in fb,
   "the default flips only once Zen's desktop entry really exists")

# the dispatcher copy sudo resolves: the plain `aequalyn` (no dash suffix)
# must be installed to /usr/local/bin explicitly, or `sudo aequalyn install
# compositor <name>` runs a stale dispatcher (or none) -- sudo's secure_path
# has neither ~/.local/bin nor /usr/share/aequalyn/bin.
ok('install -m 0755 "$AEQUALYN_ROOT/bin/aequalyn" "/mnt/usr/local/bin/aequalyn"' in SRC,
   "apply.sh installs the plain aequalyn dispatcher into /usr/local/bin")
WIZ = (ROOT / "aequalyn-install").read_text()
ok('exec aequalyn-add-packages --compositor "${2:-}"' in WIZ,
   "the wizard launcher hands `compositor` to aequalyn-add-packages instead of quickshell")
ok("unknown argument(s)" in WIZ, "the wizard launcher rejects unknown arguments itself")

print(f"default browser: {n} checks, {fails} failures")
sys.exit(1 if fails else 0)
