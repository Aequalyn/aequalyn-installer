# Aequalyn Installer — security notes

The installer runs with full disk access and applies an `install.toml` to a target
system. Treat the config and the environment as trusted only when you control them.

## Findings (from code review)

### High
- **Runs as root / broad privileges.** The wizard and `lib/apply.sh` have full disk
  access. *(Fixed: the password reaches `apply.sh` on stdin, `-` in its arguments, from
  the wizard and the CLI alike: it is no longer in the process list.)*
- **TOML injection.** *(Reduced: the wizard and `apply.sh` accept only a real hostname,
  username (no system accounts), keymap, locale, zone name and device path, so these can
  no longer carry a quote.)* `generateToml()` (QML) and the CLI writer interpolate
  hostname/username/timezone/disk/etc. without escaping; crafted values can alter
  `install.toml`. *(Fixed for `setup.sh`: `apply.sh` no longer substitutes values into
  the script; it writes them to `/mnt/pwhash.env` quoted with `printf %q`, which
  `setup.sh` sources. Escaping in the TOML writers is still open.)*
- **`eval` of detection output.** *(Fixed: `apply.sh` unquotes the three values it reads
  from `aequalyn-detect --shell` by hand and takes them only as package names or a word;
  nothing is evaluated.)*
- **Environment/path injection.** `AEQUALYN_ROOT`, `AEQUALYN_INSTALLER_DIR`, `HOME`,
  `EDITOR`, `PATH` influence script/binary resolution and write locations.
- **Weak/unverified package trust.** Offline mode uses `SigLevel = Never`; bundled repo
  and optional AUR builds are not signature-pinned. `aequalyn-update` hard-resets to
  GitHub `FETCH_HEAD` without verification. `yay-bin` is shipped in the offline repo
  and installed during setup by default, so an AUR client is always present; any
  package later installed through `yay` is still an unverified AUR build.
- **Auto-login.** Installed system enables SDDM autologin for the created user. On a disk
  that is not encrypted the session locks itself at once (`aequalyn-session-start`), so
  turning the machine on does not open the desktop.

### Medium
- **Secret handling.** *(Fixed: `/mnt/pwhash.env` is written under `umask 077`, so
  `0600`, and `setup.sh` removes it as soon as it has read it.)*
- **Arbitrary file import as root.** `importProc` runs `tomllib` on any user-supplied
  path.
- **Repair/chroot.** Operates on selected disks; wrong selection can damage data.
- **Debug session.** Launches `opencode` as root with a generated skill; broad command
  capability.

### Recommendations
1. Validate and escape all TOML fields; never interpolate untrusted values into
   `setup.sh`.
2. Replace `eval` with a safe parser/whitelist (done for the hardware detection).
3. Pin and verify update sources; avoid `reset --hard` without review.
4. Re-enable signature verification for offline repos or document the trust model.
5. Pass secrets via stdin or `0600` files, not argv (done for the password); scrub logs.
6. Restrict environment-derived paths; use absolute, validated locations.
7. Keep autologin only behind full-disk encryption (without it, the session now locks at once).
8. Make repair operations dry-run capable where feasible.
