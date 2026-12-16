#!/usr/bin/env python3
"""Újrapróbáló HTTP-proxy az apt-nak (0.0.98) — csak a buildhez, a build-gépen fut, a 127.0.0.1-en.

Miért: az Ubuntu tükrei (archive. / security.ubuntu.com) mögött sok szerver van; 2026-12-16-án egy részük órákig 404-et
adott a python3.12 …0.19 csomagjaira, miközben az index már felsorolta őket — ugyanaz a kérés a következő próbára
(új kapcsolat → másik szerver) 200. Az apt a 404-et nem próbálja újra, ezért az egész build elakadt.

Mit csinál: az apt ezen át tölt (Acquire::http::Proxy). A csomagfájlokra (/pool/) kapott 404-et és minden kérésre
az 5xx-et / kapcsolati hibát legfeljebb RETRIES-szer újrapróbálja, mindig új kapcsolattal. Minden más változatlanul
megy át. Indítás: apt-retry-proxy.py <portfájl> — a választott portot a portfájlba írja, és addig fut, amíg le nem állítják.
"""
import http.client
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

RETRIES = 12
STATS = {"requests": 0, "retries": 0}
PASS_HEADERS = ("Range", "If-Range", "If-Modified-Since", "User-Agent", "Accept", "Cache-Control")
DROP_BACK = {"connection", "keep-alive", "transfer-encoding", "proxy-connection", "server", "date"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _fetch(self, method):
        u = urlsplit(self.path)
        if u.scheme != "http" or not u.hostname:
            self.send_error(400, "csak http:// cím")
            return
        target = (u.path or "/") + ("?" + u.query if u.query else "")
        headers = {k: self.headers[k] for k in PASS_HEADERS if self.headers.get(k)}
        STATS["requests"] += 1
        last = None
        started = False
        for attempt in range(RETRIES):
            conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=120)
            try:
                conn.request(method, target, headers=headers)
                r = conn.getresponse()
                retry = (r.status == 404 and "/pool/" in u.path) or r.status >= 500
                if retry and attempt < RETRIES - 1:
                    r.read()
                    conn.close()
                    STATS["retries"] += 1
                    sys.stderr.write(f"apt-retry-proxy: {r.status} {u.path} — újra ({attempt + 2}/{RETRIES})\n")
                    time.sleep(1 + attempt)
                    continue
                length = r.getheader("Content-Length")
                body = None
                if length is None and method != "HEAD":
                    body = r.read()                       # chunked válasz (ritka): egyben
                    length = str(len(body))
                started = True
                self.send_response(r.status, r.reason)
                for k, v in r.getheaders():
                    if k.lower() not in DROP_BACK and k.lower() != "content-length":
                        self.send_header(k, v)
                self.send_header("Content-Length", length or "0")
                self.end_headers()
                if method == "HEAD" or r.status in (204, 304):
                    return
                if body is not None:
                    self.wfile.write(body)
                    return
                left = int(length)                        # a csomagok (akár több száz MB) folyamatosan, nem a memóriában
                while left > 0:
                    chunk = r.read(min(1 << 20, left))
                    if not chunk:
                        raise ConnectionError("a tükör a fájl közben bontott")
                    self.wfile.write(chunk)
                    left -= len(chunk)
                return
            except (OSError, http.client.HTTPException) as e:
                if started:                               # a válasz már úton van: bontás, az apt újrakéri
                    self.close_connection = True
                    return
                last = e
                STATS["retries"] += 1
                sys.stderr.write(f"apt-retry-proxy: {e} {u.path} — újra ({attempt + 2}/{RETRIES})\n")
                time.sleep(1 + attempt)
            finally:
                conn.close()
        self.send_error(502, f"a tükör nem válaszolt: {last}")

    def do_GET(self):
        self._fetch("GET")

    def do_HEAD(self):
        self._fetch("HEAD")


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.daemon_threads = True
    with open(sys.argv[1], "w") as f:
        f.write(str(srv.server_address[1]))

    def stop(*_):
        sys.stderr.write(f"apt-retry-proxy: {STATS['requests']} kérés, {STATS['retries']} újrapróbálás\n")
        sys.exit(0)
    signal.signal(signal.SIGTERM, stop)
    srv.serve_forever()


if __name__ == "__main__":
    main()
