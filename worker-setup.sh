#!/usr/bin/env bash
# Set up a spare Debian/Ubuntu computer as a fleet worker: always on, reachable, able to run tests.
#
#   bash worker-setup.sh [--bench] [--set NAME] [package...]        show what would change (no root, changes nothing)
#   sudo bash worker-setup.sh [--bench] [--set NAME] [package...]   do it; safe to repeat
#   sudo bash worker-setup.sh --undo                   remove the settings again (packages stay)
#
# As root it does only this:
#   1. installs missing packages from the distribution's own archive (listed below);
#   2. lets your services run without a login (loginctl enable-linger);
#   3. stops the computer sleeping, also with the lid closed (two small files in /etc/systemd);
#   4. with --bench, for a computer with something connected: adds you to the groups for serial ports and USB.
# It does not touch sudo rules, SSH, the firewall, passwords or existing packages, and does not reboot.
set -euo pipefail

packages=(build-essential git python3-venv rsync)   # always: Git projects, Python and C
bench_packages=(usbutils)                           # --bench: lsusb shows what is connected
# --set NAME: examples from our lab. Replace them with what your jobs need.
declare -A sets=(
    [boards]="openocd stlink-tools"     # program and debug microcontroller boards, such as STM32, over USB
    [windows]="python3-tk xvfb"         # test programs that open windows, on a display that nobody sees
)
bench_groups=(dialout plugdev)
lid=/etc/systemd/logind.conf.d/50-fleet-worker.conf
sleep=/etc/systemd/sleep.conf.d/50-fleet-worker.conf

bench=no undo=no
given="$*"
while [ $# -gt 0 ]; do
    argument="$1"; shift
    case "$argument" in
        --bench) bench=yes; packages+=("${bench_packages[@]}") ;;
        --set)
            name="${1:-}"
            if [ -z "$name" ] || [ -z "${sets[$name]:-}" ]; then echo "--set needs one of: ${!sets[*]}" >&2; exit 2; fi
            read -ra more <<< "${sets[$name]}"; packages+=("${more[@]}"); shift ;;
        --undo) undo=yes ;;
        [a-z0-9]*) packages+=("$argument") ;;
        *) echo "unknown option: $argument" >&2; exit 2 ;;
    esac
done

user="${SUDO_USER:-$(id -un)}"
root=no; [ "$(id -u)" = 0 ] && root=yes
if [ "$user" = root ]; then echo "Run it with sudo from your own account, not as root." >&2; exit 2; fi
if ! command -v apt-get >/dev/null; then echo "This script needs Debian or Ubuntu." >&2; exit 2; fi

changes=0
step() {  # step "description" command...
    changes=$((changes + 1))
    if [ "$root" = no ]; then echo "would: $1"; return; fi
    echo "doing: $1"; shift; "$@"
}
write_file() { install -d -m 0755 "$(dirname "$1")"; printf '%b' "$2" > "$1"; chmod 0644 "$1"; }

if [ "$undo" = yes ]; then
    for file in "$lid" "$sleep"; do
        if [ -e "$file" ]; then step "remove $file" rm -- "$file"; fi
    done
    if [ -e "/var/lib/systemd/linger/$user" ]; then
        step "stop services running without a login for $user" loginctl disable-linger "$user"
    fi
else
    missing=()
    for package in "${packages[@]}"; do
        dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -q '^install ok installed' || missing+=("$package")
    done
    if [ "${#missing[@]}" -gt 0 ]; then
        install_missing() { apt-get update -q && apt-get install -y -q "${missing[@]}"; }
        step "install ${missing[*]}" install_missing
    fi
    if [ ! -e "/var/lib/systemd/linger/$user" ]; then
        step "let services of $user run without a login" loginctl enable-linger "$user"
    fi
    if [ ! -e "$lid" ]; then
        step "keep running with the lid closed ($lid)" write_file "$lid" \
            '[Login]\nHandleLidSwitch=ignore\nHandleLidSwitchExternalPower=ignore\n'
    fi
    if [ ! -e "$sleep" ]; then
        step "never suspend or hibernate ($sleep)" write_file "$sleep" \
            '[Sleep]\nAllowSuspend=no\nAllowHibernation=no\nAllowHybridSleep=no\nAllowSuspendThenHibernate=no\n'
    fi
    if [ "$bench" = yes ]; then
        for group in "${bench_groups[@]}"; do
            id -nG "$user" | tr ' ' '\n' | grep -qx "$group" ||
                step "add $user to the group $group (log in again afterwards)" usermod -aG "$group" "$user"
        done
    fi
fi

if [ "$changes" = 0 ]; then
    echo "Nothing to change."
elif [ "$root" = no ]; then
    echo "$changes change(s) needed. Nothing was changed."
else
    systemctl reload systemd-logind || echo "Reboot to make the lid setting active."
    echo "$(date -Is) $user: worker-setup.sh $given, $changes change(s)" >> /var/log/fleet-worker-setup.log
    echo "Done: $changes change(s), noted in /var/log/fleet-worker-setup.log."
fi
if [ -e /var/run/reboot-required ]; then echo "Note: this computer is waiting for a reboot (updates)."; fi
