# TailShark

🌐 **English** · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [中文](README.zh.md) · [日本語](README.ja.md)

**Tailscale + Surfshark VPN on one small Debian box (LXC or VM).**

- **Per-country proxies.** Each port is one Surfshark country, and every port serves both an **HTTP/HTTPS proxy** and **SOCKS5**.
- **Tailscale exit node.** Devices on your tailnet can use this box as an exit node, and you choose which country the traffic leaves from.
- **Web dashboard.** Switch the exit country with one click, test latency, and list every proxy with its address.
- **`tailshark` CLI.** Apply the config, test every country, switch the exit node, refresh the server list.

Every country runs on **one Surfshark WireGuard key**, using userspace WireGuard inside the engine, so you don't need a kernel interface per country.

```
                         ┌──────────────── TailShark (LXC) ─────────────────┐
 LAN / tailnet ──► :1081 ─┤ mixed proxy ─┐                                    │
                 ► :1082 ─┤ mixed proxy ─┼─► userspace WireGuard ─► Surfshark SG / ID / JP ...
                 ► ...    │              │                                    │
 tailnet exit ──► tailscale0 ─► ip rule ─► TUN tsktun ─► selector "exit" ─┘   │
 browser ──────► :8080 dashboard ─► Clash API (127.0.0.1:9090)                │
                         └────────────────────────────────────────────────────┘
```

The engine is [sing-box](https://sing-box.sagernet.org/), installed from its official repository. TailShark builds its configuration and adds the exit node routing, the dashboard and the CLI.

📖 **Step-by-step tutorial:** [English](docs/tutorial/en.md) · [Indonesia](docs/tutorial/id.md) · [Español](docs/tutorial/es.md) · [中文](docs/tutorial/zh.md) · [日本語](docs/tutorial/ja.md)

---

## Requirements

- Debian 12 or 13 (unprivileged LXC or VM) with access to `/dev/net/tun`. 1 core, 512 MB RAM and 4 GB disk are enough.
- A Surfshark subscription and a manual WireGuard config
- A Tailscale account
- Root access

## Installation

### 1. Get your Surfshark WireGuard config

1. Log in to **https://my.surfshark.com** → **VPN → Manual setup → Router** → **WireGuard**.
2. **I don't have a key pair** → **Generate a new key pair** (name it e.g. `tailshark`).
3. Pick any location and **Download** the `.conf` file.
4. Copy it to your server, then run `chmod 600 /root/surfshark.conf`.

One key works for every country. Keep the `PrivateKey` secret.

### 2. Install TailShark

**Option A: Proxmox host (creates the LXC for you)**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

The arguments are: container ID, hostname, WireGuard file, Proxmox storage. The script creates an unprivileged Debian LXC with `/dev/net/tun`, starts it and runs the installer inside.

**Option B: An existing Debian machine**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

The installer adds the engine, Tailscale, Python 3 and nftables from their official repositories, then installs the app to `/opt/tailshark` and the config to `/etc/tailshark`. It downloads the Surfshark server list, creates a dashboard password and starts the services. It is safe to run again: your settings and country list are kept.

At the end it prints the **dashboard login**. Write it down.

### 3. Connect Tailscale and enable the exit node

Inside the TailShark machine (for an LXC: `pct enter 303`):

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

Open the printed link to log in. Then, in the [Tailscale admin console](https://login.tailscale.com/admin/machines), open `tailshark` → **Edit route settings** → tick **Use as exit node** (not needed if you use autoApprovers).

### 4. Check that everything works

```bash
tailshark status     # services, Tailscale, exit node
tailshark test       # public IP and country of every port
```

### 5. Use it

- **Dashboard:** `http://<tailshark-ip>:8080` or `http://tailshark:8080` over Tailscale (user `admin`).
- **Proxy:** `<tailshark-ip>:<port>`, which works as either an HTTP proxy or SOCKS5. For example:
  ```bash
  curl -x http://10.10.10.12:1085 https://ipinfo.io
  curl -x socks5h://10.10.10.12:1085 https://ipinfo.io
  ```
- **Exit node:** on any tailnet device choose **Exit node → tailshark**, then pick the country in the dashboard or run `tailshark exit wg-jp`.

> 💡 Give the box a static DHCP lease on your router so its IP never changes.

## Default countries

Each port serves HTTP/HTTPS **and** SOCKS5.

| Port | Country | Port | Country | Port | Country | Port | Country |
|---|---|---|---|---|---|---|---|
| 1081 | Singapore | 1086 | South Korea | 1091 | United Kingdom | 1096 | New Zealand |
| 1082 | Indonesia | 1087 | Hong Kong | 1092 | Germany | 1097 | UAE* |
| 1083 | Malaysia | 1088 | Australia | 1093 | Netherlands | 1098 | Taiwan |
| 1084 | Thailand* | 1089 | US (Los Angeles) | 1094 | Turkey | 1099 | France |
| 1085 | Japan | 1090 | US (New York) | 1095 | India* | 1100 | Canada |

\* Surfshark virtual location: the IP appears in another country (Thailand → Singapore, India → London, UAE → Milan).

## Configuration

Everything lives in `/etc/tailshark`:

| File | Contents |
|---|---|
| `wg.conf` | your Surfshark WireGuard config (secret, mode 600) |
| `countries.conf` | the country list: `<port> <tag> <surfshark-server>` |
| `tailshark.conf` | allowed networks, dashboard port, default exit country |
| `servers.json` | Surfshark server list (`tailshark update-servers`) |
| `auth`, `clash-secret` | dashboard login and engine API secret (generated) |

To add or change a country:

```bash
tailshark servers BR                     # find a server name by country code
nano /etc/tailshark/countries.conf       # e.g. add: 1101 br br-sao.prod.surfshark.com
tailshark apply
```

## CLI

```
tailshark apply            rebuild the engine config and restart services
tailshark test             test every country port and the exit node path
tailshark exit [TAG]       show or switch the exit node country (e.g. wg-jp, direct-isp)
tailshark status           service, Tailscale and exit node status
tailshark servers [CC]     list Surfshark servers
tailshark update-servers   download the latest server list
tailshark passwd [--set]   new random dashboard password (--set: type your own;
                           you can also change it in the dashboard)
```

`/opt/tailshark/scripts/test-exit.sh` simulates an exit node client in a temporary network namespace to test that path end to end (TCP, UDP, ICMP).

## Security

- The proxies and dashboard only accept connections from `allowed_cidrs` and Tailscale (`100.64.0.0/10`); everything else is rejected.
- The dashboard uses Basic Auth. Keep it on your LAN/tailnet and never expose it to the internet.
- The engine API listens on `127.0.0.1` only.
- Never commit `wg.conf`: it holds your Surfshark private key.

## Notes and limitations

- **Surfshark session limit:** Surfshark appears to allow about 20 active WireGuard sessions per key, and other devices using the same key count too. If a country fails to connect, use fewer countries or a second key. TailShark uses a fixed UDP port per country (`wg_port_base` + port) so a restart doesn't open new sessions. After `tailshark apply`, allow about a minute to reconnect.
- **Exit node DNS:** exit node clients' DNS lookups use this box's resolver (usually your local router/ISP). The data traffic itself goes through Surfshark.
- **IPv6** is not routed through the VPN; clients fall back to IPv4.
- `tailshark test` and the dashboard use ipinfo.io for location. When it rate-limits a VPN IP (HTTP 429), only the IP is shown.

## Uninstall

```bash
# Proxmox
pct stop 303 && pct destroy 303

# Debian
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000; nft delete table ip tailshark; systemctl daemon-reload
```

## License

MIT
