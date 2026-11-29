#!/bin/sh
# Run from an extracted source/portable archive. Never changes Bluetooth pairings.
set -eu
bridge_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
bridge_prefix=/usr/local
bridge_deps=no
bridge_remove=no
for arg in "$@"; do
 case "$arg" in
 --deps) bridge_deps=yes;;
 --uninstall) bridge_remove=yes;;
 --help) printf '%s\n' 'Usage: sh install.sh [--deps] [--uninstall]' 'Installs GUI, CLI and desktop entry under /usr/local; --deps installs distro dependencies.'; exit 0;;
 *) printf 'Unknown option: %s\n' "$arg" >&2;exit 2;;
 esac
done
if [ "$(id -u)" -ne 0 ]; then exec sudo /bin/sh "$bridge_root/install.sh" "$@"; fi
if [ "$bridge_remove" = yes ]; then
 rm -rf -- "$bridge_prefix/lib/bluetooth-bridge"
 rm -f -- "$bridge_prefix/bin/bluetooth-bridge" "$bridge_prefix/share/applications/io.local.BluetoothBridge.desktop" "$bridge_prefix/share/icons/hicolor/scalable/apps/bluetooth-bridge.svg"
 printf '%s\n' 'Uninstalled portable installation. Pairings and backups are preserved.';exit 0
fi
if [ "$bridge_deps" = yes ]; then
 if command -v apt-get >/dev/null 2>&1; then
  apt-get update
  apt-get install -y python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 bluez udisks2 util-linux gnome-terminal sudo
 elif command -v dnf >/dev/null 2>&1; then
  dnf install -y python3 python3-gobject gtk4 libadwaita bluez udisks2 util-linux gnome-terminal sudo
 elif command -v pacman >/dev/null 2>&1; then
  pacman -S --needed python python-gobject gtk4 libadwaita bluez bluez-utils udisks2 util-linux gnome-terminal sudo
 elif command -v zypper >/dev/null 2>&1; then
  zypper install -y python3 python3-gobject gtk4 typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1 libadwaita-1-0 bluez udisks2 util-linux gnome-terminal sudo
 else printf '%s\n' 'Unknown package manager: install dependencies manually; then rerun without --deps.' >&2;exit 2
 fi
fi
command -v python3 >/dev/null
# Installing a second copy could shadow a managed package. Prefer the native package if present.
if [ -e /usr/lib/bluetooth-bridge/bridge.py ]; then
 printf '%s\n' 'A native /usr package is installed. Remove it with your package manager before installing a portable copy.' >&2;exit 2
fi
bridge_app="$bridge_prefix/lib/bluetooth-bridge"
install -d -m 755 "$bridge_app" "$bridge_prefix/bin" "$bridge_prefix/share/applications" "$bridge_prefix/share/icons/hicolor/scalable/apps"
for part in bridge.py helper.py btbridge vendor; do
 rm -rf -- "$bridge_app/$part"
 cp -R -- "$bridge_root/$part" "$bridge_app/$part"
done
chown -R root:root "$bridge_app"
find "$bridge_app" -type d -exec chmod 755 {} +
find "$bridge_app" -type f -exec chmod 644 {} +
printf '#!/bin/sh\nexec /usr/bin/python3 -I %s/bridge.py "$@"\n' "$bridge_app" > "$bridge_prefix/bin/bluetooth-bridge"
chmod 755 "$bridge_prefix/bin/bluetooth-bridge"
install -m 644 "$bridge_root/packaging/io.local.BluetoothBridge.desktop" "$bridge_prefix/share/applications/"
install -m 644 "$bridge_root/packaging/bluetooth-bridge.svg" "$bridge_prefix/share/icons/hicolor/scalable/apps/"
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database "$bridge_prefix/share/applications" || true; fi
printf '%s\n' 'Installed. Open Bluetooth Pairing Bridge from the application menu, or run: bluetooth-bridge wizard'
