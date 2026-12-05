# TailShark Tutorial (English)

🌐 **Language:** [Indonesia](id.md) · [English](en.md) · [Español](es.md) · [中文](zh.md) · [日本語](ja.md)

TailShark combines **Tailscale** and **Surfshark VPN** on one small machine. You get:

1. **A proxy per country.** Each port is one country (for example `1081` = Singapore, `1085` = Japan), and every port works as both an **HTTP/HTTPS proxy** and **SOCKS5**.
2. **A Tailscale exit node.** Your phone or laptop, wherever it is, can reach the internet through the country you choose.
3. **A web dashboard** to pick the exit node country and see the list of proxies.

---

## Contents

1. [What you need](#1-what-you-need)
2. [Get the WireGuard config from Surfshark](#2-get-the-wireguard-config-from-surfshark)
3. [Install](#3-install)
4. [Connect Tailscale and enable the exit node](#4-connect-tailscale-and-enable-the-exit-node)
5. [Open the dashboard](#5-open-the-dashboard)
6. [Use the proxies](#6-use-the-proxies)
7. [Use the exit node](#7-use-the-exit-node)
8. [Add or change countries](#8-add-or-change-countries)
9. [CLI commands](#9-cli-commands)
10. [Troubleshooting](#10-troubleshooting)
11. [Uninstall](#11-uninstall)

---

## 1. What you need

| Requirement | Notes |
|---|---|
| A Linux machine | **Debian 12 or 13**: a Proxmox LXC, a VM or a mini PC. 1 core, 512 MB RAM and 4 GB disk are enough. |
| `/dev/net/tun` | Required. The Proxmox script in this repo sets it up for you. |
| Surfshark account | An active subscription. |
| Tailscale account | Free for personal use. |
| Root access | For the installation. |

---

## 2. Get the WireGuard config from Surfshark

1. Log in to **https://my.surfshark.com**.
2. Open **VPN → Manual setup → Router** (or **Desktop or mobile**) → choose **WireGuard**.
3. Click **"I don't have a key pair"** → **Generate a new key pair**. Name it, for example `tailshark`.
4. Pick any location (for example Singapore) and click **Download**.

You get a `.conf` file like this:

```ini
[Interface]
Address = 10.14.0.2/16
PrivateKey = (secret)
DNS = 162.252.172.57, 149.154.159.92

[Peer]
PublicKey = ...
AllowedIPs = 0.0.0.0/0
Endpoint = sg-sng.prod.surfshark.com:51820
```

> 🔒 **The `PrivateKey` is secret.** Do not share it or commit it to Git.
> One key works for **every country**. TailShark swaps the server and its public key for each country automatically.

Copy the file to your server, for example `/root/surfshark.conf`, then run:

```bash
chmod 600 /root/surfshark.conf
```

---

## 3. Install

Choose **one** option.

### Option A: Proxmox (creates a new LXC for you)

Run on the **Proxmox host** as root:

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

| Argument | Meaning |
|---|---|
| `303` | container ID (pick an unused one) |
| `tailshark` | container hostname |
| `/root/surfshark.conf` | the WireGuard file from step 2 |
| `local` | Proxmox storage for the container disk |

The script creates an unprivileged Debian LXC with `/dev/net/tun`, starts it and installs TailShark inside. At the end it prints the **dashboard login**. Write it down.

Find the container's IP:

```bash
pct exec 303 -- ip -4 addr show eth0
```

> 💡 To keep the IP from changing, create a **static DHCP lease** on your router for the container's MAC address.

### Option B: An existing Debian machine

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

The installer:
- installs the proxy engine, Tailscale, Python 3 and nftables from their official repositories,
- copies the app to `/opt/tailshark` and the configuration to `/etc/tailshark`,
- downloads the Surfshark server list,
- creates a dashboard password,
- starts all services.

The installer is **safe to run again**: it never overwrites your settings or country list.

---

## 4. Connect Tailscale and enable the exit node

Inside the TailShark machine (for an LXC: `pct enter 303`):

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

1. The command prints a `https://login.tailscale.com/a/...` link. Open it and log in.
2. Go to **https://login.tailscale.com/admin/machines**, find `tailshark`, click **⋯ → Edit route settings**, then tick **Use as exit node**.
   (If your tailnet uses *autoApprovers*, you can skip this.)

Check:

```bash
tailshark status
```

You should see `exit-node=True`.

---

## 5. Open the dashboard

Open in your browser:

- from your home/office network: `http://<TailShark-LAN-IP>:8080`
- from anywhere over Tailscale: `http://tailshark:8080` or `http://<Tailscale-IP>:8080`

Log in as **`admin`** with the password printed by the installer. Forgot it? Create a new one:

```bash
tailshark passwd
```

The dashboard is in Indonesian. Its labels are shown below in *italics*:

| Section | What it does |
|---|---|
| **Tailscale exit node** (*Exit node Tailscale*) | Click a country to move the exit node; the change takes effect immediately. *Tes latensi* (test latency) measures each country's response time. *ISP rumah* (home ISP) means no VPN. |
| **Proxy list** (*Daftar proxy*) | The address of every port (LAN and Tailscale). Click an address to copy it. *Tes* (test) shows that country's public IP; *Tes semua* tests them all. |

---

## 6. Use the proxies

Address format: **`<TailShark-IP>:<port>`**, for example `10.10.10.12:1085` (Japan).
Every port works as both an **HTTP proxy** and **SOCKS5**, so use whichever your app supports.

### Firefox
**Settings → General → Network Settings → Settings…** → **Manual proxy configuration**
- HTTP Proxy `10.10.10.12`, Port `1085`, then tick **Also use this proxy for HTTPS**
- or SOCKS Host `10.10.10.12`, Port `1085`, choose **SOCKS v5** and tick **Proxy DNS when using SOCKS v5**

### Chrome / Edge
They use the system proxy. To switch countries quickly, use a proxy-manager extension (for example *ZeroOmega* or *FoxyProxy*) with one profile per port.

### Windows (system-wide)
**Settings → Network & Internet → Proxy → Manual proxy setup → Set up**: address `10.10.10.12`, port `1085`.

### Android / iOS (Wi-Fi)
Wi-Fi → modify network → **Proxy: Manual** → hostname `10.10.10.12`, port `1085`.

### Terminal / scripts
```bash
curl -x http://10.10.10.12:1085 https://ipinfo.io        # HTTP proxy
curl -x socks5h://10.10.10.12:1085 https://ipinfo.io     # SOCKS5
```

> 🔒 The proxies only accept connections from the networks in `allowed_cidrs` (see `/etc/tailshark/tailshark.conf`) and from Tailscale. Everything else is rejected.

---

## 7. Use the exit node

An exit node sends **all** of a device's internet traffic through the country chosen in the dashboard. You don't need to set a proxy in each app.

| Device | How |
|---|---|
| **Windows / macOS** | Tailscale icon in the tray/menu bar → **Exit node** → `tailshark` |
| **Android / iOS** | Tailscale app → **Exit Node** → `tailshark` |
| **Linux** | `sudo tailscale set --exit-node=tailshark --exit-node-allow-lan-access` |

Change the country in the **dashboard**, or from the CLI on the TailShark machine:

```bash
tailshark exit            # show the current country and the options
tailshark exit wg-jp      # switch to Japan
tailshark exit direct-isp # use the home ISP (no VPN)
```

Check on your device: open https://ipinfo.io. The country should match your choice.

> To stop using the exit node, choose **None** in Tailscale's Exit node menu.

---

## 8. Add or change countries

The countries are listed in `/etc/tailshark/countries.conf`:

```
# <port> <tag> <surfshark-server>
1081    sg   sg-sng.prod.surfshark.com
1085    jp   jp-tok.prod.surfshark.com
```

1. Find a server name:
   ```bash
   tailshark servers TR      # 2-letter country code
   ```
2. Add a line, for example `1101 br br-sao.prod.surfshark.com`.
3. Apply:
   ```bash
   tailshark apply
   ```

Each tag (`br`) must be unique, and ports must not clash. The dashboard updates automatically.

Surfshark's server list changes from time to time. Refresh it with:

```bash
tailshark update-servers && tailshark apply
```

---

## 9. CLI commands

| Command | What it does |
|---|---|
| `tailshark status` | service, Tailscale and exit node status |
| `tailshark test` | test every port + the exit node path, showing IP & country |
| `tailshark exit [TAG]` | show or change the exit node country |
| `tailshark apply` | apply configuration changes (restarts services) |
| `tailshark servers [CC]` | list Surfshark servers |
| `tailshark update-servers` | download the latest server list |
| `tailshark passwd [--set]` | new random dashboard password (`--set`: type your own). You can also change it in the dashboard, card *Ganti password dashboard*. |
| `/opt/tailshark/scripts/test-exit.sh` | simulate an exit node client (TCP, UDP, ICMP) |

More settings are in `/etc/tailshark/tailshark.conf`: allowed networks, dashboard port and the default exit country.

---

## 10. Troubleshooting

| Symptom | Cause & fix |
|---|---|
| **One or more countries `FAILED`** | Surfshark appears to allow about **20 active sessions per key**, and other devices using the same key (a router, for example) count too. Use fewer countries or generate a second key. After `tailshark apply`, wait about 1 minute for everything to reconnect. |
| `tailshark test` shows **`(location n/a)`** | The tunnel works; ipinfo.io is just rate-limiting the VPN IP (HTTP 429). Nothing to fix. |
| **Wrong location** (e.g. Thailand → Singapore) | That's a Surfshark virtual location. Pick another country if you need a real local IP. |
| Dashboard **403 Forbidden** | Your IP is not in `allowed_cidrs`. Add your network in `/etc/tailshark/tailshark.conf`, then `tailshark apply`. |
| Dashboard keeps asking for a login | Wrong password. Run `tailshark passwd`. |
| Exit node not visible on the device | It hasn't been approved yet. See step 4 (admin console). |
| Exit node selected but no internet | Run `/opt/tailshark/scripts/test-exit.sh` and `tailshark exit` (check that the selected country works in `tailshark test`). |
| `/dev/net/tun missing` error | The LXC has no tun access. Add to `/etc/pve/lxc/<id>.conf`:<br>`lxc.cgroup2.devices.allow: c 10:200 rwm`<br>`lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file` |
| View logs | `journalctl -u sing-box -u tailshark-dash -f` |

---

## 11. Uninstall

**Proxmox LXC** (removes the whole container):

```bash
pct stop 303 && pct destroy 303
```

Then remove the `tailshark` machine in the Tailscale admin console.

**Plain Debian:**

```bash
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service \
       /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000 2>/dev/null; nft delete table ip tailshark 2>/dev/null
systemctl daemon-reload
apt remove sing-box tailscale   # optional
```

In Surfshark you can revoke the key under **Manual setup → WireGuard → key pair → Delete**.
