# TailShark

🌐 [English](README.md) · **Bahasa Indonesia** · [Español](README.es.md) · [中文](README.zh.md) · [日本語](README.ja.md)

**Tailscale + Surfshark VPN dalam satu mesin Debian kecil (LXC atau VM).**

- **Proxy per negara.** Setiap port adalah satu negara Surfshark, dan setiap port melayani **HTTP/HTTPS proxy** sekaligus **SOCKS5**.
- **Exit node Tailscale.** Perangkat di tailnet bisa memakai mesin ini sebagai exit node, dan negara keluarnya bisa Anda pilih.
- **Dashboard web.** Ganti negara exit dengan sekali klik, tes latensi, dan lihat daftar semua proxy beserta alamatnya.
- **CLI `tailshark`.** Apply konfigurasi, tes semua negara, ganti exit node, perbarui daftar server.

Semua negara memakai **satu key WireGuard Surfshark**. WireGuard berjalan di userspace di dalam engine, jadi tidak perlu satu interface kernel per negara.

```
                         ┌──────────────── TailShark (LXC) ─────────────────┐
 LAN / tailnet ──► :1081 ─┤ mixed proxy ─┐                                    │
                 ► :1082 ─┤ mixed proxy ─┼─► WireGuard userspace ─► Surfshark SG / ID / JP ...
                 ► ...    │              │                                    │
 tailnet exit ──► tailscale0 ─► ip rule ─► TUN tsktun ─► selector "exit" ─┘   │
 browser ──────► :8080 dashboard ─► Clash API (127.0.0.1:9090)                │
                         └────────────────────────────────────────────────────┘
```

Engine yang dipakai adalah [sing-box](https://sing-box.sagernet.org/), diinstal dari repo resminya. TailShark menyusun konfigurasinya dan menambahkan routing exit node, dashboard serta CLI.

📖 **Tutorial langkah demi langkah:** [Indonesia](docs/tutorial/id.md) · [English](docs/tutorial/en.md) · [Español](docs/tutorial/es.md) · [中文](docs/tutorial/zh.md) · [日本語](docs/tutorial/ja.md)

---

## Kebutuhan

- Debian 12 atau 13 (LXC unprivileged atau VM) dengan akses ke `/dev/net/tun`. Cukup 1 core, RAM 512 MB dan disk 4 GB.
- Langganan Surfshark dan konfigurasi WireGuard manual
- Akun Tailscale
- Akses root

## Instalasi

### 1. Ambil konfigurasi WireGuard Surfshark

1. Login ke **https://my.surfshark.com** → **VPN → Manual setup → Router** → **WireGuard**.
2. **I don't have a key pair** → **Generate a new key pair** (beri nama, misalnya `tailshark`).
3. Pilih lokasi mana saja lalu **Download** file `.conf`.
4. Salin ke server, lalu jalankan `chmod 600 /root/surfshark.conf`.

Satu key bisa dipakai untuk semua negara. Jaga kerahasiaan `PrivateKey`.

### 2. Pasang TailShark

**Opsi A: host Proxmox (LXC dibuat otomatis)**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

Argumennya: ID container, hostname, file WireGuard, storage Proxmox. Skrip ini membuat LXC Debian unprivileged dengan `/dev/net/tun`, menyalakannya, lalu menjalankan installer di dalamnya.

**Opsi B: Debian yang sudah ada**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

Installer memasang engine, Tailscale, Python 3 dan nftables dari repo resminya, lalu memasang aplikasi ke `/opt/tailshark` dan konfigurasi ke `/etc/tailshark`. Setelah itu ia mengunduh daftar server Surfshark, membuat password dashboard, dan menyalakan service. Installer aman dijalankan ulang: pengaturan dan daftar negara Anda tetap.

Di akhir instalasi, **login dashboard** dicetak di layar. Catat login itu.

### 3. Sambungkan Tailscale dan aktifkan exit node

Di dalam mesin TailShark (untuk LXC: `pct enter 303`):

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

Buka link yang muncul untuk login. Lalu di [admin console Tailscale](https://login.tailscale.com/admin/machines), buka `tailshark` → **Edit route settings** → centang **Use as exit node** (tidak perlu kalau memakai autoApprovers).

### 4. Cek semuanya jalan

```bash
tailshark status     # service, Tailscale, exit node
tailshark test       # IP publik dan negara setiap port
```

### 5. Pakai

- **Dashboard:** `http://<ip-tailshark>:8080` atau `http://tailshark:8080` lewat Tailscale (user `admin`).
- **Proxy:** `<ip-tailshark>:<port>`, bisa sebagai HTTP proxy maupun SOCKS5. Contoh:
  ```bash
  curl -x http://10.10.10.12:1085 https://ipinfo.io
  curl -x socks5h://10.10.10.12:1085 https://ipinfo.io
  ```
- **Exit node:** di perangkat tailnet mana pun pilih **Exit node → tailshark**, lalu pilih negaranya di dashboard atau dengan `tailshark exit wg-jp`.

> 💡 Beri mesin ini lease DHCP statis di router supaya IP-nya tidak berubah.

## Negara bawaan

Setiap port melayani HTTP/HTTPS **dan** SOCKS5.

| Port | Negara | Port | Negara | Port | Negara | Port | Negara |
|---|---|---|---|---|---|---|---|
| 1081 | Singapore | 1086 | Korea Selatan | 1091 | Inggris | 1096 | Selandia Baru |
| 1082 | Indonesia | 1087 | Hong Kong | 1092 | Jerman | 1097 | UEA* |
| 1083 | Malaysia | 1088 | Australia | 1093 | Belanda | 1098 | Taiwan |
| 1084 | Thailand* | 1089 | AS (Los Angeles) | 1094 | Turki | 1099 | Prancis |
| 1085 | Jepang | 1090 | AS (New York) | 1095 | India* | 1100 | Kanada |

\* Lokasi virtual Surfshark: IP-nya terlihat di negara lain (Thailand → Singapore, India → London, UEA → Milan).

## Konfigurasi

Semua ada di `/etc/tailshark`:

| File | Isi |
|---|---|
| `wg.conf` | konfigurasi WireGuard Surfshark (rahasia, mode 600) |
| `countries.conf` | daftar negara: `<port> <tag> <server-surfshark>` |
| `tailshark.conf` | jaringan yang diizinkan, port dashboard, negara exit default |
| `servers.json` | daftar server Surfshark (`tailshark update-servers`) |
| `auth`, `clash-secret` | login dashboard dan secret API engine (dibuat otomatis) |

Menambah atau mengganti negara:

```bash
tailshark servers BR                     # cari nama server berdasarkan kode negara
nano /etc/tailshark/countries.conf       # mis. tambah: 1101 br br-sao.prod.surfshark.com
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
tailshark passwd [--set]   password dashboard acak baru (--set: ketik sendiri;
                           bisa juga diganti langsung di dashboard)
```

`/opt/tailshark/scripts/test-exit.sh` mensimulasikan klien exit node di network namespace sementara untuk menguji jalurnya dari ujung ke ujung (TCP, UDP, ICMP).

## Keamanan

- Proxy dan dashboard hanya menerima koneksi dari `allowed_cidrs` dan Tailscale (`100.64.0.0/10`). Sumber lain ditolak.
- Dashboard memakai Basic Auth. Simpan hanya di LAN/tailnet dan jangan dibuka ke internet.
- API engine hanya listen di `127.0.0.1`.
- Jangan pernah commit `wg.conf`: isinya private key Surfshark Anda.

## Catatan dan batasan

- **Batas sesi Surfshark:** Surfshark tampaknya membatasi sekitar 20 sesi WireGuard aktif per key, dan perangkat lain yang memakai key yang sama ikut dihitung. Kalau ada negara yang gagal tersambung, kurangi jumlah negara atau gunakan key kedua. TailShark memakai port UDP tetap per negara (`wg_port_base` + port) supaya restart tidak membuka sesi baru. Setelah `tailshark apply`, tunggu sekitar satu menit sampai semua tersambung lagi.
- **DNS exit node:** lookup DNS klien exit node memakai resolver mesin ini (biasanya router/ISP lokal). Trafik datanya sendiri tetap lewat Surfshark.
- **IPv6** tidak dilewatkan lewat VPN; klien otomatis memakai IPv4.
- `tailshark test` dan dashboard memakai ipinfo.io untuk lokasi. Kalau ipinfo membatasi IP VPN (HTTP 429), hanya IP-nya yang ditampilkan.

## Menghapus

```bash
# Proxmox
pct stop 303 && pct destroy 303

# Debian
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000; nft delete table ip tailshark; systemctl daemon-reload
```

## Lisensi

MIT
