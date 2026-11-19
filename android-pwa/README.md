# Hue Material You — Android PWA & Zero-Dependency Proxy

This folder packages the Material Design 3 Philips Hue Bridge v2 controller as an installable **Android PWA** paired with a zero-dependency Python 3 reverse proxy (`hue_proxy.py`).

Because mobile browsers block `fetch()` calls to a local Hue Bridge's self-signed HTTPS certificate across origins, `hue_proxy.py` serves the web app and proxies `/clip/`, `/api`, and `/eventstream/` directly to your Hue Bridge on the LAN — eliminating mobile CORS and self-signed TLS prompts.

## Files Included

- `index.html` — Full Hue Material You controller configured to use relative API paths (`/clip/v2/...`, `/api`, `/eventstream/clip/v2`) whenever loaded over `http://` or `https://` (with automatic `file://` direct fallback).
- `manifest.json` — Web App Manifest for standalone Android installation.
- `sw.js` — Minimal Service Worker that caches the app shell while keeping all Hue API & SSE calls network-only.
- `icon.svg` — Vector Material You app icon.
- `hue_proxy.py` — Zero-dependency Python 3 threaded HTTP server & Hue Bridge HTTPS reverse proxy (`GET`, `POST`, `PUT`, `DELETE`, and SSE EventStream).

---

## 1. Run the Proxy on Your Linux Host

Open a terminal in the `android-pwa/` directory and start the proxy (Python 3 standard library only — no `pip install` needed):

```bash
cd android-pwa
python3 hue_proxy.py
```

By default, it listens on `0.0.0.0:8080` and forwards Hue API calls to `https://192.168.0.96`. To use a different Bridge IP or port:

```bash
python3 hue_proxy.py --bridge 192.168.1.50 --port 8080
```

> **Firewall note (UFW / Linux Mint / Ubuntu):** If your phone can't reach port `8080`, allow LAN traffic on that port:
> ```bash
> sudo ufw allow 8080/tcp
> ```

---

## 2. Find Your Linux Host's LAN IP

Run either command on your Linux machine:

```bash
hostname -I
```

or:

```bash
ip -4 addr show | grep inet
```

Look for your local Wi-Fi/Ethernet address (for example, `192.168.0.42`).

---

## 3. Open & Install on Android (Chrome)

1. Make sure your Android phone is on the **same Wi-Fi network** as your Linux host.
2. Open **Chrome** on Android and visit:
   ```text
   http://<YOUR_LINUX_LAN_IP>:8080
   ```
   *(Example: `http://192.168.0.42:8080`)*
3. Pair your bridge right from the setup card by clicking **2. Pair with Link Button** (Step 1 certificate authorization is not needed when using `hue_proxy.py`!), or import your exported `hue-m3-config.json` in the **Bridge** tab.
4. Tap Chrome's **⋮ menu** → **Add to Home screen** → **Install** (or **Add**).

> **Tip for full standalone PWA mode over LAN HTTP:** Chrome only enables Service Workers & full standalone PWA install on `https://`, `localhost`, or whitelisted LAN origins. To unlock full standalone PWA mode for your LAN IP in Android Chrome:
> 1. Open `chrome://flags/#unsafely-treat-insecure-origin-as-secure`
> 2. Enable the flag and add `http://<YOUR_LINUX_LAN_IP>:8080`
> 3. Relaunch Chrome, reload the app, and tap **⋮ → Install app**.
