#!/bin/sh
# TailShark installer for Debian 12/13 (LXC or VM). Run as root from the repo folder:
#   ./install.sh /path/to/surfshark-wireguard.conf
# Safe to re-run: keeps existing /etc/tailshark settings, secrets and countries.
set -eu

REPO=$(cd "$(dirname "$0")" && pwd)
ETC=/etc/tailshark
OPT=/opt/tailshark
WG_SRC=${1:-}

[ "$(id -u)" = 0 ] || { echo "run as root" >&2; exit 1; }
[ -c /dev/net/tun ] || { echo "/dev/net/tun missing (LXC: see proxmox/create-lxc.sh)" >&2; exit 1; }

echo "==> packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq curl ca-certificates gnupg python3 nftables iproute2 >/dev/null
. /etc/os-release
if ! command -v sing-box >/dev/null; then
  mkdir -p /etc/apt/keyrings
  curl -fsSL https://sing-box.app/gpg.key -o /etc/apt/keyrings/sagernet.asc
  chmod a+r /etc/apt/keyrings/sagernet.asc
  printf 'Types: deb\nURIs: https://deb.sagernet.org/\nSuites: *\nComponents: *\nEnabled: yes\nSigned-By: /etc/apt/keyrings/sagernet.asc\n' \
    > /etc/apt/sources.list.d/sagernet.sources
fi
if ! command -v tailscale >/dev/null; then
  curl -fsSL "https://pkgs.tailscale.com/stable/debian/$VERSION_CODENAME.noarmor.gpg" \
    -o /usr/share/keyrings/tailscale-archive-keyring.gpg
  curl -fsSL "https://pkgs.tailscale.com/stable/debian/$VERSION_CODENAME.tailscale-keyring.list" \
    -o /etc/apt/sources.list.d/tailscale.list
fi
apt-get update -qq
apt-get install -y -qq sing-box tailscale >/dev/null

echo "==> files"
mkdir -p "$OPT" "$ETC" /var/lib/sing-box
chmod 700 "$ETC"
cp -r "$REPO/bin" "$REPO/dashboard" "$REPO/scripts" "$OPT/"
chmod 755 "$OPT/bin/tailshark" "$OPT"/scripts/*.sh
ln -sf "$OPT/bin/tailshark" /usr/local/bin/tailshark

if [ -n "$WG_SRC" ]; then install -m 600 "$WG_SRC" "$ETC/wg.conf"; fi
[ -f "$ETC/wg.conf" ] || { echo "missing $ETC/wg.conf: pass your Surfshark WireGuard .conf as argument" >&2; exit 1; }
[ -f "$ETC/countries.conf" ] || install -m 644 "$REPO/examples/countries.conf" "$ETC/countries.conf"
[ -f "$ETC/tailshark.conf" ] || install -m 644 "$REPO/examples/tailshark.conf" "$ETC/tailshark.conf"
[ -f "$ETC/servers.json" ] || "$OPT/bin/tailshark" update-servers
[ -f "$ETC/auth" ] || "$OPT/bin/tailshark" passwd >/dev/null

echo "==> services"
mkdir -p /etc/systemd/system/sing-box.service.d
install -m 644 "$REPO/systemd/sing-box-tailshark.conf" /etc/systemd/system/sing-box.service.d/tailshark.conf
install -m 644 "$REPO/systemd/tailshark-dash.service" /etc/systemd/system/tailshark-dash.service
systemctl daemon-reload
systemctl enable -q sing-box tailshark-dash tailscaled
"$OPT/bin/tailshark" apply

echo "==> done"
"$OPT/bin/tailshark" status
cat <<EOF

Next steps:
  1. tailscale up --hostname=$(hostname) --advertise-exit-node --accept-dns=false
     (approve the exit node in the Tailscale admin console if needed)
  2. Dashboard: http://<this-ip>:$(sed -n 's/^dashboard_port *= *//p' "$ETC/tailshark.conf" | head -1)
     Login: $(cat "$ETC/auth")
  3. tailshark test
EOF
