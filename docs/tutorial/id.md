# Tutorial TailShark (Bahasa Indonesia)

🌐 **Bahasa:** [Indonesia](id.md) · [English](en.md) · [Español](es.md) · [中文](zh.md) · [日本語](ja.md)

TailShark menggabungkan **Tailscale** dan **Surfshark VPN** dalam satu mesin kecil. Hasilnya:

1. **Proxy per negara.** Setiap port mewakili satu negara (misalnya `1081` = Singapore, `1085` = Jepang). Satu port bisa dipakai sebagai **HTTP/HTTPS proxy** maupun **SOCKS5**.
2. **Exit node Tailscale.** HP atau laptop Anda di mana pun bisa "keluar" ke internet lewat negara yang Anda pilih.
3. **Dashboard web** untuk memilih negara exit node dan melihat daftar proxy.

---

## Daftar isi

1. [Yang Anda butuhkan](#1-yang-anda-butuhkan)
2. [Mengambil konfigurasi WireGuard dari Surfshark](#2-mengambil-konfigurasi-wireguard-dari-surfshark)
3. [Instalasi](#3-instalasi)
4. [Menyambungkan Tailscale dan mengaktifkan exit node](#4-menyambungkan-tailscale-dan-mengaktifkan-exit-node)
5. [Membuka dashboard](#5-membuka-dashboard)
6. [Memakai proxy](#6-memakai-proxy)
7. [Memakai exit node](#7-memakai-exit-node)
8. [Menambah atau mengganti negara](#8-menambah-atau-mengganti-negara)
9. [Perintah CLI](#9-perintah-cli)
10. [Mengatasi masalah](#10-mengatasi-masalah)
11. [Menghapus TailShark](#11-menghapus-tailshark)

---

## 1. Yang Anda butuhkan

| Kebutuhan | Keterangan |
|---|---|
| Mesin Linux | **Debian 12 atau 13**: bisa LXC Proxmox, VM, atau mini PC. Cukup 1 core, RAM 512 MB, disk 4 GB. |
| `/dev/net/tun` | Wajib ada. Kalau memakai skrip Proxmox dari repo ini, sudah otomatis disiapkan. |
| Akun Surfshark | Langganan aktif. |
| Akun Tailscale | Gratis untuk pemakaian pribadi. |
| Akses root | Untuk instalasi. |

---

## 2. Mengambil konfigurasi WireGuard dari Surfshark

1. Login ke **https://my.surfshark.com**.
2. Buka **VPN → Manual setup → Router** (atau **Desktop or mobile**) → pilih **WireGuard**.
3. Klik **"I don't have a key pair"** → **Generate a new key pair**. Beri nama, misalnya `tailshark`.
4. Pilih lokasi mana saja, misalnya Singapore, lalu klik **Download**.

Anda mendapat file `.conf` seperti ini:

```ini
[Interface]
Address = 10.14.0.2/16
PrivateKey = (rahasia)
DNS = 162.252.172.57, 149.154.159.92

[Peer]
PublicKey = ...
AllowedIPs = 0.0.0.0/0
Endpoint = sg-sng.prod.surfshark.com:51820
```

> 🔒 **`PrivateKey` itu rahasia.** Jangan dibagikan atau di-commit ke Git.
> Satu key bisa dipakai untuk **semua negara**. TailShark otomatis mengganti server dan public key per negara.

Salin file itu ke server, misalnya ke `/root/surfshark.conf`:

```bash
chmod 600 /root/surfshark.conf
```

---

## 3. Instalasi

Pilih **salah satu**.

### Opsi A: Proxmox (membuat LXC baru otomatis)

Jalankan di **host Proxmox** sebagai root:

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

| Argumen | Arti |
|---|---|
| `303` | ID container (pilih yang belum dipakai) |
| `tailshark` | hostname container |
| `/root/surfshark.conf` | file WireGuard dari langkah 2 |
| `local` | storage Proxmox untuk disk container |

Skrip ini membuat LXC Debian unprivileged lengkap dengan `/dev/net/tun`, menyalakannya, lalu memasang TailShark di dalamnya. Di akhir instalasi, **login dashboard** dicetak di layar. Catat login itu.

Cek IP container:

```bash
pct exec 303 -- ip -4 addr show eth0
```

> 💡 Supaya IP-nya tidak berubah, buat **lease DHCP statis** di router Anda untuk MAC address container ini.

### Opsi B: Debian yang sudah ada

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

Installer akan:
- memasang engine proxy, Tailscale, Python 3 dan nftables dari repo resminya,
- menyalin aplikasi ke `/opt/tailshark` dan konfigurasi ke `/etc/tailshark`,
- mengunduh daftar server Surfshark,
- membuat password dashboard,
- menyalakan semua service.

Installer **aman dijalankan ulang**. Pengaturan dan daftar negara Anda tidak ditimpa.

---

## 4. Menyambungkan Tailscale dan mengaktifkan exit node

Di dalam mesin TailShark (untuk LXC: `pct enter 303`):

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

1. Perintah ini mencetak link `https://login.tailscale.com/a/...`. Buka link itu di browser lalu login.
2. Buka **https://login.tailscale.com/admin/machines**, cari mesin `tailshark`, klik **⋯ → Edit route settings**, lalu centang **Use as exit node**.
   (Kalau akun Anda memakai *autoApprovers*, langkah ini tidak perlu.)

Cek statusnya:

```bash
tailshark status
```

Hasil yang benar menampilkan `exit-node=True`.

---

## 5. Membuka dashboard

Buka di browser:

- dari jaringan rumah/kantor: `http://<IP-LAN-TailShark>:8080`
- dari mana saja lewat Tailscale: `http://tailshark:8080` atau `http://<IP-Tailscale>:8080`

Login dengan user **`admin`** dan password yang dicetak installer. Lupa password? Buat yang baru:

```bash
tailshark passwd
```

Dashboard berisi:

| Bagian | Fungsi |
|---|---|
| **Exit node Tailscale** | Klik satu negara untuk memindahkan exit node; perubahan langsung berlaku. **Tes latensi** mengukur kecepatan respons tiap negara. "ISP rumah" = tanpa VPN. |
| **Daftar proxy** | Alamat setiap port (LAN dan Tailscale). Klik alamat untuk menyalin. **Tes** menampilkan IP keluar negara itu. |

---

## 6. Memakai proxy

Format alamat: **`<IP-TailShark>:<port>`**, contoh `10.10.10.12:1085` (Jepang).
Setiap port bisa dipakai sebagai **HTTP proxy** maupun **SOCKS5**, jadi pilih yang didukung aplikasi Anda.

### Firefox
**Settings → General → Network Settings → Settings…** → **Manual proxy configuration**
- HTTP Proxy: `10.10.10.12` Port `1085`, lalu centang **Also use this proxy for HTTPS**
- atau isi SOCKS Host `10.10.10.12` Port `1085`, pilih **SOCKS v5**, dan centang **Proxy DNS when using SOCKS v5**

### Chrome / Edge
Keduanya memakai proxy sistem. Untuk ganti negara dengan cepat, gunakan ekstensi pengelola proxy (misalnya *ZeroOmega* atau *FoxyProxy*) dan buat satu profil per port.

### Windows (seluruh sistem)
**Settings → Network & Internet → Proxy → Manual proxy setup → Set up**: Address `10.10.10.12`, Port `1085`.

### Android / iOS (Wi-Fi)
Buka Wi-Fi → ubah jaringan → **Proxy: Manual** → Hostname `10.10.10.12`, Port `1085`.

### Terminal / skrip
```bash
curl -x http://10.10.10.12:1085 https://ipinfo.io        # HTTP proxy
curl -x socks5h://10.10.10.12:1085 https://ipinfo.io     # SOCKS5
```

> 🔒 Proxy hanya menerima koneksi dari jaringan di `allowed_cidrs` (lihat `/etc/tailshark/tailshark.conf`) dan dari Tailscale. Perangkat lain ditolak.

---

## 7. Memakai exit node

Exit node membuat **semua** internet perangkat lewat negara yang dipilih di dashboard, tanpa setting proxy per aplikasi.

| Perangkat | Caranya |
|---|---|
| **Windows / macOS** | Klik ikon Tailscale di tray/menu bar → **Exit node** → pilih `tailshark` |
| **Android / iOS** | Buka aplikasi Tailscale → **Exit Node** → pilih `tailshark` |
| **Linux** | `sudo tailscale set --exit-node=tailshark --exit-node-allow-lan-access` |

Ganti negara dari **dashboard**, atau lewat CLI di mesin TailShark:

```bash
tailshark exit            # lihat negara sekarang dan pilihan yang ada
tailshark exit wg-jp      # pindah ke Jepang
tailshark exit direct-isp # keluar lewat ISP rumah (tanpa VPN)
```

Cek di perangkat Anda: buka https://ipinfo.io, negaranya harus sesuai pilihan.

> Untuk mematikan exit node, pilih **None** di menu Exit node Tailscale.

---

## 8. Menambah atau mengganti negara

Daftar negara ada di `/etc/tailshark/countries.conf`:

```
# <port> <tag> <server-surfshark>
1081    sg   sg-sng.prod.surfshark.com
1085    jp   jp-tok.prod.surfshark.com
```

1. Cari nama server:
   ```bash
   tailshark servers TR      # kode negara 2 huruf
   ```
2. Tambahkan satu baris, misalnya `1101 br br-sao.prod.surfshark.com`.
3. Terapkan:
   ```bash
   tailshark apply
   ```

Tag (`br`) harus unik dan port tidak boleh bentrok. Dashboard otomatis ikut diperbarui.

Daftar server Surfshark sesekali berubah. Perbarui dengan:

```bash
tailshark update-servers && tailshark apply
```

---

## 9. Perintah CLI

| Perintah | Fungsi |
|---|---|
| `tailshark status` | status service, Tailscale dan exit node |
| `tailshark test` | tes semua port + jalur exit node, menampilkan IP & negara |
| `tailshark exit [TAG]` | lihat atau ganti negara exit node |
| `tailshark apply` | terapkan perubahan konfigurasi (restart service) |
| `tailshark servers [CC]` | daftar server Surfshark |
| `tailshark update-servers` | unduh daftar server terbaru |
| `tailshark passwd [--set]` | password dashboard acak baru (`--set`: ketik sendiri). Bisa juga diganti di dashboard, kartu *Ganti password dashboard*. |
| `/opt/tailshark/scripts/test-exit.sh` | simulasi klien exit node (TCP, UDP, ICMP) |

Pengaturan lain ada di `/etc/tailshark/tailshark.conf`: jaringan yang diizinkan, port dashboard, dan negara exit default.

---

## 10. Mengatasi masalah

| Gejala | Penyebab & solusi |
|---|---|
| **Satu atau beberapa negara `FAILED`** | Surfshark tampaknya membatasi sekitar **20 sesi aktif per key**. Hitung juga perangkat lain yang memakai key yang sama (misalnya router). Kurangi jumlah negara, atau buat key kedua di Surfshark. Setelah `tailshark apply`, tunggu sekitar 1 menit sampai semua tersambung lagi. |
| `tailshark test` menampilkan **`(location n/a)`** | Tunnel-nya jalan, hanya ipinfo.io yang membatasi IP VPN (HTTP 429). Tidak perlu diperbaiki. |
| **Lokasi tidak sesuai** (mis. Thailand → Singapore) | Itu lokasi virtual dari Surfshark. Pilih negara lain kalau butuh IP lokal asli. |
| Dashboard **403 Forbidden** | IP Anda tidak ada di `allowed_cidrs`. Tambahkan jaringan Anda di `/etc/tailshark/tailshark.conf`, lalu `tailshark apply`. |
| Dashboard minta login terus | Password salah. Jalankan `tailshark passwd`. |
| Exit node tidak muncul di perangkat | Exit node belum disetujui. Lihat langkah 4, bagian admin console. |
| Exit node terpilih tapi tidak ada internet | Jalankan `/opt/tailshark/scripts/test-exit.sh` dan `tailshark exit` (cek negara yang dipilih jalan di `tailshark test`). |
| Error `/dev/net/tun missing` | LXC belum diberi akses tun. Tambahkan di `/etc/pve/lxc/<id>.conf`:<br>`lxc.cgroup2.devices.allow: c 10:200 rwm`<br>`lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file` |
| Melihat log | `journalctl -u sing-box -u tailshark-dash -f` |

---

## 11. Menghapus TailShark

**LXC Proxmox** (hapus seluruh container):

```bash
pct stop 303 && pct destroy 303
```

Lalu hapus mesin `tailshark` di admin console Tailscale.

**Debian biasa:**

```bash
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service \
       /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000 2>/dev/null; nft delete table ip tailshark 2>/dev/null
systemctl daemon-reload
apt remove sing-box tailscale   # opsional
```

Di Surfshark, Anda bisa mencabut key-nya lewat **Manual setup → WireGuard → key pair → Delete**.
