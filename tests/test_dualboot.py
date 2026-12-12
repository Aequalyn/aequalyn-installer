#!/usr/bin/env python3
"""python3 tests/test_dualboot.py -- a dual-boot install's Windows entry: protocol efi on the
real Windows ESP (the newest Limine has no chainload protocol)"""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
apply_sh = (ROOT / "lib/apply.sh").read_text()
fails = n = 0


def ok(cond, what):
    global fails, n
    n += 1
    if not cond:
        fails += 1
        print("FAIL", what)


ok(subprocess.run(["bash", "-n", str(ROOT / "lib/apply.sh")]).returncode == 0, "lib/apply.sh parses")
# nowhere in the installer may a chainload entry be written any more
for f in sorted(ROOT.rglob("*")):
    if f.is_file() and f.suffix in (".sh", "") and "tests" not in f.parts and ".git" not in f.parts:
        try:
            text = f.read_text(errors="ignore")
        except OSError:
            continue
        ok("protocol: chainload" not in text, f"no chainload protocol in {f.relative_to(ROOT)}")
# the entry itself: efi, at the Windows ESP found in the partitioning half, by PARTUUID
ok("WIN_PARTUUID=$(blkid -s PARTUUID -o value" in apply_sh, "the Windows ESP's PARTUUID is read where WIN_EFI is found")
ok('"WIN_PARTUUID=$WIN_PARTUUID"' in apply_sh, "WIN_PARTUUID is passed into the chroot setup script")
ok("path: uuid($WIN_PARTUUID):/EFI/Microsoft/Boot/bootmgfw.efi" in apply_sh,
   "the Windows entry points at the real ESP by PARTUUID")
ok(apply_sh.index("    protocol: efi\n    path: uuid($WIN_PARTUUID)") > apply_sh.index("WIN_PARTUUID=$(blkid"),
   "the uuid entry comes after the detection that fills it")
# the copied tree stays only as the fallback when no PARTUUID could be read
ok("path: boot():/EFI/Microsoft/Boot/bootmgfw.efi" in apply_sh, "the boot(): copy remains the fallback")
ok(apply_sh.index("path: uuid($WIN_PARTUUID)") < apply_sh.index("path: boot():/EFI/Microsoft"),
   "the real ESP is preferred over the copy")
# and the repair tool, which rewrites the boot menu, must not drop the entry either:
# it only copies the Limine binary and runs mkinitcpio (whose hook preserves it)
repair = (ROOT / "aequalyn-repair").read_text()
ok("protocol: chainload" not in repair and "Windows Boot Manager" not in repair,
   "repair does not write a Windows entry of its own")

print(f"dualboot: {n - fails}/{n} ok" if not fails else f"dualboot: {fails} failed")
sys.exit(1 if fails else 0)
