# TailShark

🌐 [English](README.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · **中文** · [日本語](README.ja.md)

**在一台小型 Debian 机器（LXC 或虚拟机）上组合 Tailscale + Surfshark VPN。**

- **按国家划分的代理。** 每个端口对应一个 Surfshark 国家，每个端口同时提供 **HTTP/HTTPS 代理** 和 **SOCKS5**。
- **Tailscale 出口节点。** tailnet 中的设备可以把这台机器用作出口节点，出口国家由你选择。
- **Web 管理面板。** 一键切换出口国家、测试延迟，并列出所有代理及其地址。
- **`tailshark` 命令行。** 应用配置、测试每个国家、切换出口节点、更新服务器列表。

所有国家共用**一个 Surfshark WireGuard 密钥**。WireGuard 在引擎内以用户态运行，无需为每个国家创建内核网卡。

```
                         ┌──────────────── TailShark (LXC) ─────────────────┐
 LAN / tailnet ──► :1081 ─┤ mixed proxy ─┐                                    │
                 ► :1082 ─┤ mixed proxy ─┼─► 用户态 WireGuard ─► Surfshark SG / ID / JP ...
                 ► ...    │              │                                    │
 tailnet exit ──► tailscale0 ─► ip rule ─► TUN tsktun ─► selector "exit" ─┘   │
 browser ──────► :8080 dashboard ─► Clash API (127.0.0.1:9090)                │
                         └────────────────────────────────────────────────────┘
```

引擎为 [sing-box](https://sing-box.sagernet.org/)，从其官方软件源安装。TailShark 负责生成引擎配置，并提供出口节点路由、管理面板和命令行工具。

📖 **分步教程：** [中文](docs/tutorial/zh.md) · [English](docs/tutorial/en.md) · [Indonesia](docs/tutorial/id.md) · [Español](docs/tutorial/es.md) · [日本語](docs/tutorial/ja.md)

---

## 环境要求

- Debian 12 或 13（非特权 LXC 或虚拟机），可访问 `/dev/net/tun`。1 核、512 MB 内存、4 GB 磁盘即可。
- Surfshark 订阅及手动 WireGuard 配置
- Tailscale 账户
- root 权限

## 安装

### 1. 获取 Surfshark WireGuard 配置

1. 登录 **https://my.surfshark.com** → **VPN → Manual setup → Router** → **WireGuard**。
2. **I don't have a key pair** → **Generate a new key pair**（例如命名为 `tailshark`）。
3. 任选一个地区，**Download** 下载 `.conf` 文件。
4. 复制到服务器后执行 `chmod 600 /root/surfshark.conf`。

一个密钥即可用于所有国家。请妥善保管 `PrivateKey`。

### 2. 安装 TailShark

**方案 A：Proxmox 宿主机（自动创建 LXC）**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

参数依次为：容器 ID、主机名、WireGuard 文件、Proxmox 存储。脚本会创建带 `/dev/net/tun` 的非特权 Debian LXC，启动后在其中运行安装程序。

**方案 B：已有的 Debian 机器**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

安装程序会从官方软件源安装引擎、Tailscale、Python 3 和 nftables，把程序装到 `/opt/tailshark`，配置放到 `/etc/tailshark`。随后它会下载 Surfshark 服务器列表、生成面板密码并启动服务。可以安全地重复运行，你的设置和国家列表都会保留。

安装结束时会显示**管理面板的登录信息**，请记下来。

### 3. 连接 Tailscale 并启用出口节点

在 TailShark 机器内（LXC 可用 `pct enter 303` 进入）：

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

打开输出的链接完成登录。然后在 [Tailscale 管理控制台](https://login.tailscale.com/admin/machines) 中打开 `tailshark` → **Edit route settings** → 勾选 **Use as exit node**（如使用 autoApprovers 则无需此步）。

### 4. 检查是否正常

```bash
tailshark status     # 服务、Tailscale、出口节点
tailshark test       # 每个端口的公网 IP 和国家
```

### 5. 开始使用

- **管理面板：** `http://<tailshark-ip>:8080`，或通过 Tailscale 访问 `http://tailshark:8080`（用户名 `admin`）。
- **代理：** `<tailshark-ip>:<端口>`，可作为 HTTP 代理或 SOCKS5。例如：
  ```bash
  curl -x http://10.10.10.12:1085 https://ipinfo.io
  curl -x socks5h://10.10.10.12:1085 https://ipinfo.io
  ```
- **出口节点：** 在任意 tailnet 设备上选择 **Exit node → tailshark**，然后在面板中选择国家，或执行 `tailshark exit wg-jp`。

> 💡 在路由器上为这台机器设置静态 DHCP 分配，避免 IP 变化。

## 默认国家

每个端口同时提供 HTTP/HTTPS **和** SOCKS5。

| 端口 | 国家 | 端口 | 国家 | 端口 | 国家 | 端口 | 国家 |
|---|---|---|---|---|---|---|---|
| 1081 | 新加坡 | 1086 | 韩国 | 1091 | 英国 | 1096 | 新西兰 |
| 1082 | 印度尼西亚 | 1087 | 香港 | 1092 | 德国 | 1097 | 阿联酋* |
| 1083 | 马来西亚 | 1088 | 澳大利亚 | 1093 | 荷兰 | 1098 | 台湾 |
| 1084 | 泰国* | 1089 | 美国（洛杉矶） | 1094 | 土耳其 | 1099 | 法国 |
| 1085 | 日本 | 1090 | 美国（纽约） | 1095 | 印度* | 1100 | 加拿大 |

\* Surfshark 虚拟位置：IP 显示在其他国家（泰国 → 新加坡，印度 → 伦敦，阿联酋 → 米兰）。

## 配置

所有配置位于 `/etc/tailshark`：

| 文件 | 内容 |
|---|---|
| `wg.conf` | Surfshark WireGuard 配置（机密，权限 600） |
| `countries.conf` | 国家列表：`<端口> <标签> <surfshark服务器>` |
| `tailshark.conf` | 允许的网络、面板端口、默认出口国家 |
| `servers.json` | Surfshark 服务器列表（`tailshark update-servers`） |
| `auth`、`clash-secret` | 面板登录和引擎 API 密钥（自动生成） |

添加或更换国家：

```bash
tailshark servers BR                     # 按国家代码查找服务器
nano /etc/tailshark/countries.conf       # 例如添加：1101 br br-sao.prod.surfshark.com
tailshark apply
```

## 命令行

```
tailshark apply            重新生成引擎配置并重启服务
tailshark test             测试每个国家端口和出口节点链路
tailshark exit [TAG]       查看或切换出口国家（如 wg-jp、direct-isp）
tailshark status           服务、Tailscale 和出口节点状态
tailshark servers [CC]     列出 Surfshark 服务器
tailshark update-servers   下载最新服务器列表
tailshark passwd [--set]   生成新的随机面板密码（--set：自行输入；
                           也可以直接在面板中修改）
```

`/opt/tailshark/scripts/test-exit.sh` 会在临时网络命名空间中模拟出口节点客户端，端到端测试该链路（TCP、UDP、ICMP）。

## 安全

- 代理和面板只接受来自 `allowed_cidrs` 和 Tailscale（`100.64.0.0/10`）的连接，其他一律拒绝。
- 面板使用 Basic Auth。请只在局域网/tailnet 内使用，切勿暴露到公网。
- 引擎 API 只监听 `127.0.0.1`。
- 切勿提交 `wg.conf`，其中包含你的 Surfshark 私钥。

## 说明与限制

- **Surfshark 会话限制：** Surfshark 似乎限制每个密钥约 20 个活动 WireGuard 会话，使用同一密钥的其他设备也会计入。如果某个国家无法连接，请减少国家数量或使用第二个密钥。TailShark 为每个国家使用固定的 UDP 端口（`wg_port_base` + 端口），避免重启时产生新会话。执行 `tailshark apply` 后请等待约一分钟让连接恢复。
- **出口节点 DNS：** 出口节点客户端的 DNS 查询使用本机的解析器（通常是本地路由器/运营商），数据流量本身仍经由 Surfshark。
- **IPv6** 不经 VPN 转发，客户端会自动使用 IPv4。
- `tailshark test` 和面板使用 ipinfo.io 获取位置；当它对 VPN IP 限流（HTTP 429）时，只显示 IP。

## 卸载

```bash
# Proxmox
pct stop 303 && pct destroy 303

# Debian
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000; nft delete table ip tailshark; systemctl daemon-reload
```

## 许可证

MIT
