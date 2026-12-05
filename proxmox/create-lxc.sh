#!/bin/sh
# Create a Debian LXC on a Proxmox host and install TailShark into it.
# Usage (on the Proxmox host, from the repo folder):
#   proxmox/create-lxc.sh <ctid> <hostname> <surfshark-wg.conf> [storage] [template]
# Example:
#   proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
set -eu

CTID=${1:?ctid}
NAME=${2:?hostname}
WG=${3:?surfshark wireguard .conf}
STORAGE=${4:-local}
TEMPLATE=${5:-$(pveam list "$STORAGE" | awk '/debian-1[23]-standard/ {print $1}' | sort | tail -1)}
REPO=$(cd "$(dirname "$0")/.." && pwd)

[ -n "$TEMPLATE" ] || { echo "no Debian template found; run: pveam update && pveam download $STORAGE debian-13-standard_13.1-2_amd64.tar.zst" >&2; exit 1; }
[ -f "$WG" ] || { echo "file not found: $WG" >&2; exit 1; }

pct create "$CTID" "$TEMPLATE" \
  --hostname "$NAME" --cores 1 --memory 512 --swap 256 \
  --rootfs "$STORAGE:4" --net0 name=eth0,bridge=vmbr0,ip=dhcp,type=veth \
  --unprivileged 1 --features nesting=1,keyctl=1 --onboot 1 --ostype debian \
  --tags "tailshark;vpn;proxy" \
  --description "TailShark: Tailscale exit node + Surfshark multi-country proxies"

# Tailscale and the engine TUN need /dev/net/tun inside the container
cat >> "/etc/pve/lxc/$CTID.conf" <<'EOF'
lxc.cgroup2.devices.allow: c 10:200 rwm
lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file
EOF

pct start "$CTID"
sleep 8

tar -C "$REPO" -czf /tmp/tailshark-src.tgz --exclude .git .
pct exec "$CTID" -- mkdir -p /root/tailshark-src
pct push "$CTID" /tmp/tailshark-src.tgz /root/tailshark-src.tgz
pct push "$CTID" "$WG" /root/wg.conf --perms 600
rm -f /tmp/tailshark-src.tgz
pct exec "$CTID" -- sh -c 'tar -xzf /root/tailshark-src.tgz -C /root/tailshark-src && /root/tailshark-src/install.sh /root/wg.conf && rm -f /root/wg.conf /root/tailshark-src.tgz'
