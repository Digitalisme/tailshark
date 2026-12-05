# TailShark チュートリアル（日本語）

🌐 **言語:** [Indonesia](id.md) · [English](en.md) · [Español](es.md) · [中文](zh.md) · [日本語](ja.md)

TailShark は **Tailscale** と **Surfshark VPN** を 1 台の小さなマシンにまとめたものです。次のことができます。

1. **国ごとのプロキシ。** ポートごとに国が決まっていて（例: `1081` = シンガポール、`1085` = 日本）、どのポートも **HTTP/HTTPS プロキシ** と **SOCKS5** の両方として使えます。
2. **Tailscale の出口ノード（exit node）。** どこにいても、スマホやノート PC から選んだ国経由でインターネットに出られます。
3. **Web ダッシュボード。** 出口ノードの国を選び、プロキシ一覧を確認できます。

---

## 目次

1. [必要なもの](#1-必要なもの)
2. [Surfshark から WireGuard 設定を取得する](#2-surfshark-から-wireguard-設定を取得する)
3. [インストール](#3-インストール)
4. [Tailscale に接続して出口ノードを有効にする](#4-tailscale-に接続して出口ノードを有効にする)
5. [ダッシュボードを開く](#5-ダッシュボードを開く)
6. [プロキシを使う](#6-プロキシを使う)
7. [出口ノードを使う](#7-出口ノードを使う)
8. [国を追加・変更する](#8-国を追加変更する)
9. [CLI コマンド](#9-cli-コマンド)
10. [トラブルシューティング](#10-トラブルシューティング)
11. [アンインストール](#11-アンインストール)

---

## 1. 必要なもの

| 必要なもの | 補足 |
|---|---|
| Linux マシン | **Debian 12 または 13**（Proxmox LXC、VM、ミニ PC など）。1 コア・メモリ 512 MB・ディスク 4 GB で十分です。 |
| `/dev/net/tun` | 必須。このリポジトリの Proxmox スクリプトが自動で設定します。 |
| Surfshark アカウント | 有効なサブスクリプション。 |
| Tailscale アカウント | 個人利用は無料。 |
| root 権限 | インストールに必要。 |

---

## 2. Surfshark から WireGuard 設定を取得する

1. **https://my.surfshark.com** にログインします。
2. **VPN → Manual setup → Router**（または **Desktop or mobile**）→ **WireGuard** を選びます。
3. **"I don't have a key pair"** → **Generate a new key pair** をクリックし、名前（例: `tailshark`）を付けます。
4. 任意の場所（例: シンガポール）を選び、**Download** をクリックします。

次のような `.conf` ファイルが得られます。

```ini
[Interface]
Address = 10.14.0.2/16
PrivateKey = （秘密）
DNS = 162.252.172.57, 149.154.159.92

[Peer]
PublicKey = ...
AllowedIPs = 0.0.0.0/0
Endpoint = sg-sng.prod.surfshark.com:51820
```

> 🔒 **`PrivateKey` は秘密情報です。** 共有したり Git にコミットしたりしないでください。
> 1 つの鍵で**すべての国**に接続できます。TailShark が国ごとにサーバーと公開鍵を自動で切り替えます。

ファイルをサーバー（例: `/root/surfshark.conf`）にコピーして、次を実行します。

```bash
chmod 600 /root/surfshark.conf
```

---

## 3. インストール

どちらか **1 つ**を選びます。

### 方法 A: Proxmox（新しい LXC を自動作成）

**Proxmox ホスト**上で root として実行します。

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
proxmox/create-lxc.sh 303 tailshark /root/surfshark.conf local
```

| 引数 | 意味 |
|---|---|
| `303` | コンテナ ID（未使用のもの） |
| `tailshark` | コンテナのホスト名 |
| `/root/surfshark.conf` | 手順 2 の WireGuard ファイル |
| `local` | コンテナのディスクを置く Proxmox ストレージ |

このスクリプトは `/dev/net/tun` 付きの非特権 Debian LXC を作成・起動し、その中に TailShark をインストールします。最後に**ダッシュボードのログイン情報**が表示されるので、控えておいてください。

コンテナの IP を確認します。

```bash
pct exec 303 -- ip -4 addr show eth0
```

> 💡 IP が変わらないように、ルーターでコンテナの MAC アドレスに**固定 DHCP リース**を設定してください。

### 方法 B: 既存の Debian マシン

```bash
git clone https://github.com/Digitalisme/tailshark.git
cd tailshark
sudo ./install.sh /root/surfshark.conf
```

インストーラーは次の処理を行います。
- プロキシエンジン、Tailscale、Python 3、nftables を公式リポジトリからインストール
- アプリを `/opt/tailshark`、設定を `/etc/tailshark` に配置
- Surfshark のサーバー一覧をダウンロード
- ダッシュボードのパスワードを作成
- すべてのサービスを起動

インストーラーは**何度実行しても安全**で、設定や国の一覧を上書きしません。

---

## 4. Tailscale に接続して出口ノードを有効にする

TailShark マシンの中で（LXC の場合は `pct enter 303`）次を実行します。

```bash
tailscale up --hostname=tailshark --advertise-exit-node --accept-dns=false
```

1. `https://login.tailscale.com/a/...` というリンクが表示されるので、開いてログインします。
2. **https://login.tailscale.com/admin/machines** で `tailshark` を探し、**⋯ → Edit route settings** を開いて **Use as exit node** にチェックを入れます。
   （tailnet で *autoApprovers* を使っている場合は不要です。）

確認します。

```bash
tailshark status
```

`exit-node=True` と表示されれば OK です。

---

## 5. ダッシュボードを開く

ブラウザで開きます。

- 自宅・オフィスのネットワークから: `http://<TailShark の LAN IP>:8080`
- Tailscale 経由でどこからでも: `http://tailshark:8080` または `http://<Tailscale IP>:8080`

ユーザー名は **`admin`**、パスワードはインストーラーが表示したものです。忘れた場合は新しく作成します。

```bash
tailshark passwd
```

ダッシュボードの表示はインドネシア語です。画面上のラベルは下表で*斜体*で示しています。

| セクション | 機能 |
|---|---|
| **Tailscale 出口ノード**（*Exit node Tailscale*） | 国をクリックすると出口ノードが切り替わり、すぐに反映されます。*Tes latensi*（遅延テスト）は各国の応答時間を測ります。*ISP rumah*（自宅の回線）は VPN なしです。 |
| **プロキシ一覧**（*Daftar proxy*） | 各ポートのアドレス（LAN と Tailscale）。クリックでコピーできます。*Tes*（テスト）でその国の公開 IP を表示し、*Tes semua* で全ポートをテストします。 |

---

## 6. プロキシを使う

アドレスの形式は **`<TailShark の IP>:<ポート>`** です（例: `10.10.10.12:1085` = 日本）。
どのポートも **HTTP プロキシ** と **SOCKS5** の両方に対応しているので、アプリが対応している方を使います。

### Firefox
**設定 → 一般 → ネットワーク設定 → 接続設定…** → **手動でプロキシーを設定する**
- HTTP プロキシー `10.10.10.12`、ポート `1085` を入力し、**このプロキシーを HTTPS でも使用する** にチェック
- または SOCKS ホスト `10.10.10.12`、ポート `1085`、**SOCKS v5** を選び、**SOCKS v5 を使用するときは DNS もプロキシーを使用する** にチェック

### Chrome / Edge
システムのプロキシを使います。国をすばやく切り替えたい場合は、プロキシ管理拡張機能（*ZeroOmega* や *FoxyProxy* など）でポートごとにプロファイルを作ってください。

### Windows（システム全体）
**設定 → ネットワークとインターネット → プロキシ → 手動プロキシ セットアップ → セットアップ**: アドレス `10.10.10.12`、ポート `1085`。

### Android / iOS（Wi-Fi）
Wi-Fi → ネットワークを変更 → **プロキシ: 手動** → ホスト名 `10.10.10.12`、ポート `1085`。

### ターミナル / スクリプト
```bash
curl -x http://10.10.10.12:1085 https://ipinfo.io        # HTTP プロキシ
curl -x socks5h://10.10.10.12:1085 https://ipinfo.io     # SOCKS5
```

> 🔒 プロキシは `allowed_cidrs`（`/etc/tailshark/tailshark.conf`）のネットワークと Tailscale からの接続だけを受け付け、それ以外は拒否します。

---

## 7. 出口ノードを使う

出口ノードを使うと、端末の**すべての**通信がダッシュボードで選んだ国を経由します。アプリごとのプロキシ設定は不要です。

| 端末 | 方法 |
|---|---|
| **Windows / macOS** | トレイ/メニューバーの Tailscale アイコン → **Exit node** → `tailshark` |
| **Android / iOS** | Tailscale アプリ → **Exit Node** → `tailshark` |
| **Linux** | `sudo tailscale set --exit-node=tailshark --exit-node-allow-lan-access` |

国は**ダッシュボード**で切り替えるか、TailShark マシン上の CLI で切り替えます。

```bash
tailshark exit            # 現在の国と選択肢を表示
tailshark exit wg-jp      # 日本に切り替え
tailshark exit direct-isp # 自宅の回線から出る（VPN なし）
```

端末で https://ipinfo.io を開き、選んだ国になっているか確認してください。

> 出口ノードをやめるには、Tailscale の Exit node メニューで **None** を選びます。

---

## 8. 国を追加・変更する

国の一覧は `/etc/tailshark/countries.conf` にあります。

```
# <ポート> <タグ> <surfshark サーバー>
1081    sg   sg-sng.prod.surfshark.com
1085    jp   jp-tok.prod.surfshark.com
```

1. サーバー名を探します。
   ```bash
   tailshark servers TR      # 2 文字の国コード
   ```
2. 1 行追加します（例: `1101 br br-sao.prod.surfshark.com`）。
3. 反映します。
   ```bash
   tailshark apply
   ```

タグ（`br`）は重複不可で、ポートも重ならないようにしてください。ダッシュボードは自動で更新されます。

Surfshark のサーバー一覧はときどき変わります。次のコマンドで更新できます。

```bash
tailshark update-servers && tailshark apply
```

---

## 9. CLI コマンド

| コマンド | 機能 |
|---|---|
| `tailshark status` | サービス・Tailscale・出口ノードの状態 |
| `tailshark test` | 全ポートと出口ノード経路をテストし、IP と国を表示 |
| `tailshark exit [TAG]` | 出口ノードの国を表示・変更 |
| `tailshark apply` | 設定変更を反映（サービス再起動） |
| `tailshark servers [CC]` | Surfshark サーバー一覧 |
| `tailshark update-servers` | 最新のサーバー一覧をダウンロード |
| `tailshark passwd [--set]` | 新しいランダムパスワード（`--set`: 自分で入力）。ダッシュボードの *Ganti password dashboard* カードからも変更できます。 |
| `/opt/tailshark/scripts/test-exit.sh` | 出口ノードのクライアントを模擬（TCP・UDP・ICMP） |

その他の設定は `/etc/tailshark/tailshark.conf` にあります（許可するネットワーク、ダッシュボードのポート、出口ノードの既定の国）。

---

## 10. トラブルシューティング

| 症状 | 原因と対処 |
|---|---|
| **一部の国が `FAILED`** | Surfshark は **1 つの鍵につき約 20 セッション**までのようです。同じ鍵を使う他の機器（ルーターなど）も数に入ります。国を減らすか、2 つ目の鍵を作成してください。`tailshark apply` の後は、再接続まで 1 分ほど待ちます。 |
| `tailshark test` に **`(location n/a)`** と表示 | トンネルは正常です。ipinfo.io が VPN の IP を制限しているだけ（HTTP 429）なので、対処は不要です。 |
| **場所が違う**（例: タイ → シンガポール） | Surfshark の仮想ロケーションです。実際の現地 IP が必要なら別の国を選んでください。 |
| ダッシュボードが **403 Forbidden** | IP が `allowed_cidrs` に含まれていません。`/etc/tailshark/tailshark.conf` に自分のネットワークを追加し、`tailshark apply` を実行します。 |
| ダッシュボードのログインが繰り返し求められる | パスワードが違います。`tailshark passwd` を実行してください。 |
| 端末に出口ノードが表示されない | まだ承認されていません。手順 4（管理コンソール）を参照。 |
| 出口ノードを選んだのに通信できない | `/opt/tailshark/scripts/test-exit.sh` と `tailshark exit` を実行し、選んだ国が `tailshark test` で正常か確認します。 |
| `/dev/net/tun missing` エラー | LXC に tun の権限がありません。`/etc/pve/lxc/<id>.conf` に追加します:<br>`lxc.cgroup2.devices.allow: c 10:200 rwm`<br>`lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file` |
| ログを見る | `journalctl -u sing-box -u tailshark-dash -f` |

---

## 11. アンインストール

**Proxmox LXC**（コンテナごと削除）:

```bash
pct stop 303 && pct destroy 303
```

その後、Tailscale の管理コンソールで `tailshark` マシンを削除します。

**通常の Debian:**

```bash
systemctl disable --now tailshark-dash sing-box
rm -rf /opt/tailshark /etc/tailshark /usr/local/bin/tailshark \
       /etc/systemd/system/tailshark-dash.service \
       /etc/systemd/system/sing-box.service.d/tailshark.conf
ip rule del priority 5000 2>/dev/null; nft delete table ip tailshark 2>/dev/null
systemctl daemon-reload
apt remove sing-box tailscale   # 任意
```

Surfshark では **Manual setup → WireGuard → key pair → Delete** で鍵を無効化できます。
