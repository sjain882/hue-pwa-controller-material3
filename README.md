# Hue Material You — Portable Philips Hue Bridge v2 Controller

A responsive, zero-dependency **Material Design 3 (Material You)** web controller for the **Philips Hue Bridge v2 (CLIP API v2)**.

It runs directly from `file://` as a single self-contained `index.html` on Windows, macOS, or Linux — with no Node server, no build step, and no external CDN dependencies. It also includes a separate **`android-pwa/`** package with a zero-dependency Python 3 reverse proxy so you can install it as a standalone PWA on Android without mobile CORS or self-signed certificate issues.

---

## Features

- **Direct Hue CLIP API v2 (`file://` compatible)**
  - Direct `fetch()` integration with `/clip/v2/resource/...` (`room`, `zone`, `grouped_light`, `light`, `scene`, `device`) and real-time `/eventstream/clip/v2` SSE updates with automatic 6-second polling fallback.
  - Built-in **Onboarding & Self-Signed Certificate Wizard** (defaults to `192.168.0.96`, opens `/api/unauthenticated/config` to trust the Signify bridge cert, and polls `POST /api` while you press the physical Link button).
  - **Portable Config**: Saves Bridge IP, App Key, Theme Mode, and Startup View to `localStorage` with one-click **Export / Import JSON** to copy settings across PCs.
  - **Mock Demo Mode**: Built-in header toggle (`?demo=1`) simulating 5 rooms, 2 zones, 15 lights, and 14 scenes without a physical bridge.
- **Authentic Material Design 3 (Material You) & Color Science**
  - Inline **OKLCH / HCT-calibrated dynamic tonal palette generator** computes full `--md-sys-color-*` tokens for both Light and Dark themes, dynamically re-tinting the UI to the active room's dominant light color.
  - **System (Auto) / Light / Dark Theme Mode** with live `prefers-color-scheme` detection across Windows 10/11, macOS, Android, and Linux (Cinnamon/GTK portals).
  - `28px` squircle room cards, `9999px` pill controls, Android 15-style chunky capsule brightness sliders with dual-layer contrast labels, desktop **M3 Navigation Rail**, and mobile **M3 Bottom Navigation Bar**.
  - Inline **Wide RGB D65 CIE `xy` ↔ sRGB/Hex** (with Hue Gamut C clamping) and **Kelvin ↔ Mirek (`153–500`)** converters, interactive 2D Color Pad, White Temperature slider, and Hue Dynamic Effects (`Candle`, `Fireplace`, `Prism`, `Opal`, `Glisten`, `Sparkle`).
- **Smooth Controls & Rate-Limit Protection**
  - **60fps optimistic UI updates** with pointer drag, keyboard arrows, and non-passive **mouse-wheel scrolling** directly over any slider track (without scrolling the page).
  - **Trailing-edge latest-value PUT queue** (~120ms debounce) with non-overlapping in-flight guards and a `1500ms` per-resource interaction lock to prevent slider jump-back from stale poll/SSE echoes.
  - **Configurable Startup View / Pinned Light** in Settings to launch directly into any tab, room, zone, or individual light.

---

## Repository Structure

```text
hue-m3-controller/
├── index.html             # Single-file portable controller (runs directly via file://)
├── android-pwa/           # Installable Android PWA + Python 3 LAN reverse proxy
│   ├── index.html         # PWA build (uses relative /clip/ & /api paths over HTTP)
│   ├── manifest.json      # Web App Manifest
│   ├── sw.js              # App-shell Service Worker (bypasses cache for Hue API/SSE)
│   ├── icon.svg           # Vector Material You app icon
│   ├── hue_proxy.py       # Zero-dependency Python 3 reverse proxy (port 8080)
│   └── README.md          # Linux host & Android Chrome installation guide
├── .gitignore
└── README.md
```

---

## Quick Start (Desktop — `file://`)

1. Double-click **`index.html`** (or open it in Chrome, Edge, Firefox, or Brave via `file://`).
2. To explore without a physical bridge, toggle **Demo Mode** in the top header (or append `?demo=1` to the URL).
3. To connect your Philips Hue Bridge:
   - Enter your Bridge IP (default `192.168.0.96`).
   - Click **1. Authorize Bridge Certificate**, accept the browser warning (**Advanced → Proceed**), then return to the app tab.
   - Click **2. Pair with Link Button** and press the physical Link button on top of your Hue Bridge.

---

## Quick Start (Android PWA via Linux Host)

See **[android-pwa/README.md](android-pwa/README.md)** for full instructions. In short:

```bash
cd android-pwa
python3 hue_proxy.py --bridge 192.168.0.96 --port 8080
```

Then open `http://<YOUR_LINUX_LAN_IP>:8080` in Chrome on Android and choose **Add to Home screen / Install**.
