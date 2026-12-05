#!/bin/sh
# TailShark: send Tailscale exit-node traffic (arriving on tailscale0) into the engine TUN 'tsktun'.
# Runs as ExecStartPost of sing-box.service.
TUN=tsktun
TABLE=100
for i in $(seq 1 30); do ip link show "$TUN" up 2>/dev/null | grep -q UP && break; sleep 1; done
sysctl -qw net.ipv4.ip_forward=1
ip route replace default dev "$TUN" table "$TABLE"
ip rule show | grep -q "iif tailscale0 lookup $TABLE" || ip rule add iif tailscale0 lookup "$TABLE" priority 5000
nft -f - <<NFT
table ip tailshark
delete table ip tailshark
table ip tailshark {
  chain post { type nat hook postrouting priority srcnat; oifname "$TUN" masquerade; }
}
NFT
