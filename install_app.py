#!/usr/bin/env python3
"""
Hue Material You — Cross-Platform Desktop App Wrapper & Shortcut Builder
Zero-dependency Python 3 script (standard library only) for Windows, macOS, and Linux.

Usage:
    python3 install_app.py
    python3 install_app.py --dry-run --title "Hue Controller" --yes
"""

import argparse
import html
import os
import platform
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
INDEX_HTML = SCRIPT_DIR / "index.html"

DEFAULT_APP_TITLE = "Hue Controller"

BUILTIN_SVG_ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#2b1e1a"/>
      <stop offset="100%" stop-color="#141218"/>
    </linearGradient>
    <linearGradient id="amberGlow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffd180"/>
      <stop offset="50%" stop-color="#ff9e43"/>
      <stop offset="100%" stop-color="#ff6d3f"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="124" fill="url(#bg)"/>
  <circle cx="256" cy="212" r="148" fill="url(#amberGlow)" opacity="0.24"/>
  <path d="M204 402c0 12 10 22 22 22h60c12 0 22-10 22-22v-14H204v14zm52-310c-76 0-138 62-138 138 0 47 23 88 59 113v29c0 12 10 22 22 22h114c12 0 22-10 22-22v-29c36-25 59-66 59-113 0-76-62-138-138-138z" fill="url(#amberGlow)"/>
</svg>
"""


def slugify(title: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", title.strip()).strip("-").lower()
    return s or "hue-controller"


def pascal_dir_name(title: str) -> str:
    parts = re.findall(r"[a-zA-Z0-9]+", title.strip())
    if not parts:
        return "HueController"
    return "".join(p[0].upper() + p[1:] for p in parts)


def file_uri(path: Path) -> str:
    resolved = path.resolve()
    if platform.system() == "Windows":
        # Path.as_uri() produces file:///C:/Users/...
        return resolved.as_uri()
    return "file://" + urllib.parse.quote(str(resolved))


def update_index_title(index_path: Path, new_title: str, dry_run: bool = False) -> bool:
    if not index_path.exists():
        print(f"[!] Warning: {index_path} not found; skipping <title> update.")
        return False
    content = index_path.read_text(encoding="utf-8")
    escaped = html.escape(new_title, quote=False)
    updated, count = re.subn(
        r"<title>.*?</title>",
        f"<title>{escaped}</title>",
        content,
        count=1,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if count == 0:
        print(f"[!] Warning: No <title> tag found in {index_path}.")
        return False
    if dry_run:
        print(f"[DRY-RUN] Would update <title> in {index_path} -> <title>{escaped}</title>")
        return True
    index_path.write_text(updated, encoding="utf-8")
    print(f"[OK] Updated <title> in {index_path} -> {new_title}")
    return True


# ---------------------------------------------------------------------------
# Browser Auto-Detection (Windows, macOS, Linux)
# ---------------------------------------------------------------------------

def detect_browsers(system_name: str = None) -> list:
    """Return list of dicts: {'name': str, 'exec': str, 'flatpak': bool, 'wm_class': str}."""
    sys_name = system_name or platform.system()
    found = []
    seen = set()

    def add(name: str, exe: str, flatpak: bool = False, wm_class: str = ""):
        key = exe.lower()
        if key not in seen:
            seen.add(key)
            found.append({"name": name, "exec": exe, "flatpak": flatpak, "wm_class": wm_class})

    if sys_name == "Windows":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")

        candidates = [
            ("Microsoft Edge", [
                Path(pf86) / "Microsoft/Edge/Application/msedge.exe",
                Path(pf) / "Microsoft/Edge/Application/msedge.exe",
            ]),
            ("Google Chrome", [
                Path(pf) / "Google/Chrome/Application/chrome.exe",
                Path(pf86) / "Google/Chrome/Application/chrome.exe",
                Path(local) / "Google/Chrome/Application/chrome.exe",
            ]),
            ("Brave", [
                Path(pf) / "BraveSoftware/Brave-Browser/Application/brave.exe",
                Path(pf86) / "BraveSoftware/Brave-Browser/Application/brave.exe",
                Path(local) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            ]),
            ("Vivaldi", [
                Path(local) / "Vivaldi/Application/vivaldi.exe",
                Path(pf) / "Vivaldi/Application/vivaldi.exe",
            ]),
            ("Chromium", [
                Path(local) / "Chromium/Application/chrome.exe",
                Path(pf) / "Chromium/Application/chrome.exe",
            ]),
            ("Ungoogled Chromium", [
                Path(local) / "Ungoogled Chromium/Application/chrome.exe",
                Path(pf) / "Ungoogled Chromium/Application/chrome.exe",
            ]),
        ]
        for name, paths in candidates:
            for p in paths:
                if p.exists():
                    add(name, str(p))
                    break
        for name, bin_name in [
            ("Microsoft Edge", "msedge"),
            ("Google Chrome", "chrome"),
            ("Brave", "brave"),
            ("Vivaldi", "vivaldi"),
        ]:
            w = shutil.which(bin_name)
            if w:
                add(name, w)

    elif sys_name == "Darwin":
        home_apps = Path.home() / "Applications"
        sys_apps = Path("/Applications")
        candidates = [
            ("Google Chrome", "Google Chrome.app/Contents/MacOS/Google Chrome"),
            ("Microsoft Edge", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
            ("Brave", "Brave Browser.app/Contents/MacOS/Brave Browser"),
            ("Vivaldi", "Vivaldi.app/Contents/MacOS/Vivaldi"),
            ("Chromium", "Chromium.app/Contents/MacOS/Chromium"),
            ("Ungoogled Chromium", "Chromium.app/Contents/MacOS/Chromium"),
            ("Arc", "Arc.app/Contents/MacOS/Arc"),
        ]
        for name, rel in candidates:
            for root in (sys_apps, home_apps):
                p = root / rel
                if p.exists():
                    add(name, str(p))
                    break

    else:  # Linux / BSD
        native_candidates = [
            ("Google Chrome", ["google-chrome", "google-chrome-stable"], "Google-chrome"),
            ("Microsoft Edge", ["microsoft-edge", "microsoft-edge-stable"], "Microsoft-edge"),
            ("Brave", ["brave-browser", "brave-browser-stable", "brave"], "Brave-browser"),
            ("Chromium", ["chromium", "chromium-browser"], "Chromium"),
            ("Ungoogled Chromium", ["ungoogled-chromium"], "Chromium"),
            ("Vivaldi", ["vivaldi", "vivaldi-stable"], "Vivaldi-stable"),
        ]
        for name, bins, wm_cls in native_candidates:
            for b in bins:
                w = shutil.which(b)
                if w:
                    add(name, w, flatpak=False, wm_class=wm_cls)
                    break

        if shutil.which("flatpak"):
            flatpak_apps = [
                ("Chromium (Flatpak)", "org.chromium.Chromium", "Chromium"),
                ("Ungoogled Chromium (Flatpak)", "io.github.ungoogled_software.ungoogled_chromium", "Chromium"),
                ("Google Chrome (Flatpak)", "com.google.Chrome", "Google-chrome"),
                ("Brave (Flatpak)", "com.brave.Browser", "Brave-browser"),
                ("Microsoft Edge (Flatpak)", "com.microsoft.Edge", "Microsoft-edge"),
            ]
            for name, app_id, wm_cls in flatpak_apps:
                res = subprocess.run(
                    ["flatpak", "info", app_id],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if res.returncode == 0:
                    add(name, f"flatpak run {app_id}", flatpak=True, wm_class=wm_cls)

    return found


# ---------------------------------------------------------------------------
# Pure-Python PNG-in-ICO Packing & Headless SVG/PNG Rendering
# ---------------------------------------------------------------------------

def png_dimensions(png_bytes: bytes) -> tuple:
    """Read (width, height) from PNG IHDR chunk."""
    if len(png_bytes) < 24 or png_bytes[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG data")
    w, h = struct.unpack(">II", png_bytes[16:24])
    return w, h


def pack_png_to_ico(png_bytes: bytes) -> bytes:
    """Pack a single PNG image (ideally 256x256) into a valid Windows .ico binary."""
    w, h = png_dimensions(png_bytes)
    width_byte = 0 if w >= 256 else w
    height_byte = 0 if h >= 256 else h
    # ICONDIR: reserved(2)=0, type(2)=1 (ICO), count(2)=1
    icondir = struct.pack("<HHH", 0, 1, 1)
    # ICONDIRENTRY: width(1), height(1), colorCount(1), reserved(1), planes(2), bpp(2), size(4), offset(4)
    entry = struct.pack("<BBBBHHII", width_byte, height_byte, 0, 0, 1, 32, len(png_bytes), 6 + 16)
    return icondir + entry + png_bytes


def render_svg_to_png_headless(svg_text: str, browser_exec: str, output_png: Path, size: int = 256) -> bool:
    """Use headless Chromium/Edge/Chrome to rasterize an SVG cleanly to a transparent PNG."""
    if not browser_exec or browser_exec.startswith("flatpak "):
        return False
    if not Path(browser_exec).exists() and not shutil.which(browser_exec):
        return False

    with tempfile.TemporaryDirectory(prefix="hue_icon_") as tmp:
        tmp_dir = Path(tmp)
        svg_file = tmp_dir / "icon.svg"
        html_file = tmp_dir / "render.html"
        profile_dir = tmp_dir / "prof"
        svg_file.write_text(svg_text, encoding="utf-8")
        html_file.write_text(
            f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;width:{size}px;height:{size}px;overflow:hidden;background:transparent;}}
img{{display:block;width:{size}px;height:{size}px;object-fit:contain;}}
</style></head><body><img src="icon.svg"></body></html>""",
            encoding="utf-8",
        )
        cmd = [
            browser_exec,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            f"--window-size={size},{size}",
            f"--user-data-dir={profile_dir}",
            f"--screenshot={output_png}",
            file_uri(html_file),
        ]
        try:
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            return res.returncode == 0 and output_png.exists() and output_png.stat().st_size > 100
        except Exception:
            return False


def powershell_fallback_png(output_png: Path, source_png: Path = None, size: int = 256) -> bool:
    """Windows fallback using System.Drawing to resize a PNG or draw the warm amber bulb icon."""
    if platform.system() != "Windows":
        return False
    out_str = str(output_png).replace("'", "''")
    if source_png and source_png.exists():
        src_str = str(source_png).replace("'", "''")
        ps_code = f"""
Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile('{src_str}')
$bmp = New-Object System.Drawing.Bitmap({size}, {size})
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'HighQuality'
$g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::Transparent)
$g.DrawImage($src, 0, 0, {size}, {size})
$bmp.Save('{out_str}', [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose(); $src.Dispose()
"""
    else:
        ps_code = f"""
Add-Type -AssemblyName System.Drawing
$bmp = New-Object System.Drawing.Bitmap({size}, {size})
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'
$g.Clear([System.Drawing.Color]::Transparent)
$bgBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 28, 22, 24))
$g.FillEllipse($bgBrush, 8, 8, {size - 16}, {size - 16})
$glowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(70, 255, 148, 66))
$g.FillEllipse($glowBrush, 36, 26, {size - 72}, {size - 72})
$bulbBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 160, 68))
$g.FillEllipse($bulbBrush, 68, 42, 120, 120)
$g.FillRectangle($bulbBrush, 98, 146, 60, 34)
$baseBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 232, 126, 52))
$g.FillRectangle($baseBrush, 102, 186, 52, 18)
$bmp.Save('{out_str}', [System.Drawing.Imaging.ImageFormat]::Png)
$bgBrush.Dispose(); $glowBrush.Dispose(); $bulbBrush.Dispose(); $baseBrush.Dispose(); $g.Dispose(); $bmp.Dispose()
"""
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_code],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        return res.returncode == 0 and output_png.exists() and output_png.stat().st_size > 100
    except Exception:
        return False


# ---------------------------------------------------------------------------
# OS-Specific Installers
# ---------------------------------------------------------------------------

def install_windows(title: str, icon_spec: dict, browser: dict, index_path: Path, dry_run: bool = False):
    local_app_data = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    app_data = Path(os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming")))
    desktop_dir = Path.home() / "Desktop"
    start_menu_dir = app_data / "Microsoft/Windows/Start Menu/Programs"

    dir_name = pascal_dir_name(title)
    slug = slugify(title)
    app_dir = local_app_data / dir_name
    profile_dir = app_dir / "profile"
    ico_path = app_dir / f"{slug}.ico"
    desktop_lnk = desktop_dir / f"{title}.lnk"
    start_lnk = start_menu_dir / f"{title}.lnk"

    target_url = file_uri(index_path)
    args_str = (
        f'--start-maximized --app="{target_url}" '
        f'--disable-web-security --ignore-certificate-errors '
        f'--user-data-dir="{profile_dir}"'
    )

    if dry_run:
        print("\n[DRY-RUN] Windows installation plan:")
        print(f"  App Data Dir : {app_dir}")
        print(f"  Icon (.ico)  : {ico_path}")
        print(f"  Desktop .lnk : {desktop_lnk}")
        print(f"  Start .lnk   : {start_lnk}")
        print(f"  Target Exe   : {browser['exec']}")
        print(f"  Arguments    : {args_str}")
        return

    app_dir.mkdir(parents=True, exist_ok=True)
    profile_dir.mkdir(parents=True, exist_ok=True)

    # Generate valid .ico
    with tempfile.TemporaryDirectory(prefix="hue_ico_") as tmp:
        tmp_png = Path(tmp) / "icon_256.png"
        png_ready = False

        if icon_spec["kind"] == "png":
            src_png = Path(icon_spec["path"])
            png_ready = powershell_fallback_png(tmp_png, source_png=src_png, size=256)
            if not png_ready:
                shutil.copyfile(src_png, tmp_png)
                png_ready = True
        else:
            svg_text = icon_spec["svg"]
            (app_dir / f"{slug}.svg").write_text(svg_text, encoding="utf-8")
            png_ready = render_svg_to_png_headless(svg_text, browser["exec"], tmp_png, size=256)
            if not png_ready:
                print("[i] Headless SVG rasterization unavailable; using PowerShell System.Drawing icon fallback.")
                png_ready = powershell_fallback_png(tmp_png, size=256)

        if png_ready and tmp_png.exists():
            ico_bytes = pack_png_to_ico(tmp_png.read_bytes())
            ico_path.write_bytes(ico_bytes)
            print(f"[OK] Generated Windows icon: {ico_path}")
        else:
            print("[!] Warning: Could not generate .ico; shortcuts will use the browser icon.")
            ico_path = None

    # Create Desktop & Start Menu .lnk via WScript.Shell COM
    def ps_escape(s: str) -> str:
        return s.replace("'", "''")

    icon_line = f"$s.IconLocation = '{ps_escape(str(ico_path))},0'" if ico_path else ""
    ps_script = f"""
$ws = New-Object -ComObject WScript.Shell
foreach ($lnk in @('{ps_escape(str(desktop_lnk))}', '{ps_escape(str(start_lnk))}')) {{
    $parent = Split-Path -Parent $lnk
    if (-not (Test-Path $parent)) {{ New-Item -ItemType Directory -Path $parent -Force | Out-Null }}
    $s = $ws.CreateShortcut($lnk)
    $s.TargetPath = '{ps_escape(browser["exec"])}'
    $s.Arguments = '{ps_escape(args_str)}'
    $s.WorkingDirectory = '{ps_escape(str(index_path.parent))}'
    $s.Description = '{ps_escape(title)} (Philips Hue Bridge v2)'
    {icon_line}
    $s.Save()
}}
"""
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"PowerShell shortcut creation failed: {res.stderr.strip()}")

    print(f"[OK] Created Desktop shortcut   : {desktop_lnk}")
    print(f"[OK] Created Start Menu shortcut: {start_lnk}")


def install_linux(title: str, icon_spec: dict, browser: dict, index_path: Path, dry_run: bool = False):
    slug = slugify(title)
    icons_dir = Path.home() / ".local/share/icons"
    apps_dir = Path.home() / ".local/share/applications"
    profile_dir = Path.home() / f".local/share/{slug}-profile"

    ext = "png" if icon_spec["kind"] == "png" else "svg"
    icon_dest = icons_dir / f"{slug}.{ext}"
    desktop_file = apps_dir / f"{slug}.desktop"

    target_url = file_uri(index_path)
    wm_class = slug
    exec_cmd = (
        f'{browser["exec"]} --class={wm_class} --start-maximized '
        f'--app="{target_url}" --disable-web-security --ignore-certificate-errors '
        f'--user-data-dir="{profile_dir}"'
    )

    desktop_content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name={title}
Comment=Material You Philips Hue Bridge v2 Controller
Exec={exec_cmd}
Icon={icon_dest}
Terminal=false
Categories=Utility;HomeAutomation;
StartupNotify=true
StartupWMClass={wm_class}
"""

    if dry_run:
        print("\n[DRY-RUN] Linux installation plan:")
        print(f"  Icon file    : {icon_dest}")
        print(f"  Profile dir  : {profile_dir}")
        print(f"  Desktop file : {desktop_file}")
        print("  --- .desktop contents ---")
        print(desktop_content.strip())
        return

    icons_dir.mkdir(parents=True, exist_ok=True)
    apps_dir.mkdir(parents=True, exist_ok=True)
    profile_dir.mkdir(parents=True, exist_ok=True)

    if icon_spec["kind"] == "png":
        shutil.copyfile(icon_spec["path"], icon_dest)
    else:
        icon_dest.write_text(icon_spec["svg"], encoding="utf-8")
    print(f"[OK] Saved icon: {icon_dest}")

    desktop_file.write_text(desktop_content, encoding="utf-8")
    os.chmod(desktop_file, 0o755)
    print(f"[OK] Created desktop launcher: {desktop_file}")

    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(apps_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[OK] Updated desktop database: {apps_dir}")


def install_macos(title: str, icon_spec: dict, browser: dict, index_path: Path, dry_run: bool = False):
    slug = slugify(title)
    app_bundle = Path.home() / "Applications" / f"{title}.app"
    contents_dir = app_bundle / "Contents"
    macos_dir = contents_dir / "MacOS"
    resources_dir = contents_dir / "Resources"
    launcher_path = macos_dir / slug
    info_plist_path = contents_dir / "Info.plist"
    icns_path = resources_dir / "AppIcon.icns"
    profile_dir = f"$HOME/Library/Application Support/{slug}-profile"
    target_url = file_uri(index_path)

    launcher_script = f"""#!/bin/bash
PROFILE_DIR="{profile_dir}"
mkdir -p "$PROFILE_DIR"
exec "{browser['exec']}" \\
  --start-maximized \\
  --app="{target_url}" \\
  --disable-web-security \\
  --ignore-certificate-errors \\
  --user-data-dir="$PROFILE_DIR"
"""

    plist_data = {
        "CFBundleName": title,
        "CFBundleDisplayName": title,
        "CFBundleIdentifier": f"local.hue.m3.{slug}",
        "CFBundleVersion": "1.0",
        "CFBundleShortVersionString": "1.0",
        "CFBundlePackageType": "APPL",
        "CFBundleExecutable": slug,
        "CFBundleIconFile": "AppIcon",
        "NSHighResolutionCapable": True,
    }

    if dry_run:
        print("\n[DRY-RUN] macOS installation plan:")
        print(f"  App Bundle   : {app_bundle}")
        print(f"  Launcher     : {launcher_path}")
        print(f"  Info.plist   : {info_plist_path}")
        print(f"  Icon (.icns) : {icns_path}")
        print("  --- Launcher script ---")
        print(launcher_script.strip())
        return

    macos_dir.mkdir(parents=True, exist_ok=True)
    resources_dir.mkdir(parents=True, exist_ok=True)

    launcher_path.write_text(launcher_script, encoding="utf-8")
    os.chmod(launcher_path, 0o755)

    with open(info_plist_path, "wb") as fp:
        plistlib.dump(plist_data, fp)

    # Build AppIcon.icns using sips + iconutil
    with tempfile.TemporaryDirectory(prefix="hue_icns_") as tmp:
        tmp_dir = Path(tmp)
        base_png = tmp_dir / "base_1024.png"
        png_ok = False
        if icon_spec["kind"] == "png":
            shutil.copyfile(icon_spec["path"], base_png)
            png_ok = True
        else:
            png_ok = render_svg_to_png_headless(icon_spec["svg"], browser["exec"], base_png, size=1024)

        if png_ok and shutil.which("sips") and shutil.which("iconutil"):
            iconset_dir = tmp_dir / "AppIcon.iconset"
            iconset_dir.mkdir()
            sizes = [
                ("icon_16x16.png", 16),
                ("icon_16x16@2x.png", 32),
                ("icon_32x32.png", 32),
                ("icon_32x32@2x.png", 64),
                ("icon_128x128.png", 128),
                ("icon_128x128@2x.png", 256),
                ("icon_256x256.png", 256),
                ("icon_256x256@2x.png", 512),
                ("icon_512x512.png", 512),
                ("icon_512x512@2x.png", 1024),
            ]
            for fname, px in sizes:
                subprocess.run(
                    ["sips", "-z", str(px), str(px), str(base_png), "--out", str(iconset_dir / fname)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            res = subprocess.run(
                ["iconutil", "-c", "icns", str(iconset_dir), "-o", str(icns_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0 and icns_path.exists():
                print(f"[OK] Built macOS icon: {icns_path}")
            else:
                print("[!] Warning: iconutil failed to produce AppIcon.icns.")
        else:
            print("[!] Warning: Could not build AppIcon.icns (sips/iconutil or PNG render unavailable).")

    print(f"[OK] Created macOS app bundle: {app_bundle}")


# ---------------------------------------------------------------------------
# Interactive Prompts & CLI Entrypoint
# ---------------------------------------------------------------------------

def prompt_icon(args_icon: str = None, non_interactive: bool = False) -> dict:
    if args_icon:
        p = Path(args_icon).expanduser().resolve()
        if not p.exists():
            raise FileNotFoundError(f"Icon file not found: {p}")
        if p.suffix.lower() == ".png":
            return {"kind": "png", "path": p}
        return {"kind": "svg", "svg": p.read_text(encoding="utf-8")}

    if non_interactive:
        return {"kind": "svg", "svg": BUILTIN_SVG_ICON}

    print("\nChoose an App Icon:")
    print("  [1] Built-in Material You warm amber lightbulb SVG (default)")
    print("  [2] Local .svg or .png file path")
    print("  [3] Paste raw <svg>...</svg> markup")
    choice = input("Icon choice [1]: ").strip() or "1"

    if choice == "2":
        raw_path = input("Path to .svg or .png file: ").strip().strip('"').strip("'")
        p = Path(raw_path).expanduser().resolve()
        if not p.exists():
            raise FileNotFoundError(f"Icon file not found: {p}")
        if p.suffix.lower() == ".png":
            return {"kind": "png", "path": p}
        return {"kind": "svg", "svg": p.read_text(encoding="utf-8")}

    if choice == "3":
        print("Paste your SVG markup below (finish with a line containing </svg> or an empty line):")
        lines = []
        while True:
            try:
                line = input()
            except EOFError:
                break
            if not line.strip() and lines:
                break
            lines.append(line)
            if "</svg>" in line.lower():
                break
        svg_text = "\n".join(lines).strip()
        if "<svg" not in svg_text.lower():
            print("[!] Invalid SVG markup; falling back to built-in icon.")
            return {"kind": "svg", "svg": BUILTIN_SVG_ICON}
        return {"kind": "svg", "svg": svg_text}

    return {"kind": "svg", "svg": BUILTIN_SVG_ICON}


def prompt_browser(detected: list, args_browser: str = None, non_interactive: bool = False) -> dict:
    if args_browser:
        return {"name": Path(args_browser).stem, "exec": args_browser, "flatpak": args_browser.startswith("flatpak "), "wm_class": ""}

    if not detected:
        if non_interactive:
            return {"name": "Chromium", "exec": "chromium", "flatpak": False, "wm_class": "Chromium"}
        custom = input("\nNo Chromium-based browser auto-detected. Enter full path or command: ").strip().strip('"')
        if not custom:
            raise RuntimeError("A Chromium-based browser path is required.")
        return {"name": Path(custom).stem, "exec": custom, "flatpak": False, "wm_class": ""}

    if non_interactive:
        return detected[0]

    print("\nDetected Chromium-based browsers:")
    for idx, b in enumerate(detected, start=1):
        print(f"  [{idx}] {b['name']}  ({b['exec']})")
    print(f"  [{len(detected) + 1}] Enter custom browser path/command")

    sel = input(f"Select browser [1]: ").strip() or "1"
    try:
        n = int(sel)
        if 1 <= n <= len(detected):
            return detected[n - 1]
    except ValueError:
        pass

    custom = input("Enter custom browser path or command: ").strip().strip('"')
    if not custom:
        return detected[0]
    return {"name": Path(custom).stem, "exec": custom, "flatpak": custom.startswith("flatpak "), "wm_class": ""}


def main():
    parser = argparse.ArgumentParser(
        description="Build a native standalone desktop app shortcut for Hue Material You."
    )
    parser.add_argument("--title", help=f"Custom app title (default: {DEFAULT_APP_TITLE})")
    parser.add_argument("--icon", help="Path to a local .svg or .png icon file")
    parser.add_argument("--browser", help="Explicit browser executable path or command")
    parser.add_argument("--target-os", choices=["Windows", "Darwin", "Linux"], help="Override OS target (useful with --dry-run)")
    parser.add_argument("--no-modify-html", action="store_true", help="Do not modify <title> in index.html")
    parser.add_argument("--yes", "-y", action="store_true", help="Non-interactive mode (accept defaults)")
    parser.add_argument("--dry-run", action="store_true", help="Preview all actions without modifying any files or shortcuts")
    args = parser.parse_args()

    sys_name = args.target_os or platform.system()
    print("=== Hue Material You — Desktop App & Shortcut Builder ===")
    print(f"Detected OS : {sys_name}")
    print(f"App HTML    : {INDEX_HTML}")
    if args.dry_run:
        print("Mode        : DRY-RUN (no files or system shortcuts will be modified)")

    if not INDEX_HTML.exists():
        print(f"[!] Error: {INDEX_HTML} not found. Run this script from the repository root.")
        sys.exit(1)

    if args.title:
        title = args.title.strip()
    elif args.yes:
        title = DEFAULT_APP_TITLE
    else:
        title = input(f"\nApp Title [{DEFAULT_APP_TITLE}]: ").strip() or DEFAULT_APP_TITLE

    icon_spec = prompt_icon(args_icon=args.icon, non_interactive=args.yes)
    detected = detect_browsers(system_name=sys_name)
    browser = prompt_browser(detected, args_browser=args.browser, non_interactive=args.yes)

    print(f"\nConfiguration:")
    print(f"  Title   : {title}")
    print(f"  Icon    : {icon_spec['kind'].upper()}" + (f" ({icon_spec['path']})" if "path" in icon_spec else " (SVG)"))
    print(f"  Browser : {browser['name']} -> {browser['exec']}")

    if not args.no_modify_html:
        update_index_title(INDEX_HTML, title, dry_run=args.dry_run)

    if sys_name == "Windows":
        install_windows(title, icon_spec, browser, INDEX_HTML, dry_run=args.dry_run)
    elif sys_name == "Darwin":
        install_macos(title, icon_spec, browser, INDEX_HTML, dry_run=args.dry_run)
    else:
        install_linux(title, icon_spec, browser, INDEX_HTML, dry_run=args.dry_run)

    print("\nDone!" + (" (Dry-run completed; no changes written.)" if args.dry_run else " Launch your new app shortcut to connect to your Hue Bridge."))


if __name__ == "__main__":
    main()
