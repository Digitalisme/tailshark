# TailShark 教程（简体中文）

🌐 **语言：** [Indonesia](id.md) · [English](en.md) · [Español](es.md) · [中文](zh.md) · [日本語](ja.md)

TailShark 把 **Tailscale** 和 **Surfshark VPN** 放在同一台小机器上，提供：

1. **按国家划分的代理。** 每个端口对应一个国家（例如 `1081` = 新加坡，`1085` = 日本），每个端口同时支持 **HTTP/HTTPS 代理** 和 **SOCKS5**。
2. **Tailscale 出口节点（exit node）。** 无论身在何处，你的手机或电脑都能经由你选定的国家访问互联网。
3. **Web 管理面板**，用于选择出口节点的国家并查看代理列表。

---

## 目录

1. [准备工作](#1-准备工作)
2. [从 Surfshark 获取 WireGuard 配置](#2-从-surfshark-获取-wireguard-配置)
3. [安装](#3-安装)
4. [连接 Tailscale 并启用出口节点](#4-连接-tailscale-并启用出口节点)
5. [打开管理面板](#5-打开管理面板)
6. [使用代理](#6-使用代理)
7. [使用出口节点](#7-使用出口节点)
8. [添加或更换国家](#8-添加或更换国家)
9. [命令行（CLI）](#9-命令行cli)
10. [故障排查](#10-故障排查)
11. [卸载](#11-卸载)

---

## 1. 准备工作

| 需求 | 说明 |
|---|---|
| 一台 Linux 机器 | **Debian 12 或 13**：Proxmox LXC、虚拟机或迷你主机均可。1 核、512 MB 内存、4 GB 磁盘即可。 |
| `/dev/net/tun` | 必须。本仓库的 Proxmox 脚本会自动配置。 |
| Surfshark 账户 | 有效订阅。 |
| Tailscale 账户 | 个人使用免费。 |
| root 权限 | 安装时需要。 |

---

## 2. 从 Surfshark 获取 WireGuard 配置

1. 登录 **https://my.surfshark.com**。
2. 打开 **VPN → Manual setup → Router**（或 **Desktop or mobile**）→ 选择 **WireGuard**。
3. 点击 **"I don't have a key pair"** → **Generate a new key pair**，起个名字，例如 `tailshark`。
4. 任选一个地区（例如新加坡），点击 **Download**。

你会得到一个类似这样的 `.conf` 文件：

```ini
[Interface]
Address = 10.14.0.2/16
PrivateKey = （机密）
DNS = 162.252.172.57, 149.154.159.92

[Peer]
PublicKey = ...
AllowedIPs = 0.0.0.0/0
Endpoint = sg-sng.prod.surfshark.com:51820
```

> 🔒 **`PrivateKey` 是机密信息。** 不要分享，也不要提交到 Git。
> 一个密钥即可用于**所有国家**，TailShark 会为每个国家自动切换服务器及其公钥。

把文件复制到服务器，例如 `/root/surfshark.conf`，然后执行：

```bash
chmod 600 /root/surfshark.conf
```

---

## 3. 安装

**二选一**。

### 方案 A：Proxmox（自动创建新的 LXC）

在 **Proxmox 宿主机**上以 root 身份运行：

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

| 参数 | 含义 |
|---|---|
| `303` | 容器 ID（选一个未使用的） |
| `tailshark` | 容器主机名 |
| `/root/surfshark.conf` | 第 2 步得到的 WireGuard 文件 |
| `local` | 存放容器磁盘的 Proxmox 存储 |

脚本会创建带 `/dev/net/tun` 的非特权 Debian LXC，启动后在其中安装 TailShark。最后会显示**管理面板的登录信息**，请记下来。

查看容器 IP：

```bash
pct exec 303 -- ip -4 addr show eth0
```

> 💡 为避免 IP 变化，请在路由器上为该容器的 MAC 地址设置**静态 DHCP 分配**。

### 方案 B：已有的 Debian 机器

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

安装程序会：
- 从官方软件源安装代理引擎、Tailscale、Python 3 和 nftables；
- 把程序复制到 `/opt/tailshark`，配置放到 `/etc/tailshark`；
- 下载 Surfshark 服务器列表；
- 生成管理面板密码；
- 启动所有服务。

安装程序**可以安全地重复运行**，不会覆盖你的设置和国家列表。

---

## 4. 连接 Tailscale 并启用出口节点

在 TailShark 机器内（LXC 可用 `pct enter 303` 进入）：

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

1. 命令会输出一个 `https://login.tailscale.com/a/...` 链接，打开并登录。
2. 前往 **https://login.tailscale.com/admin/machines**，找到 `tailshark`，点击 **⋯ → Edit route settings**，勾选 **Use as exit node**。
   （如果你的 tailnet 配置了 *autoApprovers*，可跳过此步。）

检查：

```bash
tailshark status
```

应显示 `exit-node=True`。

---

## 5. 打开管理面板

在浏览器中打开：

- 在家庭/办公室网络内：`http://<TailShark局域网IP>:8080`
- 通过 Tailscale 从任何地方访问：`http://tailshark:8080` 或 `http://<Tailscale-IP>:8080`

用户名 **`admin`**，密码为安装程序显示的密码。忘记了？生成新密码：

```bash
tailshark passwd
```

面板界面为印尼语，界面上的标签以*斜体*标出：

| 区块 | 功能 |
|---|---|
| **Tailscale 出口节点**（*Exit node Tailscale*） | 点击某个国家即可切换出口节点，立即生效。*Tes latensi*（测试延迟）测量每个国家的响应时间。*ISP rumah*（家庭宽带）表示不走 VPN。 |
| **代理列表**（*Daftar proxy*） | 每个端口的地址（局域网和 Tailscale），点击地址即可复制。*Tes*（测试）显示该国家的公网 IP，*Tes semua* 测试全部。 |

---

## 6. 使用代理

地址格式：**`<TailShark-IP>:<端口>`**，例如 `10.10.10.12:1085`（日本）。
每个端口同时支持 **HTTP 代理** 和 **SOCKS5**，按应用支持的类型选择即可。

### Firefox
**设置 → 常规 → 网络设置 → 设置…** → **手动配置代理**
- HTTP 代理 `10.10.10.12`，端口 `1085`，并勾选 **也将此代理用于 HTTPS**
- 或 SOCKS 主机 `10.10.10.12`，端口 `1085`，选择 **SOCKS v5**，并勾选 **使用 SOCKS v5 时代理 DNS 查询**

### Chrome / Edge
二者使用系统代理。想快速切换国家，可使用代理管理扩展（例如 *ZeroOmega* 或 *FoxyProxy*），每个端口建一个配置。

### Windows（全局）
**设置 → 网络和 Internet → 代理 → 手动设置代理 → 设置**：地址 `10.10.10.12`，端口 `1085`。

### Android / iOS（Wi-Fi）
Wi-Fi → 修改网络 → **代理：手动** → 主机名 `10.10.10.12`，端口 `1085`。

### 终端 / 脚本
```bash
curl -x http://10.10.10.12:1085 https://ipinfo.io        # HTTP 代理
curl -x socks5h://10.10.10.12:1085 https://ipinfo.io     # SOCKS5
```

> 🔒 代理只接受 `allowed_cidrs` 中的网络（见 `/etc/tailshark/tailshark.conf`）和 Tailscale 的连接，其他来源一律拒绝。

---

## 7. 使用出口节点

出口节点会让设备的**全部**流量经由面板中选定的国家访问互联网，无需在每个应用里设置代理。

| 设备 | 方法 |
|---|---|
| **Windows / macOS** | 托盘/菜单栏中的 Tailscale 图标 → **Exit node** → `tailshark` |
| **Android / iOS** | Tailscale 应用 → **Exit Node** → `tailshark` |
| **Linux** | `sudo tailscale set --exit-node=tailshark --exit-node-allow-lan-access` |

在**管理面板**中切换国家，或在 TailShark 机器上用命令行：

```bash
tailshark exit            # 查看当前国家和可选项
tailshark exit wg-jp      # 切换到日本
tailshark exit direct-isp # 走家庭宽带（不走 VPN）
```

在设备上打开 https://ipinfo.io 确认，国家应与所选一致。

> 要停止使用出口节点，在 Tailscale 的 Exit node 菜单中选择 **None**。

---

## 8. 添加或更换国家

国家列表在 `/etc/tailshark/countries.conf`：

```
# <端口> <标签> <surfshark服务器>
1081    sg   sg-sng.prod.surfshark.com
1085    jp   jp-tok.prod.surfshark.com
```

1. 查找服务器名称：
   ```bash
   tailshark servers TR      # 两位国家代码
   ```
2. 添加一行，例如 `1101 br br-sao.prod.surfshark.com`。
3. 应用：
   ```bash
   tailshark apply
   ```

标签（`br`）必须唯一，端口不能重复。管理面板会自动更新。

Surfshark 的服务器列表会不时变化，可这样更新：

```bash
tailshark update-servers && tailshark apply
```

---

## 9. 命令行（CLI）

| 命令 | 功能 |
|---|---|
| `tailshark status` | 服务、Tailscale 及出口节点状态 |
| `tailshark test` | 测试所有端口和出口节点链路，显示 IP 与国家 |
| `tailshark exit [TAG]` | 查看或切换出口节点国家 |
| `tailshark apply` | 应用配置更改（重启服务） |
| `tailshark servers [CC]` | 列出 Surfshark 服务器 |
| `tailshark update-servers` | 下载最新服务器列表 |
| `tailshark passwd [--set]` | 生成新的随机面板密码（`--set`：自行输入）。也可在面板的 *Ganti password dashboard* 卡片中修改。 |
| `/opt/tailshark/scripts/test-exit.sh` | 模拟出口节点客户端（TCP、UDP、ICMP） |

其他设置在 `/etc/tailshark/tailshark.conf`：允许的网络、面板端口、默认出口国家。

---

## 10. 故障排查

| 现象 | 原因与解决 |
|---|---|
| **一个或多个国家显示 `FAILED`** | Surfshark 似乎限制每个密钥约 **20 个活动会话**，使用同一密钥的其他设备（例如路由器）也会计入。减少国家数量或生成第二个密钥。执行 `tailshark apply` 后请等待约 1 分钟让连接恢复。 |
| `tailshark test` 显示 **`(location n/a)`** | 隧道正常，只是 ipinfo.io 对该 VPN IP 限流（HTTP 429），无需处理。 |
| **位置不对**（如泰国 → 新加坡） | 这是 Surfshark 的虚拟位置。如需真实本地 IP，请换其他国家。 |
| 面板显示 **403 Forbidden** | 你的 IP 不在 `allowed_cidrs` 中。在 `/etc/tailshark/tailshark.conf` 中加入你的网络，再执行 `tailshark apply`。 |
| 面板反复要求登录 | 密码错误，执行 `tailshark passwd`。 |
| 设备上看不到出口节点 | 尚未批准，见第 4 步（管理控制台）。 |
| 选了出口节点但无法上网 | 运行 `/opt/tailshark/scripts/test-exit.sh` 和 `tailshark exit`（并用 `tailshark test` 确认所选国家可用）。 |
| 报错 `/dev/net/tun missing` | LXC 没有 tun 权限。在 `/etc/pve/lxc/<id>.conf` 中加入：<br>`lxc.cgroup2.devices.allow: c 10:200 rwm`<br>`lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file` |
| 查看日志 | `journalctl -u sing-box -u tailshark-dash -f` |

---

## 11. 卸载

**Proxmox LXC**（删除整个容器）：

```bash
pct stop 303 && pct destroy 303
```

然后在 Tailscale 管理控制台中删除 `tailshark` 机器。

**普通 Debian：**

```bash
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service \
       /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000 2>/dev/null; nft delete table ip tailshark 2>/dev/null
systemctl daemon-reload
apt remove sing-box tailscale   # 可选
```

在 Surfshark 中可通过 **Manual setup → WireGuard → key pair → Delete** 吊销该密钥。
