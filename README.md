# TailShark

📖 **Tutorial lengkap / Full tutorial:**
[Bahasa Indonesia](docs/tutorial/id.md) · [English](docs/tutorial/en.md) · [Español](docs/tutorial/es.md) · [中文](docs/tutorial/zh.md) · [日本語](docs/tutorial/ja.md)

> **English:** TailShark turns a small Debian box (LXC/VM) into per-country HTTP/SOCKS5 proxies and a
> Tailscale exit node whose country you switch from a web dashboard, using one Surfshark WireGuard key.
> See the [English tutorial](docs/tutorial/en.md).

**Tailscale + Surfshark VPN**: satu mesin kecil (LXC/VM Debian) yang menyediakan:

- **Proxy per negara**: setiap port adalah satu negara Surfshark, melayani **HTTP/HTTPS proxy dan SOCKS5** sekaligus.
- **Exit node Tailscale**: perangkat di tailnet bisa memakai mesin ini sebagai exit node, dan negara keluarnya bisa dipilih.
- **Dashboard web**: pilih negara exit node dengan sekali klik, tes latensi, dan lihat daftar proxy beserta alamatnya.
- **CLI `tailshark`**: apply konfigurasi, tes semua negara, ganti exit node, perbarui daftar server.

Semua negara memakai **satu key WireGuard Surfshark**. Tidak perlu satu interface kernel per negara, karena WireGuard berjalan di userspace di dalam engine.

```
                         ┌──────────────── TailShark (LXC) ─────────────────┐
 LAN / tailnet ──► :1081 ─┤ mixed proxy ─┐                                    │
                 ► :1082 ─┤ mixed proxy ─┼─► WireGuard userspace ─► Surfshark SG / ID / JP ...
                 ► ...    │              │                                    │
 tailnet exit ──► tailscale0 ─► ip rule ─► TUN tsktun ─► selector "exit" ─┘   │
 browser ──────► :8080 dashboard ─► Clash API (127.0.0.1:9090)                │
                         └────────────────────────────────────────────────────┘
```

Engine yang dipakai adalah [sing-box](https://sing-box.sagernet.org/) (diinstal dari repo resminya). TailShark menyusun konfigurasinya, routing exit node, dashboard dan CLI.

## Kebutuhan

- Debian 12/13 (LXC unprivileged atau VM) dengan akses ke `/dev/net/tun`
- Akun Surfshark: file konfigurasi WireGuard manual (my.surfshark.com → VPN → Manual setup → WireGuard → generate key pair → download `.conf`)
- Akun Tailscale

## Instalasi

### Di Proxmox (membuat LXC baru sekaligus)

```bash
git clone https://github.com/Digitalisme/tailshark.git && cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

Skrip ini membuat LXC unprivileged (1 core, 512 MB, disk 4 GB) dengan `/dev/net/tun`, lalu menjalankan installer di dalamnya.

### Di Debian yang sudah ada

```bash
git clone https://github.com/Digitalisme/tailshark.git && cd tailshark
sudo ./install.sh /path/ke/surfshark.conf
```

Installer bisa dijalankan ulang dengan aman. Pengaturan, secret dan daftar negara di `/etc/tailshark` tidak ditimpa.

### Setelah instalasi

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

Setujui exit node di admin console Tailscale kalau diminta. Dashboard ada di `http://<ip>:8080`; login awal dicetak oleh installer, atau buat baru dengan `tailshark passwd`.

## Konfigurasi

Semua ada di `/etc/tailshark`:

| File | Isi |
|---|---|
| `wg.conf` | konfigurasi WireGuard Surfshark (rahasia, 600) |
| `countries.conf` | daftar negara: `<port> <tag> <server-surfshark>` |
| `tailshark.conf` | jaringan yang diizinkan, port dashboard, negara exit default |
| `servers.json` | daftar server Surfshark (`tailshark update-servers`) |
| `auth`, `clash-secret` | login dashboard dan secret API engine (dibuat otomatis) |

Menambah atau mengganti negara:

```bash
tailshark servers TR            # cari nama server
nano /etc/tailshark/countries.conf
tailshark apply
```

## CLI

```
tailshark apply            bangun ulang konfigurasi engine lalu restart service
tailshark test             tes semua port negara + jalur exit node
tailshark exit [TAG]       lihat / ganti negara exit node (mis. wg-jp, direct-isp)
tailshark status           status service, Tailscale dan exit node
tailshark servers [CC]     daftar server Surfshark
tailshark update-servers   unduh daftar server terbaru
tailshark passwd           buat password dashboard baru
```

`/opt/tailshark/scripts/test-exit.sh` mensimulasikan klien exit node di network namespace sementara untuk menguji jalurnya (TCP, UDP, ICMP).

## Keamanan

- Proxy dan dashboard hanya menerima koneksi dari `allowed_cidrs` dan Tailscale (`100.64.0.0/10`). Sumber lain ditolak.
- Dashboard memakai Basic Auth. Gunakan hanya di LAN/tailnet, jangan dibuka ke internet.
- Clash API engine hanya listen di `127.0.0.1`.
- Jangan commit `wg.conf`: isinya private key Surfshark Anda.

## Catatan & batasan

- **Batas sesi Surfshark**: Surfshark tampaknya membatasi jumlah sesi WireGuard aktif per key (sekitar 20). Kalau ada negara yang gagal handshake, kurangi jumlah negara atau gunakan key kedua. TailShark memakai port UDP tetap per negara (`wg_port_base` + port) supaya restart tidak membuat sesi baru.
- **Lokasi virtual**: beberapa server Surfshark adalah lokasi virtual (mis. Thailand → IP Singapore, India → London, UAE → Milan).
- **DNS exit node**: lookup DNS klien exit node memakai resolver mesin ini (biasanya router/ISP lokal). Trafik datanya tetap lewat Surfshark.
- **IPv6** tidak dilewatkan lewat VPN; klien otomatis memakai IPv4.
- `tailshark test` dan dashboard memakai ipinfo.io untuk lokasi. Kalau ipinfo membatasi IP VPN (HTTP 429), yang ditampilkan hanya IP-nya.

## Lisensi

MIT
