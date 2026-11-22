# Hue Material You — Portable Philips Hue Bridge v2 Controller

A responsive, zero-dependency **Material Design 3 (Material You)** web controller for the **Philips Hue Bridge v2 (CLIP API v2)**.

It runs directly from `file://` as a single self-contained `index.html` on Windows, macOS, and Linux — no Node server, no build step, and no external CDN dependencies. It also includes an automated cross-platform desktop app/shortcut builder (`install_app.py` / `install_windows.ps1`) and a separate **`android-pwa/`** package with a zero-dependency Python 3 reverse proxy for Android phones, Firefox, and Safari.

---

## Features

- **Direct Hue CLIP API v2 (`file://` compatible)**
  - Communicates directly with `/clip/v2/resource/...` (`room`, `zone`, `grouped_light`, `light`, `scene`, `device`) plus `/eventstream/clip/v2` SSE real-time updates and automatic 6-second polling fallback.
  - Built-in **Onboarding & Self-Signed Certificate Wizard** (defaults to `192.168.0.96`, opens `/api/unauthenticated/config` to trust the bridge cert, and polls `POST /api` while you press the Link button).
  - Saves Bridge IP, App Key, Theme Mode, and Startup View in `localStorage` with one-click **Export / Import JSON** to move settings across devices.
  - **Mock Demo Mode** toggle in the header (or `?demo=1`) to explore 5 simulated rooms, 2 zones, 15 lights, and 14 scenes without a physical bridge.
- **Authentic Material Design 3 & Color Science**
  - Inline **OKLCH / HCT-calibrated dynamic tonal palette generator** computes full `--md-sys-color-*` tokens for Light and Dark themes, dynamically re-tinting the UI to the active room's dominant light color.
  - **System (Auto) / Light / Dark Theme Mode** with live `prefers-color-scheme` detection across Windows 10/11, macOS, Android, and Linux (Cinnamon / GTK / GNOME portals).
  - `28px` squircle room cards, `9999px` pill controls, chunky Android 15-style capsule sliders with dual-layer contrast labels, desktop **M3 Navigation Rail**, and mobile **M3 Bottom Navigation Bar**.
  - Inline **Wide RGB D65 CIE `xy` ↔ sRGB/Hex** (Gamut C clamped) and **Kelvin ↔ Mirek (`153–500`)** converters, 2D Color Pad, White Temperature slider, and Dynamic Effects (`Candle`, `Fireplace`, `Prism`, `Opal`, `Glisten`, `Sparkle`).
- **Smooth Controls & Rate-Limit Protection**
  - **60fps optimistic UI updates** via pointer drag, keyboard arrows, and non-passive **mouse-wheel scrolling** directly over any slider track (adjusts brightness/Kelvin without scrolling the page).
  - **Trailing-edge latest-value PUT queue** (~120ms debounce) with non-overlapping in-flight guards and a `1500ms` per-resource interaction lock so stale poll/SSE echoes never snap sliders backward.
  - **Configurable Startup View / Pinned Light** to open directly to any tab, room, zone, or individual light card on launch.

---

## Repository Structure

```text
hue-m3-controller/
├── index.html             # Single-file portable controller (runs directly via file://)
├── install_app.py         # Cross-platform desktop app & shortcut builder (Win / macOS / Linux)
├── install_windows.ps1    # Native Windows PowerShell shortcut builder (no Python required)
├── android-pwa/           # Installable Android PWA + Python 3 reverse proxy (also for Firefox/Safari)
│   ├── index.html         # Uses relative /clip/, /api, /eventstream/ paths over HTTP
│   ├── manifest.json      # Web App Manifest
│   ├── sw.js              # App-shell Service Worker (network-only for Hue API & SSE)
│   ├── icon.svg           # Vector Material You app icon
│   ├── hue_proxy.py       # Zero-dependency Python 3 reverse proxy (0.0.0.0:8080)
│   └── README.md          # Dedicated Linux host & Android PWA instructions
├── .gitignore
└── README.md
```

---

## Quick Start (Automated Shortcut Builder)

Turn `index.html` into a native standalone desktop app with a **custom title**, **custom icon** (built-in warm amber lightbulb SVG, local `.svg`/`.png`, or pasted SVG markup), **auto-detected Chromium browser**, and an isolated persistent profile directory so your Hue Bridge API key stays saved.

### Windows, macOS, or Linux (Python 3 — Standard Library Only)

```bash
python3 install_app.py
```

*(Preview without modifying any files or system shortcuts:)*

```bash
python3 install_app.py --dry-run
```

What `install_app.py` builds for each OS:
- **Windows:** Generates a valid `.ico` in `%LOCALAPPDATA%\HueController\` (headless Edge/Chrome rasterization + pure-Python ICO packer, with PowerShell `System.Drawing` fallback) and creates **Desktop** and **Start Menu** `.lnk` shortcuts.
- **Linux:** Installs the icon to `~/.local/share/icons/<slug>.svg`, creates an executable `~/.local/share/applications/<slug>.desktop` entry with `StartupWMClass`, and runs `update-desktop-database`.
- **macOS:** Builds a native `~/Applications/<Title>.app` bundle (`Contents/MacOS/`, `Contents/Info.plist`, and `Contents/Resources/AppIcon.icns` via `sips` + `iconutil`).

### Windows Without Python (Native PowerShell)

Right-click `install_windows.ps1` → **Run with PowerShell**, or run in PowerShell from the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
```

*(Dry-run preview:)*

```powershell
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1 -DryRun -Yes
```

---

## Manual Standalone App Commands (All Browsers & OSs)

Prefer to create your own launcher manually? Replace `<PATH_TO_INDEX>` below with the full path to `index.html`. Each command uses a dedicated `--user-data-dir` profile so your saved Hue Bridge key and settings persist across restarts without touching your main browser profile.

### Windows (PowerShell / Shortcut Target)

Replace `C:/path/to/hue-m3-controller/index.html` with your actual path (using forward slashes inside `file:///`).

#### Microsoft Edge
```powershell
& "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe" `
  --start-maximized `
  --app="file:///C:/path/to/hue-m3-controller/index.html" `
  --disable-web-security `
  --ignore-certificate-errors `
  --user-data-dir="$env:LOCALAPPDATA\HueController\profile"
```

#### Google Chrome
```powershell
& "$env:ProgramFiles\Google\Chrome\Application\chrome.exe" `
  --start-maximized `
  --app="file:///C:/path/to/hue-m3-controller/index.html" `
  --disable-web-security `
  --ignore-certificate-errors `
  --user-data-dir="$env:LOCALAPPDATA\HueController\profile"
```

#### Brave
```powershell
& "$env:ProgramFiles\BraveSoftware\Brave-Browser\Application\brave.exe" `
  --start-maximized `
  --app="file:///C:/path/to/hue-m3-controller/index.html" `
  --disable-web-security `
  --ignore-certificate-errors `
  --user-data-dir="$env:LOCALAPPDATA\HueController\profile"
```

#### Vivaldi
```powershell
& "$env:LOCALAPPDATA\Vivaldi\Application\vivaldi.exe" `
  --start-maximized `
  --app="file:///C:/path/to/hue-m3-controller/index.html" `
  --disable-web-security `
  --ignore-certificate-errors `
  --user-data-dir="$env:LOCALAPPDATA\HueController\profile"
```

---

### macOS (Terminal `open -na`)

Replace `/Users/you/hue-m3-controller/index.html` with your actual path.

#### Google Chrome
```bash
open -na "Google Chrome" --args \
  --start-maximized \
  --app="file:///Users/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/Library/Application Support/hue-controller-profile"
```

#### Microsoft Edge
```bash
open -na "Microsoft Edge" --args \
  --start-maximized \
  --app="file:///Users/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/Library/Application Support/hue-controller-profile"
```

#### Brave
```bash
open -na "Brave Browser" --args \
  --start-maximized \
  --app="file:///Users/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/Library/Application Support/hue-controller-profile"
```

#### Arc
```bash
open -na "Arc" --args \
  --app="file:///Users/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/Library/Application Support/hue-controller-profile"
```

---

### Linux (CLI & `.desktop` Launcher)

Replace `/home/you/hue-m3-controller/index.html` with your actual path.

#### Chromium (APT / System Package)
```bash
chromium \
  --class=hue-controller \
  --start-maximized \
  --app="file:///home/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/.local/share/hue-controller-profile"
```
*(On Ubuntu/Debian/Mint, the binary may be `chromium-browser` instead of `chromium`.)*

#### Chromium (Flatpak)
```bash
flatpak run org.chromium.Chromium \
  --class=hue-controller \
  --start-maximized \
  --app="file:///home/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/.local/share/hue-controller-profile"
```

#### Ungoogled Chromium (Native & Flatpak)
```bash
# Native binary
ungoogled-chromium \
  --class=hue-controller \
  --start-maximized \
  --app="file:///home/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/.local/share/hue-controller-profile"

# Flatpak
flatpak run io.github.ungoogled_software.ungoogled_chromium \
  --class=hue-controller \
  --start-maximized \
  --app="file:///home/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/.local/share/hue-controller-profile"
```

#### Google Chrome
```bash
google-chrome \
  --class=hue-controller \
  --start-maximized \
  --app="file:///home/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/.local/share/hue-controller-profile"
```

#### Brave
```bash
brave-browser \
  --class=hue-controller \
  --start-maximized \
  --app="file:///home/you/hue-m3-controller/index.html" \
  --disable-web-security \
  --ignore-certificate-errors \
  --user-data-dir="$HOME/.local/share/hue-controller-profile"
```

#### Manual Linux `.desktop` Template (`~/.local/share/applications/hue-controller.desktop`)
```ini
[Desktop Entry]
Version=1.0
Type=Application
Name=Hue Controller
Comment=Material You Philips Hue Bridge v2 Controller
Exec=chromium --class=hue-controller --start-maximized --app="file:///home/you/hue-m3-controller/index.html" --disable-web-security --ignore-certificate-errors --user-data-dir="/home/you/.local/share/hue-controller-profile"
Icon=/home/you/.local/share/icons/hue-controller.svg
Terminal=false
Categories=Utility;HomeAutomation;
StartupNotify=true
StartupWMClass=hue-controller
```
Make it executable and refresh your application menu:
```bash
chmod +x ~/.local/share/applications/hue-controller.desktop
update-desktop-database ~/.local/share/applications
```

---

## Firefox & Safari (Local Proxy Mode)

**Why a proxy is required:** Unlike Chromium-based browsers, **Firefox** and **Safari** intentionally do not provide a `--disable-web-security` CLI flag for `file://` pages. When a `file://` page sends cross-origin `fetch()` requests with the custom `hue-application-key` header to `https://<BRIDGE_IP>` (which uses a private Signify self-signed certificate), Firefox and Safari block the preflight/TLS connection.

The built-in zero-dependency Python 3 proxy solves this cleanly in **2 steps** by serving the app and forwarding `/clip/`, `/api`, and `/eventstream/` on the same origin (`http://localhost:8080`):

1. **Start the local proxy** (replace `192.168.0.96` with your Hue Bridge IP if different):
   ```bash
   python3 android-pwa/hue_proxy.py --bridge 192.168.0.96 --port 8080
   ```
2. **Open in Firefox or Safari:**
   ```text
   http://localhost:8080
   ```
   Because API calls now go through `http://localhost:8080/clip/v2/...`, there are zero CORS errors and no self-signed certificate prompts — just click **2. Pair with Link Button** (or import your exported `hue-m3-config.json`).

### Standalone macOS Dock App in Safari (macOS Sonoma 14+)
With `http://localhost:8080` open in Safari:
1. In the macOS menu bar, click **File → Add to Dock…**
2. Name it **Hue Controller** and click **Add**.
3. Safari creates a standalone macOS Dock app that picks up the Material You icon and dynamic title bar automatically (just keep `hue_proxy.py` running in the background or as a login item).

---

## Android PWA Setup

Control your lights from your phone as a standalone home-screen app — no cloud account, no self-signed cert warnings, and no mobile CORS errors.

### 1. Run `hue_proxy.py` on a Linux / LAN Host
From the repository root:
```bash
cd android-pwa
python3 hue_proxy.py --bridge 192.168.0.96 --port 8080
```
*(Python 3 standard library only — no `pip install` needed. If your Linux firewall blocks port `8080`, allow it with `sudo ufw allow 8080/tcp`.)*

### 2. Find Your Host's LAN IP
- **Linux:** `hostname -I` or `ip -4 addr show | grep inet`
- **macOS:** `ipconfig getifaddr en0`
- **Windows:** `ipconfig` (look for `IPv4 Address`)

Example LAN IP: `192.168.0.42`.

### 3. Open & Install on Android (Chrome / Brave / Edge)
1. Connect your Android device to the **same Wi-Fi network** as the host running `hue_proxy.py`.
2. Open **Chrome**, **Brave**, or **Microsoft Edge** on Android and visit:
   ```text
   http://<YOUR_HOST_LAN_IP>:8080
   ```
   *(Example: `http://192.168.0.42:8080`)*
3. Pair with your bridge using **2. Pair with Link Button** (Step 1 cert trust is skipped automatically over the proxy) or import your `hue-m3-config.json` in the **Bridge** tab.
4. Install to your Home Screen:
   - **Chrome:** Tap **⋮ → Add to Home screen → Install** (or **Add**)
   - **Brave:** Tap **⋮ → Add to Home screen → Install**
   - **Edge:** Tap **≡ → Add to phone → Install**

> **Tip for full standalone PWA mode over LAN HTTP:** Mobile Chromium browsers restrict full Service Worker / standalone PWA installation to `https://` or `localhost` unless your LAN origin is whitelisted. To enable full borderless standalone mode in Android Chrome/Brave/Edge:
> 1. Open `chrome://flags/#unsafely-treat-insecure-origin-as-secure` (or `edge://flags/...` / `brave://flags/...`)
> 2. Enable it and add `http://<YOUR_HOST_LAN_IP>:8080`
> 3. Relaunch the browser, reload the page, and tap **Install app**.

See [android-pwa/README.md](android-pwa/README.md) for additional proxy options.
