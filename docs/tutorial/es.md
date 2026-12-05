# Tutorial de TailShark (Español)

🌐 **Idioma:** [Indonesia](id.md) · [English](en.md) · [Español](es.md) · [中文](zh.md) · [日本語](ja.md)

TailShark combina **Tailscale** y **Surfshark VPN** en una sola máquina pequeña. Obtienes:

1. **Un proxy por país.** Cada puerto es un país (por ejemplo `1081` = Singapur, `1085` = Japón) y cada puerto funciona como **proxy HTTP/HTTPS** y como **SOCKS5**.
2. **Un exit node de Tailscale.** Tu teléfono o portátil, estés donde estés, puede salir a internet por el país que elijas.
3. **Un panel web** para elegir el país del exit node y ver la lista de proxies.

---

## Contenido

1. [Qué necesitas](#1-qué-necesitas)
2. [Obtener la configuración WireGuard de Surfshark](#2-obtener-la-configuración-wireguard-de-surfshark)
3. [Instalación](#3-instalación)
4. [Conectar Tailscale y activar el exit node](#4-conectar-tailscale-y-activar-el-exit-node)
5. [Abrir el panel](#5-abrir-el-panel)
6. [Usar los proxies](#6-usar-los-proxies)
7. [Usar el exit node](#7-usar-el-exit-node)
8. [Añadir o cambiar países](#8-añadir-o-cambiar-países)
9. [Comandos CLI](#9-comandos-cli)
10. [Solución de problemas](#10-solución-de-problemas)
11. [Desinstalar](#11-desinstalar)

---

## 1. Qué necesitas

| Requisito | Notas |
|---|---|
| Una máquina Linux | **Debian 12 o 13**: un LXC de Proxmox, una VM o un mini PC. Bastan 1 núcleo, 512 MB de RAM y 4 GB de disco. |
| `/dev/net/tun` | Obligatorio. El script de Proxmox de este repositorio lo configura por ti. |
| Cuenta de Surfshark | Suscripción activa. |
| Cuenta de Tailscale | Gratis para uso personal. |
| Acceso root | Para la instalación. |

---

## 2. Obtener la configuración WireGuard de Surfshark

1. Inicia sesión en **https://my.surfshark.com**.
2. Abre **VPN → Manual setup → Router** (o **Desktop or mobile**) → elige **WireGuard**.
3. Pulsa **"I don't have a key pair"** → **Generate a new key pair**. Ponle un nombre, por ejemplo `tailshark`.
4. Elige cualquier ubicación (por ejemplo Singapur) y pulsa **Download**.

Obtendrás un archivo `.conf` como este:

```ini
[Interface]
Address = 10.14.0.2/16
PrivateKey = (secreto)
DNS = 162.252.172.57, 149.154.159.92

[Peer]
PublicKey = ...
AllowedIPs = 0.0.0.0/0
Endpoint = sg-sng.prod.surfshark.com:51820
```

> 🔒 **La `PrivateKey` es secreta.** No la compartas ni la subas a Git.
> Una sola clave sirve para **todos los países**: TailShark cambia automáticamente el servidor y su clave pública para cada país.

Copia el archivo a tu servidor, por ejemplo `/root/surfshark.conf`, y ejecuta:

```bash
chmod 600 /root/surfshark.conf
```

---

## 3. Instalación

Elige **una** opción.

### Opción A: Proxmox (crea un LXC nuevo automáticamente)

Ejecuta en el **host Proxmox** como root:

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

| Argumento | Significado |
|---|---|
| `303` | ID del contenedor (elige uno libre) |
| `tailshark` | nombre de host del contenedor |
| `/root/surfshark.conf` | el archivo WireGuard del paso 2 |
| `local` | almacenamiento de Proxmox para el disco |

El script crea un LXC Debian sin privilegios con `/dev/net/tun`, lo arranca e instala TailShark dentro. Al final muestra el **usuario y contraseña del panel**. Apúntalos.

Para ver la IP del contenedor:

```bash
pct exec 303 -- ip -4 addr show eth0
```

> 💡 Para que la IP no cambie, crea una **reserva DHCP estática** en tu router para la MAC del contenedor.

### Opción B: Una máquina Debian existente

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

El instalador:
- instala el motor de proxy, Tailscale, Python 3 y nftables desde sus repositorios oficiales,
- copia la aplicación a `/opt/tailshark` y la configuración a `/etc/tailshark`,
- descarga la lista de servidores de Surfshark,
- crea una contraseña para el panel,
- arranca todos los servicios.

Puedes **volver a ejecutar el instalador sin problema**: nunca sobrescribe tu configuración ni tu lista de países.

---

## 4. Conectar Tailscale y activar el exit node

Dentro de la máquina TailShark (en un LXC: `pct enter 303`):

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

1. El comando muestra un enlace `https://login.tailscale.com/a/...`. Ábrelo e inicia sesión.
2. Ve a **https://login.tailscale.com/admin/machines**, busca `tailshark`, pulsa **⋯ → Edit route settings** y marca **Use as exit node**.
   (Si tu tailnet usa *autoApprovers*, puedes saltarte este paso.)

Comprueba:

```bash
tailshark status
```

Debe aparecer `exit-node=True`.

---

## 5. Abrir el panel

Abre en el navegador:

- desde tu red de casa u oficina: `http://<IP-LAN-de-TailShark>:8080`
- desde cualquier lugar vía Tailscale: `http://tailshark:8080` o `http://<IP-Tailscale>:8080`

Usuario **`admin`** y la contraseña que mostró el instalador. ¿La olvidaste? Crea una nueva:

```bash
tailshark passwd
```

El panel está en indonesio; sus etiquetas aparecen abajo en *cursiva*:

| Sección | Qué hace |
|---|---|
| **Exit node de Tailscale** (*Exit node Tailscale*) | Pulsa un país para mover el exit node; el cambio se aplica al instante. *Tes latensi* mide el tiempo de respuesta de cada país. *ISP rumah* (ISP de casa) significa sin VPN. |
| **Lista de proxies** (*Daftar proxy*) | La dirección de cada puerto (LAN y Tailscale). Pulsa una dirección para copiarla. *Tes* muestra la IP pública de ese país; *Tes semua* los prueba todos. |

---

## 6. Usar los proxies

Formato de dirección: **`<IP-TailShark>:<puerto>`**, por ejemplo `10.10.10.12:1085` (Japón).
Cada puerto funciona como **proxy HTTP** y como **SOCKS5**: usa el que admita tu aplicación.

### Firefox
**Ajustes → General → Configuración de red → Configuración…** → **Configuración manual del proxy**
- Proxy HTTP `10.10.10.12`, puerto `1085`, y marca **Usar también este proxy para HTTPS**
- o servidor SOCKS `10.10.10.12`, puerto `1085`, elige **SOCKS v5** y marca **Proxy DNS al usar SOCKS v5**

### Chrome / Edge
Usan el proxy del sistema. Para cambiar de país rápido, usa una extensión gestora de proxies (por ejemplo *ZeroOmega* o *FoxyProxy*) con un perfil por puerto.

### Windows (todo el sistema)
**Configuración → Red e Internet → Proxy → Configuración manual del proxy → Configurar**: dirección `10.10.10.12`, puerto `1085`.

### Android / iOS (Wi-Fi)
Wi-Fi → modificar red → **Proxy: Manual** → nombre de host `10.10.10.12`, puerto `1085`.

### Terminal / scripts
```bash
curl -x http://10.10.10.12:1085 https://ipinfo.io        # proxy HTTP
curl -x socks5h://10.10.10.12:1085 https://ipinfo.io     # SOCKS5
```

> 🔒 Los proxies solo aceptan conexiones de las redes en `allowed_cidrs` (ver `/etc/tailshark/tailshark.conf`) y de Tailscale. El resto se rechaza.

---

## 7. Usar el exit node

El exit node envía **todo** el tráfico de internet del dispositivo por el país elegido en el panel, sin configurar un proxy en cada aplicación.

| Dispositivo | Cómo |
|---|---|
| **Windows / macOS** | Icono de Tailscale en la bandeja/barra de menús → **Exit node** → `tailshark` |
| **Android / iOS** | App de Tailscale → **Exit Node** → `tailshark` |
| **Linux** | `sudo tailscale set --exit-node=tailshark --exit-node-allow-lan-access` |

Cambia el país en el **panel** o con la CLI en la máquina TailShark:

```bash
tailshark exit            # ver el país actual y las opciones
tailshark exit wg-jp      # cambiar a Japón
tailshark exit direct-isp # salir por el ISP de casa (sin VPN)
```

Compruébalo en tu dispositivo: abre https://ipinfo.io y el país debe coincidir.

> Para dejar de usarlo, elige **None** en el menú Exit node de Tailscale.

---

## 8. Añadir o cambiar países

Los países están en `/etc/tailshark/countries.conf`:

```
# <puerto> <etiqueta> <servidor-surfshark>
1081    sg   sg-sng.prod.surfshark.com
1085    jp   jp-tok.prod.surfshark.com
```

1. Busca el nombre del servidor:
   ```bash
   tailshark servers TR      # código de país de 2 letras
   ```
2. Añade una línea, por ejemplo `1101 br br-sao.prod.surfshark.com`.
3. Aplica:
   ```bash
   tailshark apply
   ```

Cada etiqueta (`br`) debe ser única y los puertos no deben repetirse. El panel se actualiza solo.

La lista de servidores de Surfshark cambia de vez en cuando. Actualízala con:

```bash
tailshark update-servers && tailshark apply
```

---

## 9. Comandos CLI

| Comando | Qué hace |
|---|---|
| `tailshark status` | estado de servicios, Tailscale y exit node |
| `tailshark test` | prueba todos los puertos y la ruta del exit node, mostrando IP y país |
| `tailshark exit [TAG]` | ver o cambiar el país del exit node |
| `tailshark apply` | aplicar cambios de configuración (reinicia servicios) |
| `tailshark servers [CC]` | listar servidores de Surfshark |
| `tailshark update-servers` | descargar la lista de servidores más reciente |
| `tailshark passwd [--set]` | nueva contraseña aleatoria (`--set`: escribe la tuya). También se cambia en el panel, tarjeta *Ganti password dashboard*. |
| `/opt/tailshark/scripts/test-exit.sh` | simular un cliente del exit node (TCP, UDP, ICMP) |

Hay más ajustes en `/etc/tailshark/tailshark.conf`: redes permitidas, puerto del panel y país de salida por defecto.

---

## 10. Solución de problemas

| Síntoma | Causa y solución |
|---|---|
| **Uno o varios países `FAILED`** | Surfshark parece permitir unas **20 sesiones activas por clave**, y otros dispositivos que usan la misma clave (un router, por ejemplo) también cuentan. Usa menos países o genera una segunda clave. Tras `tailshark apply`, espera alrededor de 1 minuto a que todo reconecte. |
| `tailshark test` muestra **`(location n/a)`** | El túnel funciona; ipinfo.io solo limita la IP de la VPN (HTTP 429). No hay nada que arreglar. |
| **Ubicación incorrecta** (p. ej. Tailandia → Singapur) | Es una ubicación virtual de Surfshark. Elige otro país si necesitas una IP local real. |
| Panel **403 Forbidden** | Tu IP no está en `allowed_cidrs`. Añade tu red en `/etc/tailshark/tailshark.conf` y ejecuta `tailshark apply`. |
| El panel pide usuario una y otra vez | Contraseña incorrecta. Ejecuta `tailshark passwd`. |
| El exit node no aparece en el dispositivo | Aún no está aprobado. Ver paso 4 (consola de administración). |
| Exit node elegido pero sin internet | Ejecuta `/opt/tailshark/scripts/test-exit.sh` y `tailshark exit` (comprueba que el país elegido funciona en `tailshark test`). |
| Error `/dev/net/tun missing` | El LXC no tiene acceso a tun. Añade en `/etc/pve/lxc/<id>.conf`:<br>`lxc.cgroup2.devices.allow: c 10:200 rwm`<br>`lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file` |
| Ver registros | `journalctl -u sing-box -u tailshark-dash -f` |

---

## 11. Desinstalar

**LXC de Proxmox** (borra todo el contenedor):

```bash
pct stop 303 && pct destroy 303
```

Después elimina la máquina `tailshark` en la consola de administración de Tailscale.

**Debian normal:**

```bash
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service \
       /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000 2>/dev/null; nft delete table ip tailshark 2>/dev/null
systemctl daemon-reload
apt remove sing-box tailscale   # opcional
```

En Surfshark puedes revocar la clave en **Manual setup → WireGuard → key pair → Delete**.
