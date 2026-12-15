#!/usr/bin/env python3
"""python3 tests/test_repair_sessions.py -- the sessions repair mode: reinstall chosen
compositor(s) (at least one daily -- gaming alone is refused and re-asked), stage their
home files via install.sh with the selection in the env, put their login entries and
autologin back, record base/daily state, and restore settings from a
~/.local/state/aequalyn/backups tarball. Runs the real functions from aequalyn-repair
with arch-chroot/pacman stubbed and a fake target tree."""
import os, pathlib, subprocess, sys, tarfile, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = (ROOT / "aequalyn-repair").read_text()
fails = n = 0


def ok(cond, what):
    global fails, n
    n += 1
    if not cond:
        fails += 1
        print("FAIL", what)


ok("repair_sessions" in SRC and "sessions)   repair_sessions" in SRC, "the sessions mode is dispatched")
ok("date -u -d" in SRC, "backup listing shows UTC times (the ISO clock is UTC; names are UTC too)")
ok("backup_and_clear" not in SRC and "repair_restore_backup" in SRC, "the backup restore helper exists")

with tempfile.TemporaryDirectory() as td:
    t = pathlib.Path(td)
    tree = t / "tree"
    (tree / "packages").mkdir(parents=True)
    (tree / "packages/compositor-hyprland.packages").write_text("hyprland\nportal-hyprland\n")
    (tree / "packages/compositor-niri.packages").write_text("niri\nxwayland-satellite\n")
    (tree / "packages/compositor-labwc.packages").write_text("labwc\nlibinput\n")
    (tree / "packages/gaming-session.packages").write_text("gamescope\npython-evdev\n")
    (tree / "assets/wayland-sessions").mkdir(parents=True)
    (tree / "assets/udev").mkdir(parents=True)
    for e in ("aequalyn", "aequalyn-niri", "aequalyn-gaming"):
        (tree / f"assets/wayland-sessions/{e}.desktop").write_text("[Desktop Entry]\n")
    (tree / "variants/labwc/assets/wayland-sessions").mkdir(parents=True)
    (tree / "variants/labwc/assets/wayland-sessions/aequalyn-labwc.desktop").write_text("[Desktop Entry]\n")
    (tree / "assets/udev/71-aequalyn-pad.rules").write_text("# pad\n")
    (tree / "install.sh").write_text(f"""#!/usr/bin/env bash
echo "STAGE COMPOSITORS=$AEQUALYN_COMPOSITORS GAMING=$AEQUALYN_GAMING_SESSION ARGS=$*" >> "$STAGE_LOG"
target=""
while [[ $# -gt 0 ]]; do case "$1" in --target) target=$2; shift 2 ;; *) shift ;; esac; done
for c in $AEQUALYN_COMPOSITORS; do
  case "$c" in
    hyprland) mkdir -p "$target/.config/hypr" "$target/.config/quickshell"; touch "$target/.config/hypr/hyprland.lua" "$target/.config/quickshell/shell.qml" ;;
    niri)     mkdir -p "$target/.config/niri" "$target/.config/quickshell-niri"; touch "$target/.config/niri/aequalyn.kdl" "$target/.config/quickshell-niri/shell.qml" ;;
    labwc)    mkdir -p "$target/.config/labwc" "$target/.config/quickshell-labwc"; touch "$target/.config/labwc/environment" "$target/.config/quickshell-labwc/shell.qml" ;;
  esac
done
if [[ "$AEQUALYN_GAMING_SESSION" == "true" ]]; then
  mkdir -p "$target/.config/aequalyn/gaming" "$target/.config/quickshell"
  touch "$target/.config/aequalyn/gaming/hyprland.lua" "$target/.config/quickshell/shell.qml"
fi
""")

    rootfs = t / "rootfs"
    (rootfs / "etc").mkdir(parents=True)
    (rootfs / "etc/passwd").write_text("root:x:0:0:root:/root:/bin/bash\ntestuser:x:1000:1000:Test:/home/testuser:/bin/bash\n")
    home = rootfs / "home/testuser"
    (home / ".config/aequalyn").mkdir(parents=True)
    (home / ".config/aequalyn/settings.json").write_text("CURRENT\n")
    bdir = home / ".local/state/aequalyn/backups"
    bdir.mkdir(parents=True)
    stage = t / "stagein"
    (stage / ".config/aequalyn").mkdir(parents=True)
    (stage / ".config/aequalyn/settings.json").write_text("RESTORED\n")
    with tarfile.open(bdir / "before-update-20261215-120000.tar.gz", "w:gz") as tf:
        tf.add(stage / ".config/aequalyn/settings.json", arcname=".config/aequalyn/settings.json")

    (t / "installed").write_text("")
    (t / "stage.log").write_text("")
    driver = t / "driver.sh"
    driver.write_text(f"""
export AEQUALYN_REPAIR_MOUNT={rootfs} AEQUALYN_REPAIR_TREE={tree} STAGE_LOG={t}/stage.log
source "{ROOT}/aequalyn-repair"
online() {{ return 0; }}
arch-chroot() {{
    local mount=$1; shift
    echo "CHROOT $*" >> "$STAGE_LOG"
    case "$1" in
        pacman)
            shift
            case "$1" in
                -Qq) grep -qx -- "$2" "{t}/installed" ;;
                -Sy)
                    for a in "$@"; do case "$a" in -*) ;; *) echo "$a" >> "{t}/installed" ;; esac; done ;;
            esac ;;
    esac
}}
repair_sessions
echo "RC=$?"
""")
    # "gaming" alone is refused and re-asked; then niri+gaming; then restore backup 1
    r = subprocess.run(["bash", str(driver)], input="gaming\nniri gaming\n1\n",
                       capture_output=True, text=True, timeout=120,
                       env=dict(os.environ, PATH="/usr/bin:/bin"))
    out = r.stdout + r.stderr
    stage_log = (t / "stage.log").read_text()
    installed = set((t / "installed").read_text().split())

    ok("RC=0" in out, f"sessions repair completes: {out[-400:]}")
    ok("gaming alone is not a desktop" in out, "gaming alone is refused and re-asked")
    ok("COMPOSITORS=niri GAMING=true" in stage_log and "--with-hypr" in stage_log,
       "staging: install.sh got the selection in env (+hyprland for gaming)")
    ok({"niri", "hyprland", "gamescope"} <= installed, "packages: niri, hyprland (for gaming) and gamescope installed in the target")
    ok((rootfs / "usr/share/wayland-sessions/aequalyn-niri.desktop").exists()
       and (rootfs / "usr/share/wayland-sessions/aequalyn-gaming.desktop").exists()
       and not (rootfs / "usr/share/wayland-sessions/aequalyn.desktop").exists(),
       "entries: niri + gaming back in the greeter, hyprland daily entry not added")
    ok((rootfs / "etc/sddm.conf.d/aequalyn-autologin.conf").read_text().find("Session=aequalyn-niri") >= 0,
       "autologin boots the recovered daily (niri)")
    ok((rootfs / "etc/aequalyn/base-compositors").read_text().strip() == "niri"
       and (rootfs / "etc/aequalyn/daily-compositors").read_text().strip() == "niri",
       "state: base and daily recorded as the recovered niri (hyprland was only for gaming)")
    ok((home / ".config/niri/aequalyn.kdl").exists() and (home / ".config/quickshell-niri/shell.qml").exists()
       and (home / ".config/aequalyn/gaming/hyprland.lua").exists(),
       "home trees staged for niri and gaming")
    ok((home / ".config/aequalyn/settings.json").read_text() == "RESTORED\n",
       f"settings restored from the chosen backup tarball: {out[-600:]}")

print(f"repair sessions: {n} checks, {fails} failures")
sys.exit(1 if fails else 0)
