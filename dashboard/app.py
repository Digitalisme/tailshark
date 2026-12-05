#!/usr/bin/env python3
"""TailShark dashboard: choose the Tailscale exit node country and list the per-country proxies.

Standard library only. Talks to the engine's Clash-compatible API.
"""
import base64, configparser, hmac, ipaddress, json, os, subprocess, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ETC = os.environ.get("TAILSHARK_ETC", "/etc/tailshark")
_cp = configparser.ConfigParser()
_cp.read_dict({"tailshark": {"allowed_cidrs": "10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16",
                             "dashboard_port": "8080", "exit_test_port": "1199", "clash_api": "127.0.0.1:9090"}})
_cp.read(os.path.join(ETC, "tailshark.conf"))
_s = _cp["tailshark"]
LISTEN_PORT = _s.getint("dashboard_port")
CLASH = "http://" + _s["clash_api"]
EXIT_TEST_PORT = _s.getint("exit_test_port")
SELECTOR = "exit"
ALLOWED_NETS = [ipaddress.ip_network(n.strip()) for n in _s["allowed_cidrs"].split(",") if n.strip()] + \
               [ipaddress.ip_network(n) for n in ("100.64.0.0/10", "fd7a:115c:a1e0::/48", "127.0.0.0/8")]

SECRET = open(os.path.join(ETC, "clash-secret")).read().strip()
AUTH_FILE = os.path.join(ETC, "auth")
USER, PASSWORD = open(AUTH_FILE).read().strip().split(":", 1)
_auth_lock = threading.Lock()
META = json.load(open(os.path.join(ETC, "meta.json")))
INDEX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), "rb").read()

_ipcache = {}          # port/"exit" -> (timestamp, result)
_ipcache_lock = threading.Lock()


def clash(method, path, body=None, timeout=10):
    req = urllib.request.Request(CLASH + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + SECRET,
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def ip_via(port, timeout=12):
    """IP publik, negara dan kota yang terlihat lewat proxy di 127.0.0.1:port."""
    proxy = "http://127.0.0.1:%d" % port
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    t0 = time.monotonic()
    try:
        with opener.open("https://ipinfo.io/json", timeout=timeout) as r:
            d = json.load(r)
        return {"ok": True, "ip": d.get("ip"), "cc": d.get("country"), "city": d.get("city"),
                "ms": int((time.monotonic() - t0) * 1000)}
    except urllib.error.HTTPError:
        # ipinfo rate-limits shared VPN IPs (HTTP 429): the tunnel works, report the IP only
        try:
            with opener.open("https://api.ipify.org", timeout=timeout) as r:
                return {"ok": True, "ip": r.read().decode().strip(), "cc": "?", "city": "lokasi n/a",
                        "ms": int((time.monotonic() - t0) * 1000)}
        except Exception as e:
            return {"ok": False, "error": type(e).__name__}
    except Exception as e:
        return {"ok": False, "error": type(e).__name__}


def cached_ip(key, port, fresh=False, ttl=300):
    with _ipcache_lock:
        hit = _ipcache.get(key)
    if hit and not fresh and time.time() - hit[0] < ttl:
        return hit[1]
    res = ip_via(port)
    with _ipcache_lock:
        _ipcache[key] = (time.time(), res)
    return res


def set_password(new):
    """Write the new dashboard password to the auth file (mode 600) and use it right away."""
    global PASSWORD
    tmp = AUTH_FILE + ".tmp"
    with _auth_lock:
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write("%s:%s\n" % (USER, new))
        os.chmod(tmp, 0o600)
        os.replace(tmp, AUTH_FILE)
        PASSWORD = new


def tailscale_info():
    try:
        out = subprocess.run(["tailscale", "status", "--json"], capture_output=True, timeout=5, text=True)
        s = json.loads(out.stdout)["Self"]
        return {"ip": (s.get("TailscaleIPs") or [None])[0], "name": s.get("HostName"),
                "dns": (s.get("DNSName") or "").rstrip("."), "exit_node": bool(s.get("ExitNodeOption")),
                "online": bool(s.get("Online"))}
    except Exception:
        return {"ip": None, "exit_node": False, "online": False}


def lan_ip():
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr", "show", "eth0"], capture_output=True, text=True, timeout=3)
        return out.stdout.split()[3].split("/")[0]
    except Exception:
        return None


def state():
    sel = clash("GET", "/proxies/" + SELECTOR)
    return {"exit": {"now": sel.get("now"), "options": sel.get("all", [])},
            "proxies": META, "tailscale": tailscale_info(), "lan_ip": lan_ip()}


class H(BaseHTTPRequestHandler):
    server_version = "TailShark"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _guard(self):
        src = ipaddress.ip_address(self.client_address[0].replace("::ffff:", ""))
        if not any(src in n for n in ALLOWED_NETS):
            self._send(403, {"error": "forbidden"})
            return False
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Basic "):
            try:
                u, p = base64.b64decode(auth[6:]).decode().split(":", 1)
                if hmac.compare_digest(u, USER) and hmac.compare_digest(p, PASSWORD):
                    return True
            except Exception:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="TailShark"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_GET(self):
        if not self._guard():
            return
        path, _, query = self.path.partition("?")
        q = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
        try:
            if path == "/":
                return self._send(200, INDEX, "text/html; charset=utf-8")
            if path == "/api/state":
                return self._send(200, state())
            if path == "/api/exit-ip":
                return self._send(200, cached_ip("exit", EXIT_TEST_PORT, fresh=q.get("fresh") == "1"))
            if path == "/api/proxy-ip":
                port = int(q["port"])
                if port not in {m["port"] for m in META}:
                    return self._send(400, {"error": "port tidak dikenal"})
                return self._send(200, cached_ip(port, port, fresh=q.get("fresh") == "1"))
            if path == "/api/delays":
                tags = [m["tag"] for m in META]
                def one(t):
                    try:
                        return t, clash("GET", "/proxies/%s/delay?url=https%%3A%%2F%%2Fwww.gstatic.com%%2Fgenerate_204&timeout=5000" % t, timeout=8).get("delay")
                    except Exception:
                        return t, None
                with ThreadPoolExecutor(8) as ex:
                    return self._send(200, dict(ex.map(one, tags)))
            return self._send(404, {"error": "not found"})
        except Exception as e:
            return self._send(500, {"error": str(e)})

    def do_POST(self):
        if not self._guard():
            return
        # a JSON content type can't be sent by a plain cross-site form, which blocks CSRF
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._send(415, {"error": "Content-Type harus application/json"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/exit":
                name = body.get("name")
                if name not in clash("GET", "/proxies/" + SELECTOR).get("all", []):
                    return self._send(400, {"error": "pilihan tidak valid"})
                clash("PUT", "/proxies/" + SELECTOR, {"name": name})
                # putuskan koneksi exit node yang lama supaya klien langsung pindah negara;
                # koneksi proxy per-port tidak disentuh
                try:
                    for c in clash("GET", "/connections").get("connections") or []:
                        if SELECTOR in (c.get("chains") or []):
                            clash("DELETE", "/connections/" + c["id"])
                except Exception:
                    pass
                with _ipcache_lock:
                    _ipcache.pop("exit", None)
                return self._send(200, {"ok": True, "now": name})
            if self.path == "/api/password":
                cur, new = str(body.get("current") or ""), str(body.get("new") or "")
                if not hmac.compare_digest(cur, PASSWORD):
                    return self._send(400, {"error": "Password lama salah"})
                if len(new) < 8:
                    return self._send(400, {"error": "Password baru minimal 8 karakter"})
                if any(c in new for c in ":\r\n") or not new.isprintable():
                    return self._send(400, {"error": "Password baru tidak boleh berisi titik dua (:) atau baris baru"})
                if new == cur:
                    return self._send(400, {"error": "Password baru sama dengan yang lama"})
                set_password(new)
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "not found"})
        except Exception as e:
            return self._send(500, {"error": str(e)})


if __name__ == "__main__":
    ThreadingHTTPServer.address_family = __import__("socket").AF_INET6
    srv = ThreadingHTTPServer(("::", LISTEN_PORT), H)
    srv.serve_forever()
