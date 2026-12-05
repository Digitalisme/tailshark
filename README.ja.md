# TailShark

🌐 [English](README.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [中文](README.zh.md) · **日本語**

**小さな Debian マシン（LXC または VM）1 台で Tailscale + Surfshark VPN を組み合わせます。**

- **国ごとのプロキシ。** ポートごとに Surfshark の国が 1 つ割り当てられ、どのポートも **HTTP/HTTPS プロキシ** と **SOCKS5** の両方として使えます。
- **Tailscale の出口ノード。** tailnet 上の端末がこのマシンを出口ノードとして使え、出口の国を選べます。
- **Web ダッシュボード。** ワンクリックで出口の国を切り替え、遅延を測り、全プロキシとアドレスを一覧表示します。
- **`tailshark` CLI。** 設定の反映、全国のテスト、出口ノードの切り替え、サーバー一覧の更新ができます。

すべての国が **1 つの Surfshark WireGuard 鍵** で動作します。WireGuard はエンジン内のユーザー空間で動くため、国ごとにカーネルのインターフェースを作る必要はありません。

```
                         ┌──────────────── TailShark (LXC) ─────────────────┐
 LAN / tailnet ──► :1081 ─┤ mixed proxy ─┐                                    │
                 ► :1082 ─┤ mixed proxy ─┼─► ユーザー空間 WireGuard ─► Surfshark SG / ID / JP ...
                 ► ...    │              │                                    │
 tailnet exit ──► tailscale0 ─► ip rule ─► TUN tsktun ─► selector "exit" ─┘   │
 browser ──────► :8080 dashboard ─► Clash API (127.0.0.1:9090)                │
                         └────────────────────────────────────────────────────┘
```

エンジンには [sing-box](https://sing-box.sagernet.org/) を使い、公式リポジトリからインストールします。TailShark はその設定を生成し、出口ノードのルーティング、ダッシュボード、CLI を提供します。

📖 **ステップバイステップのチュートリアル：** [日本語](docs/tutorial/ja.md) · [English](docs/tutorial/en.md) · [Indonesia](docs/tutorial/id.md) · [Español](docs/tutorial/es.md) · [中文](docs/tutorial/zh.md)

---

## 必要なもの

- `/dev/net/tun` が使える Debian 12 または 13（非特権 LXC または VM）。1 コア・メモリ 512 MB・ディスク 4 GB で十分です。
- Surfshark のサブスクリプションと手動 WireGuard 設定
- Tailscale アカウント
- root 権限

## インストール

### 1. Surfshark の WireGuard 設定を取得する

1. **https://my.surfshark.com** にログイン → **VPN → Manual setup → Router** → **WireGuard**。
2. **I don't have a key pair** → **Generate a new key pair**（名前は例えば `tailshark`）。
3. 任意の場所を選び、`.conf` ファイルを **Download** します。
4. サーバーにコピーして `chmod 600 /root/surfshark.conf` を実行します。

1 つの鍵で全ての国に使えます。`PrivateKey` は秘密にしてください。

### 2. TailShark をインストールする

**方法 A: Proxmox ホスト（LXC を自動作成）**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

引数は、コンテナ ID、ホスト名、WireGuard ファイル、Proxmox ストレージの順です。`/dev/net/tun` 付きの非特権 Debian LXC を作成・起動し、その中でインストーラーを実行します。

**方法 B: 既存の Debian マシン**

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

インストーラーは、エンジン、Tailscale、Python 3、nftables を公式リポジトリから導入し、アプリを `/opt/tailshark`、設定を `/etc/tailshark` に配置します。続いて Surfshark のサーバー一覧をダウンロードし、ダッシュボードのパスワードを作成してサービスを起動します。何度実行しても安全で、設定や国の一覧はそのまま残ります。

最後に**ダッシュボードのログイン情報**が表示されるので、控えておいてください。

### 3. Tailscale に接続して出口ノードを有効にする

TailShark マシンの中で（LXC の場合は `pct enter 303`）次を実行します。

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

表示されたリンクを開いてログインします。次に [Tailscale 管理コンソール](https://login.tailscale.com/admin/machines) で `tailshark` を開き、**Edit route settings** → **Use as exit node** にチェックを入れます（autoApprovers を使っている場合は不要）。

### 4. 動作を確認する

```bash
tailshark status     # サービス、Tailscale、出口ノード
tailshark test       # 各ポートの公開 IP と国
```

### 5. 使う

- **ダッシュボード:** `http://<tailshark-ip>:8080`、または Tailscale 経由で `http://tailshark:8080`（ユーザー `admin`）。
- **プロキシ:** `<tailshark-ip>:<ポート>` で、HTTP プロキシと SOCKS5 のどちらでも使えます。例:
  ```bash
  curl -x http://10.10.10.12:1085 https://ipinfo.io
  curl -x socks5h://10.10.10.12:1085 https://ipinfo.io
  ```
- **出口ノード:** tailnet の任意の端末で **Exit node → tailshark** を選び、国はダッシュボードか `tailshark exit wg-jp` で選びます。

> 💡 IP が変わらないよう、ルーターでこのマシンに固定 DHCP リースを設定してください。

## 既定の国

各ポートは HTTP/HTTPS **と** SOCKS5 の両方に対応しています。

| ポート | 国 | ポート | 国 | ポート | 国 | ポート | 国 |
|---|---|---|---|---|---|---|---|
| 1081 | シンガポール | 1086 | 韓国 | 1091 | イギリス | 1096 | ニュージーランド |
| 1082 | インドネシア | 1087 | 香港 | 1092 | ドイツ | 1097 | UAE* |
| 1083 | マレーシア | 1088 | オーストラリア | 1093 | オランダ | 1098 | 台湾 |
| 1084 | タイ* | 1089 | 米国（ロサンゼルス） | 1094 | トルコ | 1099 | フランス |
| 1085 | 日本 | 1090 | 米国（ニューヨーク） | 1095 | インド* | 1100 | カナダ |

\* Surfshark の仮想ロケーション: IP は別の国として表示されます（タイ → シンガポール、インド → ロンドン、UAE → ミラノ）。

## 設定

設定はすべて `/etc/tailshark` にあります。

| ファイル | 内容 |
|---|---|
| `wg.conf` | Surfshark の WireGuard 設定（秘密、権限 600） |
| `countries.conf` | 国の一覧: `<ポート> <タグ> <surfshark サーバー>` |
| `tailshark.conf` | 許可するネットワーク、ダッシュボードのポート、出口の既定の国 |
| `servers.json` | Surfshark サーバー一覧（`tailshark update-servers`） |
| `auth`、`clash-secret` | ダッシュボードのログインとエンジン API の秘密（自動生成） |

国を追加・変更するには:

```bash
tailshark servers BR                     # 国コードでサーバーを検索
nano /etc/tailshark/countries.conf       # 例: 1101 br br-sao.prod.surfshark.com を追加
tailshark apply
```

## CLI

```
tailshark apply            エンジン設定を再生成してサービスを再起動
tailshark test             全ポートと出口ノード経路をテスト
tailshark exit [TAG]       出口の国を表示・変更（例: wg-jp、direct-isp）
tailshark status           サービス、Tailscale、出口ノードの状態
tailshark servers [CC]     Surfshark サーバー一覧
tailshark update-servers   最新のサーバー一覧をダウンロード
tailshark passwd [--set]   ダッシュボードの新しいランダムパスワード（--set: 自分で入力。
                           ダッシュボードからも変更できます）
```

`/opt/tailshark/scripts/test-exit.sh` は一時的なネットワーク名前空間で出口ノードのクライアントを模擬し、その経路を端から端までテストします（TCP・UDP・ICMP）。

## セキュリティ

- プロキシとダッシュボードは `allowed_cidrs` と Tailscale（`100.64.0.0/10`）からの接続だけを受け付け、それ以外は拒否します。
- ダッシュボードは Basic 認証です。LAN/tailnet 内でのみ使い、インターネットには公開しないでください。
- エンジン API は `127.0.0.1` でのみ待ち受けます。
- `wg.conf` は絶対にコミットしないでください。Surfshark の秘密鍵が含まれています。

## 注意点と制限

- **Surfshark のセッション制限:** Surfshark は 1 つの鍵につき約 20 の WireGuard セッションまでのようで、同じ鍵を使う他の機器も数に入ります。接続できない国がある場合は、国を減らすか 2 つ目の鍵を使ってください。TailShark は国ごとに固定の UDP ポート（`wg_port_base` + ポート）を使うので、再起動しても新しいセッションを開きません。`tailshark apply` の後は、再接続まで 1 分ほど待ちます。
- **出口ノードの DNS:** 出口ノード利用端末の DNS 問い合わせは、このマシンのリゾルバー（通常はローカルのルーター/ISP）を使います。データ通信そのものは Surfshark を経由します。
- **IPv6** は VPN を通りません。端末は IPv4 を使います。
- `tailshark test` とダッシュボードは位置情報に ipinfo.io を使います。VPN の IP が制限された場合（HTTP 429）は IP のみ表示されます。

## アンインストール

```bash
# Proxmox
pct stop 303 && pct destroy 303

# Debian
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000; nft delete table ip tailshark; systemctl daemon-reload
```

## ライセンス

MIT
