# TailShark

🌐 [English](README.md) · [Bahasa Indonesia](README.id.md) · **Español** · [中文](README.zh.md) · [日本語](README.ja.md)

**Tailscale + Surfshark VPN en una pequeña máquina Debian (LXC o VM).**

- **Proxies por país.** Cada puerto es un país de Surfshark y cada puerto sirve como **proxy HTTP/HTTPS** y como **SOCKS5**.
- **Exit node de Tailscale.** Los dispositivos de tu tailnet pueden usar esta máquina como exit node, y tú eliges el país de salida.
- **Panel web.** Cambia el país de salida con un clic, mide la latencia y consulta todos los proxies con su dirección.
- **CLI `tailshark`.** Aplica la configuración, prueba cada país, cambia el exit node y actualiza la lista de servidores.

Todos los países funcionan con **una sola clave WireGuard de Surfshark**. WireGuard corre en espacio de usuario dentro del motor, así que no necesitas una interfaz del kernel por país.

```
                         ┌──────────────── TailShark (LXC) ─────────────────┐
 LAN / tailnet ──► :1081 ─┤ mixed proxy ─┐                                    │
                 ► :1082 ─┤ mixed proxy ─┼─► WireGuard userspace ─► Surfshark SG / ID / JP ...
                 ► ...    │              │                                    │
 tailnet exit ──► tailscale0 ─► ip rule ─► TUN tsktun ─► selector "exit" ─┘   │
 browser ──────► :8080 dashboard ─► Clash API (127.0.0.1:9090)                │
                         └────────────────────────────────────────────────────┘
```

El motor es [sing-box](https://sing-box.sagernet.org/), instalado desde su repositorio oficial. TailShark genera su configuración y añade el enrutamiento del exit node, el panel y la CLI.

📖 **Tutorial paso a paso:** [Español](docs/tutorial/es.md) · [English](docs/tutorial/en.md) · [Indonesia](docs/tutorial/id.md) · [中文](docs/tutorial/zh.md) · [日本語](docs/tutorial/ja.md)

---

## Requisitos

- Debian 12 o 13 (LXC sin privilegios o VM) con acceso a `/dev/net/tun`. Bastan 1 núcleo, 512 MB de RAM y 4 GB de disco.
- Suscripción a Surfshark y una configuración WireGuard manual
- Cuenta de Tailscale
- Acceso root

## Instalación

### 1. Obtén tu configuración WireGuard de Surfshark

1. Entra en **https://my.surfshark.com** → **VPN → Manual setup → Router** → **WireGuard**.
2. **I don't have a key pair** → **Generate a new key pair** (por ejemplo `tailshark`).
3. Elige cualquier ubicación y descarga (**Download**) el archivo `.conf`.
4. Cópialo al servidor y ejecuta `chmod 600 /root/surfshark.conf`.

Una sola clave sirve para todos los países. Mantén la `PrivateKey` en secreto.

### 2. Instala TailShark

**Opción A: host Proxmox (crea el LXC por ti)**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

Los argumentos son: ID del contenedor, nombre de host, archivo WireGuard y almacenamiento de Proxmox. El script crea un LXC Debian sin privilegios con `/dev/net/tun`, lo arranca y ejecuta el instalador dentro.

**Opción B: una máquina Debian existente**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

El instalador añade el motor, Tailscale, Python 3 y nftables desde sus repositorios oficiales, e instala la aplicación en `/opt/tailshark` y la configuración en `/etc/tailshark`. Después descarga la lista de servidores de Surfshark, crea una contraseña para el panel y arranca los servicios. Puedes volver a ejecutarlo sin problema: conserva tu configuración y tu lista de países.

Al final muestra el **usuario y contraseña del panel**. Apúntalos.

### 3. Conecta Tailscale y activa el exit node

Dentro de la máquina TailShark (en un LXC: `pct enter 303`):

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

Abre el enlace que aparece para iniciar sesión. Luego, en la [consola de administración de Tailscale](https://login.tailscale.com/admin/machines), abre `tailshark` → **Edit route settings** → marca **Use as exit node** (no hace falta si usas autoApprovers).

### 4. Comprueba que todo funciona

```bash
tailshark status     # servicios, Tailscale, exit node
tailshark test       # IP pública y país de cada puerto
```

### 5. Úsalo

- **Panel:** `http://<ip-tailshark>:8080` o `http://tailshark:8080` vía Tailscale (usuario `admin`).
- **Proxy:** `<ip-tailshark>:<puerto>`, como proxy HTTP o SOCKS5. Por ejemplo:
  ```bash
  curl -x http://10.10.10.12:1085 https://ipinfo.io
  curl -x socks5h://10.10.10.12:1085 https://ipinfo.io
  ```
- **Exit node:** en cualquier dispositivo del tailnet elige **Exit node → tailshark**, y luego el país en el panel o con `tailshark exit wg-jp`.

> 💡 Reserva una IP DHCP estática para la máquina en tu router para que su IP no cambie.

## Países por defecto

Cada puerto sirve HTTP/HTTPS **y** SOCKS5.

| Puerto | País | Puerto | País | Puerto | País | Puerto | País |
|---|---|---|---|---|---|---|---|
| 1081 | Singapur | 1086 | Corea del Sur | 1091 | Reino Unido | 1096 | Nueva Zelanda |
| 1082 | Indonesia | 1087 | Hong Kong | 1092 | Alemania | 1097 | EAU* |
| 1083 | Malasia | 1088 | Australia | 1093 | Países Bajos | 1098 | Taiwán |
| 1084 | Tailandia* | 1089 | EE. UU. (Los Ángeles) | 1094 | Turquía | 1099 | Francia |
| 1085 | Japón | 1090 | EE. UU. (Nueva York) | 1095 | India* | 1100 | Canadá |

\* Ubicación virtual de Surfshark: la IP aparece en otro país (Tailandia → Singapur, India → Londres, EAU → Milán).

## Configuración

Todo está en `/etc/tailshark`:

| Archivo | Contenido |
|---|---|
| `wg.conf` | tu configuración WireGuard de Surfshark (secreta, modo 600) |
| `countries.conf` | lista de países: `<puerto> <etiqueta> <servidor-surfshark>` |
| `tailshark.conf` | redes permitidas, puerto del panel, país de salida por defecto |
| `servers.json` | lista de servidores de Surfshark (`tailshark update-servers`) |
| `auth`, `clash-secret` | acceso al panel y secreto de la API del motor (generados) |

Para añadir o cambiar un país:

```bash
tailshark servers BR                     # busca un servidor por código de país
nano /etc/tailshark/countries.conf       # p. ej. añade: 1101 br br-sao.prod.surfshark.com
tailshark apply
```

## CLI

```
tailshark apply            regenera la configuración del motor y reinicia los servicios
tailshark test             prueba cada puerto y la ruta del exit node
tailshark exit [TAG]       ver o cambiar el país del exit node (p. ej. wg-jp, direct-isp)
tailshark status           estado de servicios, Tailscale y exit node
tailshark servers [CC]     lista los servidores de Surfshark
tailshark update-servers   descarga la lista de servidores más reciente
tailshark passwd [--set]   nueva contraseña aleatoria del panel (--set: escribe la tuya;
                           también se puede cambiar en el panel)
```

`/opt/tailshark/scripts/test-exit.sh` simula un cliente del exit node en un namespace de red temporal para probar esa ruta de extremo a extremo (TCP, UDP, ICMP).

## Seguridad

- Los proxies y el panel solo aceptan conexiones de `allowed_cidrs` y de Tailscale (`100.64.0.0/10`); el resto se rechaza.
- El panel usa Basic Auth. Mantenlo en tu LAN/tailnet y nunca lo expongas a internet.
- La API del motor solo escucha en `127.0.0.1`.
- Nunca subas `wg.conf` a Git: contiene tu clave privada de Surfshark.

## Notas y limitaciones

- **Límite de sesiones de Surfshark:** Surfshark parece permitir unas 20 sesiones WireGuard activas por clave, y otros dispositivos con la misma clave también cuentan. Si un país no conecta, usa menos países o una segunda clave. TailShark usa un puerto UDP fijo por país (`wg_port_base` + puerto) para que un reinicio no abra sesiones nuevas. Tras `tailshark apply`, espera alrededor de un minuto a que todo reconecte.
- **DNS del exit node:** las consultas DNS de los clientes del exit node usan el resolvedor de esta máquina (normalmente tu router/ISP local). El tráfico de datos sigue saliendo por Surfshark.
- **IPv6** no se enruta por la VPN; los clientes usan IPv4.
- `tailshark test` y el panel usan ipinfo.io para la ubicación. Si limita una IP de la VPN (HTTP 429), solo se muestra la IP.

## Desinstalar

```bash
# Proxmox
pct stop 303 && pct destroy 303

# Debian
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000; nft delete table ip tailshark; systemctl daemon-reload
```

## Licencia

MIT
