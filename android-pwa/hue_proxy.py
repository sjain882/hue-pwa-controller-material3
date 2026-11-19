#!/usr/bin/env python3
"""
Zero-dependency Python 3 reverse proxy & static host for Hue Material You Android PWA.
Serves the android-pwa/ folder on 0.0.0.0:8080 and proxies /clip/, /api, and /eventstream/
to the local Philips Hue Bridge over HTTPS with an unverified SSL context.

Usage:
    python3 hue_proxy.py
    python3 hue_proxy.py --bridge 192.168.0.96 --port 8080
"""

import argparse
import http.client
import http.server
import os
import socketserver
import ssl
import urllib.error
import urllib.request

DEFAULT_BRIDGE_IP = os.environ.get("HUE_BRIDGE_IP", "192.168.0.96")
DEFAULT_PORT = int(os.environ.get("HUE_PROXY_PORT", "8080"))
STATIC_DIR = os.path.dirname(os.path.abspath(__file__))

UNVERIFIED_SSL_CTX = ssl._create_unverified_context()
PROXY_PREFIXES = ("/clip/", "/api", "/eventstream/")
HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
}


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class HueProxyHandler(http.server.SimpleHTTPRequestHandler):
    bridge_ip = DEFAULT_BRIDGE_IP

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def _is_proxy_path(self):
        return any(self.path.startswith(prefix) for prefix in PROXY_PREFIXES)

    def _is_sse_request(self):
        accept = (self.headers.get("Accept") or "").lower()
        return self.path.startswith("/eventstream/") or "text/event-stream" in accept

    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, hue-application-key, Accept")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        if self._is_proxy_path():
            if self._is_sse_request():
                self._proxy_sse()
            else:
                self._proxy_request("GET")
            return
        super().do_GET()

    def do_POST(self):
        if self._is_proxy_path():
            self._proxy_request("POST")
            return
        self.send_error(405, "Method Not Allowed")

    def do_PUT(self):
        if self._is_proxy_path():
            self._proxy_request("PUT")
            return
        self.send_error(405, "Method Not Allowed")

    def do_DELETE(self):
        if self._is_proxy_path():
            self._proxy_request("DELETE")
            return
        self.send_error(405, "Method Not Allowed")

    def _proxy_request(self, method):
        target_url = f"https://{self.bridge_ip}{self.path}"
        content_length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(content_length) if content_length > 0 else None

        fwd_headers = {}
        for k, v in self.headers.items():
            if k.lower() not in HOP_BY_HOP_HEADERS:
                fwd_headers[k] = v

        req = urllib.request.Request(target_url, data=body, headers=fwd_headers, method=method)
        try:
            with urllib.request.urlopen(req, context=UNVERIFIED_SSL_CTX, timeout=15) as resp:
                resp_body = resp.read()
                self.send_response(resp.status)
                for k, v in resp.getheaders():
                    if k.lower() not in HOP_BY_HOP_HEADERS and k.lower() != "content-length":
                        self.send_header(k, v)
                self._send_cors_headers()
                self.send_header("Content-Length", str(len(resp_body)))
                self.end_headers()
                if resp_body:
                    self.wfile.write(resp_body)
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", e.headers.get("Content-Type", "application/json"))
            self._send_cors_headers()
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            if err_body:
                self.wfile.write(err_body)
        except Exception as e:
            msg = f'{{"error":"Proxy failed to reach Hue Bridge ({self.bridge_ip}): {e}"}}'.encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

    def _proxy_sse(self):
        conn = None
        try:
            conn = http.client.HTTPSConnection(self.bridge_ip, 443, context=UNVERIFIED_SSL_CTX, timeout=60)
            fwd_headers = {
                "Accept": "text/event-stream",
                "Cache-Control": "no-cache",
            }
            if self.headers.get("hue-application-key"):
                fwd_headers["hue-application-key"] = self.headers["hue-application-key"]

            conn.request("GET", self.path, headers=fwd_headers)
            resp = conn.getresponse()

            self.send_response(resp.status)
            self.send_header("Content-Type", resp.getheader("Content-Type", "text/event-stream"))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self._send_cors_headers()
            self.end_headers()

            while True:
                chunk = resp.read1(4096) if hasattr(resp, "read1") else resp.read(1024)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                self.send_error(502, f"SSE proxy error: {e}")
            except Exception:
                pass
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass


def main():
    parser = argparse.ArgumentParser(description="Hue Material You Android PWA Reverse Proxy")
    parser.add_argument("--bridge", default=DEFAULT_BRIDGE_IP, help="Philips Hue Bridge IP (default: 192.168.0.96)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on (default: 8080)")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0)")
    args = parser.parse_args()

    HueProxyHandler.bridge_ip = args.bridge
    server = ThreadingHTTPServer((args.host, args.port), HueProxyHandler)
    print(f"Hue Material You PWA server running at http://{args.host}:{args.port}")
    print(f"Serving static files from: {STATIC_DIR}")
    print(f"Proxying /clip/, /api, /eventstream/ -> https://{args.bridge}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()
