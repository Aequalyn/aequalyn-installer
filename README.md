# aequalyn-installer

The Aequalyn installer: a guided installer written in QML (Quickshell) that
writes an `install.toml`, shows it for review, and applies it only after you
approve.

| | |
| --- | --- |
| `aequalyn-install` | QML wizard + applier (`--config install.toml` for unattended installs) |
| `aequalyn-detect` | Hardware detection and a proposed profile (`aequalyn-install --detect`) |
| `aequalyn-repair` | Repair an existing install from the live ISO: refresh its keyring, reinstall its kernel or bootloader, or open a shell in it (`--mode` keyring, kernel, bootloader or manual) |
| `lib/apply.sh` | Partitioning (full wipe, dual boot, manual), LUKS2, Btrfs subvolumes, Limine, snapper |
| `install.toml.example` | Every option, documented |

The interactive UI lives in `shell.qml` / `Installer.qml` and runs under
Quickshell. `aequalyn-install` launches it; the legacy command-line flags are
delegated to `aequalyn-install-cli`.

On the live ISO it lives in `/opt/aequalyn/installer` next to the core tree
and the package lists ([aequalyn-iso](https://github.com/Aequalyn/aequalyn-iso)
assembles them). Everything works without AI.

The start page offers to install, to repair an installation, or to read the manual.

The wizard speaks twelve languages: English, Romanian, Dutch, French, Spanish, German,
Portuguese, Polish, Swedish, Norwegian, Danish and Finnish. The language codes in its
header switch it at any time before installing (it starts in the live session's `LANG`).
The language picked is also the installed system's: it goes into `install.toml` as
`locale` (`ro_RO.UTF-8`, `de_DE.UTF-8`, `pt_PT.UTF-8`, `nb_NO.UTF-8` and so on), and
English is generated beside it. The translations live in `i18n/`: `strings.py` has one row
per English text with Romanian, Dutch, French and Spanish, and every later language a table
of its own, `<lang>.tsv` (English, a tab, the translation). Run `python3 i18n/strings.py`
after editing them: it checks them, says what a language still lacks, and writes the catalogs
(`i18n/ro.js`, ...) and `Languages.js`. A new language is its table and a line in `NAMES`. A
text with no row shows in English. The manual page shows the README as it is, in English.

Every language fits the same window: the label column of the rows (`InfoRow`,
`FieldRow`) is as wide as the longest label in any of the languages (each row
measures its own with `I18n.every`, and is given its label in English), and the step bar
shares its width among the steps, each as tall as its description needs.

![](screenshots/00-start.png)

## The flow, screen by screen

Every screen, rendered from the installer itself (`screenshots/`; the
identity, timezone, disk and log are examples). The row at the top changes the language
at any moment: English and eleven more.

**1-2 · Welcome and Identity** -- the hardware proposal with the
connectivity verdict and the import row; then hostname, user, keymap,
password and the timezone globe: drag to rotate, click a station, and
Ctrl + scroll to zoom it. The installer scales to the size of the screen; in a
window too low for a page, the page scrolls.

| ![](screenshots/01-welcome.png) | ![](screenshots/02-identity.png) |

**3-4 · Disk and Packages** -- the target, the install mode, LUKS2 and the
ESP size; then the profiles (minimal, always there, and casual, developer, creator,
gamer, student, work and AI, any of them together), the desktop (Hyprland, niri or labwc,
more than one if you like, and the gaming session), the browser, the terminal editor,
the extras (web apps, Flatpak) and the package source, which
proposes the bundled offline repository when there is no internet. The ISO bundles the
base system: what the profiles add comes from the internet. On a machine started in
legacy BIOS mode (GNOME Boxes' default) only the full-disk install is offered, and it adds
a 1 MiB BIOS boot partition for Limine.

| ![](screenshots/03-disk.png) | ![](screenshots/04-packages.png) |

**5-6 · Aequalyn and Review** -- the colour mode, the GTK theming and the first bar; then
the exact `install.toml` about to be applied, with the Install button that
commits the wizard (the Close installer button never comes back after it).

| ![](screenshots/05-aequalyn.png) | ![](screenshots/06-review.png) |

**7-8 · The run, and the moment it completes** -- progress and the live log
while the wizard is locked; then Finish acknowledges the result.

| ![](screenshots/07-installing.png) | ![](screenshots/08-success.png) |

**9 · The goodbye** -- Reboot Now follows Finish, and the full-screen
"Enjoy Your Distro!" splash covers everything right before the reboot.

| ![](screenshots/09-reboot-now.png) | ![](screenshots/13-splash.png) |

**10-11 · A failure, online** -- the wizard unlocks for a retry and the
Discord invite appears with a scannable QR. Debug opens an AI repair
session in foot (`opencode --auto` on a generated skill); Retry goes back
to the review page with the config intact.

| ![](screenshots/10-failure.png) | ![](screenshots/11-debug.png) |

**12 · A failure, offline** -- no network, no AI session: an apology page
pointing at the log instead.

| ![](screenshots/12-failure-offline.png) |

## What gets installed for the sessions

The wizard's **Desktop** choice (`compositors` in `install.toml`: any of `hyprland`,
`niri`, `labwc` — at least one always selected) is installed: their packages, their login
entries (**Aequalyn**, **Aequalyn (niri)**, **Aequalyn (labwc)**), and autologin boots into
the first chosen one (Hyprland, then niri, then labwc) on the first boot. **Aequalyn Gaming** is a separate optional
choice: when selected it brings the Hyprland set it runs on (in the background, when
another runner is the daily one), its packages and its login entry. Another runner can be
pulled later with `aequalyn install compositor <hyprland|niri|labwc|gaming>` — it stages
that session's configs and shell into the home too, no reinstall. Removal works the same
way in reverse (`aequalyn remove compositor <name>`), except the boot session, the last
daily one, and — until another compositor is the boot session — the ISO-installed
one(s) can never be removed. Its home files are backed up to
`~/.local/state/aequalyn/` and removed too. The
user is added to the `input` group, so labwc's touchpad gestures can read the touchpad, and a
udev rule lets the user at the seat create the virtual keyboard through which Aequalyn
Gaming's controller types. The **Gamer** profile adds Steam, Lutris, Wine, GameMode, MangoHud
and Discord. What each session is like is in aequalyn's
[docs/sessions.md](https://github.com/Aequalyn/aequalyn/blob/main/docs/sessions.md).

The install also sets the computer up to start fast (aequalyn's
[docs/boot.md](https://github.com/Aequalyn/aequalyn/blob/main/docs/boot.md)): the boot image holds
only the graphics driver the screens need, and the boot menu waits a second when there is no other
system to choose. The login screens are Aequalyn's own ten.

## The end of the wizard

Once Install is pressed the wizard is committed -- the Close installer button
is gone for good -- and the Finish page tracks the run. Success is staged:
Finish, then Reboot Now, then a full-screen "Enjoy Your Distro!" splash right
before the reboot. A failure unlocks the wizard for a retry and shows the
Discord invite next to its QR code (`assets/discord-qr.png`, regenerate it
with `segno.make(url, error='m').save(..., scale=10, border=4)` whenever the
invite changes -- the invite itself lives in the `discordInvite` property in
`Installer.qml`):

- **Debug** (only with internet) writes `~/.config/opencode/skills/aequalyn-debug/SKILL.md`
  -- the live ISO and session details, the distribution, the script, config
  and log locations, and the job: fix the install and get it to the last step,
  or explain how to restart it -- then opens foot running `opencode --auto`
  with a prompt that loads the skill (`@aequalyn-debug`).
- **Retry install** returns to the review page with the config intact.
- Offline failures get an apology page pointing at the log instead: there is
  no network to run an AI session on.

Connectivity is probed the way `lib/apply.sh` probes it (`ping -c 1 -W 2` against
archlinux.org, google.com, cloudflare.com, 1.1.1.1 and 8.8.8.8 in turn, first
answer wins), and the wizard keeps re-probing while offline, so Wi-Fi joined after
the wizard opened is still seen; with no internet the proposed package source
also defaults to the bundled offline repository. The globe on the Identity page zooms on
Ctrl + wheel and leaves a plain wheel alone.

## The qt5 dialog hook

`lib/apply.sh` plants a pacman hook into every fresh install:
`/etc/pacman.d/hooks/aequalyn-qt5-dialogs.hook` runs the core tree's
`bin/aequalyn-qt5-dialogs` whenever vlc -- the one qt5 app this knows
about -- is installed, upgraded or removed, so the patch happens the
moment pacman finishes, however much later that is.

The engine gives each Aequalyn user's home two small things: a
`~/.local/bin/vlc` wrapper that points the app at Qt5's own
`xdgdesktopportal` theme (Qt5 ignores the session's
`QT_QPA_PLATFORMTHEME=qt6ct`, which is what routes Qt6 apps to the
portal), and a local desktop entry that names the wrapper outright,
because launchers resolve `Exec`'s bare name through `/usr/bin`, not
the user's `PATH`. With those, vlc's open and save dialogs come from the
same Aequalyn FM window every GTK and Qt6 app uses. Generated files are
marked (`X-Aequalyn-Generated`) and regenerated from the app's own
system entry on upgrades; the person's own files are never touched, and
a removal takes back only what was generated.

Installs made before the hook existed get it from
[aequalyn](https://github.com/Aequalyn/aequalyn) migration
`20261118-3`, which `aequalyn-update` runs (and which patches a vlc
already installed). The installer plants the hook outright only because
a fresh system has no migrations to run; everything after that is the
hook's job.

## Credits

[nightdevil00](https://github.com/nightdevil00) contributed to the code here.

## Documentation

- `SECURITY.md` — security model and concerns.
- `SKILL.md` — development/install skill reference.
