# Bluetooth Pairing Bridge

[中文文档](README.md) · [Download releases](https://github.com/yhao1029/bluetooth-win-linux-sync/releases/latest)

Import Windows Bluetooth bonding credentials into Linux without re-pairing after switching operating systems. Native GTK4/libadwaita GUI, interactive CLI and a shell entry point share one engine.

Supports Classic LinkKey and BLE LTK/IRK/CSRK, explicit conflict choices, private backups, persisted-key checks and rollback. The Windows registry is read-only. Pairing data is never printed in the device list or committed to this repository.

![GUI with synthetic sample devices](docs/screenshot.png)

## Install

Download from Releases:

- Debian/Ubuntu/Zorin: `sudo apt install ./bluetooth-bridge_1.1.0_all.deb`
- Fedora: `sudo dnf install ./bluetooth-bridge-1.1.0-1.noarch.rpm`
- Arch: `sudo pacman -U ./bluetooth-bridge-1.1.0-1-any.pkg.tar.zst`
- Other compatible systemd distributions: extract `bluetooth-bridge-1.1.0-portable.tar.gz`, enter its directory and run `sh install.sh --deps`. This recognizes apt, dnf, pacman and zypper. Remove an existing native package before installing the portable copy.

The application appears in your desktop menu as **Bluetooth Pairing Bridge**. Packages contain architecture-independent Python code; GTK and other dependencies come from the operating system. These are not self-contained AppImages. No AUR or Flathub submission is claimed. Fedora is the RPM dependency baseline; RHEL-family systems need suitable desktop dependency repositories.

Requirements: Python ≥3.10, GTK ≥4.8, libadwaita ≥1.2, BlueZ, systemd, udisks2, util-linux, sudo. GUI authentication supports GNOME Terminal, Konsole, XFCE Terminal and xterm. Native packages depend on GNOME Terminal by default. The current UI is primarily Chinese.

## Use

1. Confirm the device works in Windows, then fully shut Windows down and boot Linux. Do not pair it again in Linux.
2. Open the app, choose a Windows volume or a SYSTEM hive, then load the device list. Authenticate in the visible terminal.
3. Select a device and import. Keep skips conflicting records; overwrite updates the same address and preserves other same-name records; replace deletes the listed same-name/address records before import.
4. All Bluetooth devices may briefly disconnect while bluetoothd restarts. Turn on the peripheral and test connection and actual input/audio.

```sh
bluetooth-bridge wizard
bluetooth-bridge partitions
bluetooth-bridge list /mnt/windows
bluetooth-bridge import /mnt/windows 'ADAPTER_MAC/DEVICE_MAC/classic' --mode overwrite
bluetooth-bridge backups
bluetooth-bridge restore 'BACKUP_ID'
```

Use the exact device ID from `list`; BLE entries end in `/ble`. `--yes` bypasses the operation prompt, not sudo authentication. `sh bluetooth-sync.sh` runs the wizard using the installed command or adjacent extracted sources.

Backups under `/var/lib/bluetooth-bridge/backups` are root-only and contain credentials. Restore affects the entire selected adapter, saves the current state first, and restarts Bluetooth. Never share raw hives, pairing keys or backups.

For a single-file CLI, download `bluetooth-sync-standalone.sh` and run `sh bluetooth-sync-standalone.sh`. It embeds the same CLI and parser, fetches no remote code, and needs Python ≥3.10, BlueZ, sudo and systemd, but not GTK.

## Scope

Real-device import/audio/input testing has been completed on ZorinOS for Classic headphones and a multi-slot BLE mouse. Package builds and installation checks do not guarantee hardware compatibility everywhere. The adapter MAC must match on Windows and Linux. Unlock BitLocker externally. Dirty registry hives are rejected. Ordinary connection failures do not necessarily rotate keys. Some BLE privacy identities and dual-protocol peripherals need additional adaptation. ChromeOS/FydeOS host Bluetooth and Android ADB are outside the supported scope.

## Development

```sh
python3 -m unittest discover -s tests -v
python3 build.py --format all
```

`rpmbuild` is needed for RPM, `dpkg-deb` for Debian and `zstd` for Arch packages. `packaging/PKGBUILD` can be built locally with `makepkg -si`; it is not an AUR package. Native package uninstall uses your package manager. Portable uninstall: `sh install.sh --uninstall`. Uninstall keeps pairings and backups.

Original code: MIT. Vendored dependencies: [third-party notices](THIRD_PARTY_NOTICES.md). See [troubleshooting](docs/troubleshooting.md) and [changelog](CHANGELOG.md).
