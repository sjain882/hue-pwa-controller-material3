<#
.SYNOPSIS
    Hue Material You — Native Windows Standalone App & Shortcut Builder (No Python required)

.DESCRIPTION
    Creates Desktop and Start Menu shortcuts launching index.html as a standalone
    desktop app with a custom title, custom .ico icon, and persistent profile directory
    under %LOCALAPPDATA%\HueController.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
    powershell -ExecutionPolicy Bypass -File .\install_windows.ps1 -DryRun -Yes
#>

[CmdletBinding()]
param(
    [string]$Title = "",
    [string]$IconPath = "",
    [string]$BrowserPath = "",
    [switch]$NoModifyHtml,
    [switch]$Yes,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$IndexHtml = Join-Path $ScriptDir "index.html"
$DefaultTitle = "Hue Controller"

$BuiltinSvg = @'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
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
'@

function Get-Slug([string]$Text) {
    $s = ($Text.Trim() -replace '[^a-zA-Z0-9]+', '-').Trim('-').ToLowerInvariant()
    if ([string]::IsNullOrWhiteSpace($s)) { return "hue-controller" }
    return $s
}

function Get-PascalDirName([string]$Text) {
    $parts = [regex]::Matches($Text.Trim(), '[a-zA-Z0-9]+') | ForEach-Object { $_.Value }
    if (-not $parts) { return "HueController" }
    return ($parts | ForEach-Object { $_.Substring(0,1).ToUpperInvariant() + $_.Substring(1) }) -join ""
}

function Get-FileUri([string]$FullPath) {
    return ([System.Uri]$FullPath).AbsoluteUri
}

function Find-ChromiumBrowsers {
    $pf = $env:ProgramFiles
    $pf86 = ${env:ProgramFiles(x86)}
    $local = $env:LOCALAPPDATA

    $candidates = @(
        @{ Name = "Microsoft Edge"; Paths = @("$pf86\Microsoft\Edge\Application\msedge.exe", "$pf\Microsoft\Edge\Application\msedge.exe") },
        @{ Name = "Google Chrome"; Paths = @("$pf\Google\Chrome\Application\chrome.exe", "$pf86\Google\Chrome\Application\chrome.exe", "$local\Google\Chrome\Application\chrome.exe") },
        @{ Name = "Brave"; Paths = @("$pf\BraveSoftware\Brave-Browser\Application\brave.exe", "$pf86\BraveSoftware\Brave-Browser\Application\brave.exe", "$local\BraveSoftware\Brave-Browser\Application\brave.exe") },
        @{ Name = "Vivaldi"; Paths = @("$local\Vivaldi\Application\vivaldi.exe", "$pf\Vivaldi\Application\vivaldi.exe") },
        @{ Name = "Chromium"; Paths = @("$local\Chromium\Application\chrome.exe", "$pf\Chromium\Application\chrome.exe") },
        @{ Name = "Ungoogled Chromium"; Paths = @("$local\Ungoogled Chromium\Application\chrome.exe", "$pf\Ungoogled Chromium\Application\chrome.exe") }
    )

    $found = @()
    foreach ($c in $candidates) {
        foreach ($p in $c.Paths) {
            if ($p -and (Test-Path -LiteralPath $p)) {
                $found += [PSCustomObject]@{ Name = $c.Name; Exec = $p }
                break
            }
        }
    }
    return $found
}

function Convert-PngBytesToIcoBytes([byte[]]$PngBytes) {
    if ($PngBytes.Length -lt 24) { throw "Invalid PNG data" }
    $w = ([uint32]$PngBytes[16] -shl 24) -bor ([uint32]$PngBytes[17] -shl 16) -bor ([uint32]$PngBytes[18] -shl 8) -bor [uint32]$PngBytes[19]
    $h = ([uint32]$PngBytes[20] -shl 24) -bor ([uint32]$PngBytes[21] -shl 16) -bor ([uint32]$PngBytes[22] -shl 8) -bor [uint32]$PngBytes[23]
    $wb = if ($w -ge 256) { [byte]0 } else { [byte]$w }
    $hb = if ($h -ge 256) { [byte]0 } else { [byte]$h }

    $ms = New-Object System.IO.MemoryStream
    $bw = New-Object System.IO.BinaryWriter($ms)
    # ICONDIR
    $bw.Write([uint16]0)
    $bw.Write([uint16]1)
    $bw.Write([uint16]1)
    # ICONDIRENTRY
    $bw.Write($wb)
    $bw.Write($hb)
    $bw.Write([byte]0)
    $bw.Write([byte]0)
    $bw.Write([uint16]1)
    $bw.Write([uint16]32)
    $bw.Write([uint32]$PngBytes.Length)
    $bw.Write([uint32]22)
    # PNG payload
    $bw.Write($PngBytes)
    $bw.Flush()
    $ico = $ms.ToArray()
    $bw.Dispose()
    $ms.Dispose()
    return $ico
}

function Render-SvgWithHeadlessBrowser([string]$SvgText, [string]$BrowserExe, [string]$OutPng) {
    if (-not (Test-Path -LiteralPath $BrowserExe)) { return $false }
    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("hue_icon_" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $tmp -Force | Out-Null
    try {
        $svgFile = Join-Path $tmp "icon.svg"
        $htmlFile = Join-Path $tmp "render.html"
        $profDir = Join-Path $tmp "prof"
        [System.IO.File]::WriteAllText($svgFile, $SvgText, [System.Text.UTF8Encoding]::new($false))
        $htmlContent = '<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;width:256px;height:256px;overflow:hidden;background:transparent;}img{display:block;width:256px;height:256px;object-fit:contain;}</style></head><body><img src="icon.svg"></body></html>'
        [System.IO.File]::WriteAllText($htmlFile, $htmlContent, [System.Text.UTF8Encoding]::new($false))

        $htmlUri = Get-FileUri $htmlFile
        $argList = @(
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            "--window-size=256,256",
            "--user-data-dir=`"$profDir`"",
            "--screenshot=`"$OutPng`"",
            "`"$htmlUri`""
        )
        $proc = Start-Process -FilePath $BrowserExe -ArgumentList $argList -WindowStyle Hidden -PassThru
        if (-not $proc.WaitForExit(20000)) {
            try { $proc.Kill() } catch {}
            return $false
        }
        return (Test-Path -LiteralPath $OutPng) -and ((Get-Item -LiteralPath $OutPng).Length -gt 100)
    } catch {
        return $false
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
}

function Render-FallbackPng([string]$OutPng, [string]$SourcePng = "") {
    Add-Type -AssemblyName System.Drawing
    $bmp = New-Object System.Drawing.Bitmap(256, 256)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.Clear([System.Drawing.Color]::Transparent)
    if ($SourcePng -and (Test-Path -LiteralPath $SourcePng)) {
        $src = [System.Drawing.Image]::FromFile($SourcePng)
        $g.DrawImage($src, 0, 0, 256, 256)
        $src.Dispose()
    } else {
        $bgBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 28, 22, 24))
        $g.FillEllipse($bgBrush, 8, 8, 240, 240)
        $glowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(72, 255, 148, 66))
        $g.FillEllipse($glowBrush, 36, 26, 184, 184)
        $bulbBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 160, 68))
        $g.FillEllipse($bulbBrush, 68, 42, 120, 120)
        $g.FillRectangle($bulbBrush, 98, 146, 60, 34)
        $baseBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 232, 126, 52))
        $g.FillRectangle($baseBrush, 102, 186, 52, 18)
        $bgBrush.Dispose(); $glowBrush.Dispose(); $bulbBrush.Dispose(); $baseBrush.Dispose()
    }
    $bmp.Save($OutPng, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
}

Write-Host "=== Hue Material You — Windows Desktop App & Shortcut Builder ===" -ForegroundColor Cyan
Write-Host "App HTML : $IndexHtml"
if ($DryRun) {
    Write-Host "Mode     : DRY-RUN (no files or shortcuts will be modified)" -ForegroundColor Yellow
}

if (-not (Test-Path -LiteralPath $IndexHtml)) {
    throw "index.html not found in $ScriptDir. Run this script from the repository root."
}

# 1. App Title
if ([string]::IsNullOrWhiteSpace($Title)) {
    if ($Yes) {
        $Title = $DefaultTitle
    } else {
        $entered = Read-Host "`nApp Title [$DefaultTitle]"
        $Title = if ([string]::IsNullOrWhiteSpace($entered)) { $DefaultTitle } else { $entered.Trim() }
    }
}

# 2. Icon Selection
$IconKind = "svg"
$IconSvg = $BuiltinSvg
$IconPngPath = ""

if (-not [string]::IsNullOrWhiteSpace($IconPath)) {
    $resolvedIcon = (Resolve-Path -LiteralPath $IconPath).Path
    if ($resolvedIcon.ToLowerInvariant().EndsWith(".png")) {
        $IconKind = "png"
        $IconPngPath = $resolvedIcon
    } else {
        $IconKind = "svg"
        $IconSvg = [System.IO.File]::ReadAllText($resolvedIcon)
    }
} elseif (-not $Yes) {
    Write-Host "`nChoose an App Icon:"
    Write-Host "  [1] Built-in Material You warm amber lightbulb SVG (default)"
    Write-Host "  [2] Local .svg or .png file path"
    Write-Host "  [3] Paste raw <svg>...</svg> markup"
    $iconChoice = Read-Host "Icon choice [1]"
    if ($iconChoice -eq "2") {
        $p = (Read-Host "Path to .svg or .png file").Trim().Trim('"').Trim("'")
        $resolvedIcon = (Resolve-Path -LiteralPath $p).Path
        if ($resolvedIcon.ToLowerInvariant().EndsWith(".png")) {
            $IconKind = "png"
            $IconPngPath = $resolvedIcon
        } else {
            $IconKind = "svg"
            $IconSvg = [System.IO.File]::ReadAllText($resolvedIcon)
        }
    } elseif ($iconChoice -eq "3") {
        Write-Host "Paste raw SVG markup below (finish with a line containing </svg> or an empty line):"
        $lines = @()
        while ($true) {
            $line = Read-Host
            if ([string]::IsNullOrWhiteSpace($line) -and $lines.Count -gt 0) { break }
            $lines += $line
            if ($line -match '</svg>') { break }
        }
        $pasted = ($lines -join "`n").Trim()
        if ($pasted -match '<svg') {
            $IconKind = "svg"
            $IconSvg = $pasted
        } else {
            Write-Host "[!] Invalid SVG markup; using built-in icon." -ForegroundColor Yellow
        }
    }
}

# 3. Browser Selection
$SelectedBrowser = $null
if (-not [string]::IsNullOrWhiteSpace($BrowserPath)) {
    $SelectedBrowser = [PSCustomObject]@{ Name = [System.IO.Path]::GetFileNameWithoutExtension($BrowserPath); Exec = $BrowserPath }
} else {
    $browsers = @(Find-ChromiumBrowsers)
    if ($browsers.Count -eq 0) {
        if ($Yes) {
            throw "No Chromium-based browser auto-detected. Provide -BrowserPath."
        }
        $custom = (Read-Host "`nNo Chromium browser auto-detected. Enter full path to browser .exe").Trim().Trim('"')
        $SelectedBrowser = [PSCustomObject]@{ Name = [System.IO.Path]::GetFileNameWithoutExtension($custom); Exec = $custom }
    } elseif ($Yes) {
        $SelectedBrowser = $browsers[0]
    } else {
        Write-Host "`nDetected Chromium-based browsers:"
        for ($i = 0; $i -lt $browsers.Count; $i++) {
            Write-Host "  [$($i + 1)] $($browsers[$i].Name)  ($($browsers[$i].Exec))"
        }
        Write-Host "  [$($browsers.Count + 1)] Enter custom browser .exe path"
        $sel = Read-Host "Select browser [1]"
        $idx = 0
        if ([int]::TryParse($sel, [ref]$idx) -and $idx -ge 1 -and $idx -le $browsers.Count) {
            $SelectedBrowser = $browsers[$idx - 1]
        } elseif ($idx -eq ($browsers.Count + 1)) {
            $custom = (Read-Host "Enter custom browser .exe path").Trim().Trim('"')
            $SelectedBrowser = [PSCustomObject]@{ Name = [System.IO.Path]::GetFileNameWithoutExtension($custom); Exec = $custom }
        } else {
            $SelectedBrowser = $browsers[0]
        }
    }
}

# 4. Compute Paths & Arguments
$Slug = Get-Slug $Title
$DirName = Get-PascalDirName $Title
$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } else { [Environment]::GetFolderPath("UserProfile") }
$LocalApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $UserHome "AppData\Local" }
$RoamingApp = if ($env:APPDATA) { $env:APPDATA } else { Join-Path $UserHome "AppData\Roaming" }
$DesktopDir = [Environment]::GetFolderPath("Desktop")
if ([string]::IsNullOrWhiteSpace($DesktopDir)) { $DesktopDir = Join-Path $UserHome "Desktop" }

$AppDir = Join-Path $LocalApp $DirName
$ProfileDir = Join-Path $AppDir "profile"
$IcoFile = Join-Path $AppDir "$Slug.ico"
$DesktopLnk = Join-Path $DesktopDir "$Title.lnk"
$StartMenuLnk = Join-Path $RoamingApp "Microsoft\Windows\Start Menu\Programs\$Title.lnk"
$TargetUri = Get-FileUri $IndexHtml
$BrowserArgs = "--start-maximized --app=`"$TargetUri`" --disable-web-security --ignore-certificate-errors --user-data-dir=`"$ProfileDir`""

Write-Host "`nConfiguration:"
Write-Host "  Title        : $Title"
Write-Host "  Browser      : $($SelectedBrowser.Name) ($($SelectedBrowser.Exec))"
Write-Host "  App Data Dir : $AppDir"
Write-Host "  Icon (.ico)  : $IcoFile"
Write-Host "  Desktop .lnk : $DesktopLnk"
Write-Host "  Start .lnk   : $StartMenuLnk"
Write-Host "  Arguments    : $BrowserArgs"

if ($DryRun) {
    if (-not $NoModifyHtml) {
        Write-Host "[DRY-RUN] Would update <title> in $IndexHtml -> <title>$Title</title>"
    }
    Write-Host "`nDone! (Dry-run completed; no files or shortcuts were modified.)" -ForegroundColor Green
    exit 0
}

# 5. Update <title> in index.html
if (-not $NoModifyHtml) {
    $rawHtml = [System.IO.File]::ReadAllText($IndexHtml)
    $safeTitle = [System.Net.WebUtility]::HtmlEncode($Title)
    $updatedHtml = [regex]::Replace($rawHtml, '<title>.*?</title>', "<title>$safeTitle</title>", [System.Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [System.Text.RegularExpressions.RegexOptions]::Singleline)
    [System.IO.File]::WriteAllText($IndexHtml, $updatedHtml, [System.Text.UTF8Encoding]::new($false))
    Write-Host "[OK] Updated <title> in $IndexHtml" -ForegroundColor Green
}

# 6. Build .ico in %LOCALAPPDATA%\<DirName>
New-Item -ItemType Directory -Path $AppDir -Force | Out-Null
New-Item -ItemType Directory -Path $ProfileDir -Force | Out-Null

$tmpPng = Join-Path ([System.IO.Path]::GetTempPath()) ("hue_ico_" + [guid]::NewGuid().ToString("N") + ".png")
try {
    $rendered = $false
    if ($IconKind -eq "png") {
        Render-FallbackPng -OutPng $tmpPng -SourcePng $IconPngPath
        $rendered = Test-Path -LiteralPath $tmpPng
    } else {
        [System.IO.File]::WriteAllText((Join-Path $AppDir "$Slug.svg"), $IconSvg, [System.Text.UTF8Encoding]::new($false))
        $rendered = Render-SvgWithHeadlessBrowser -SvgText $IconSvg -BrowserExe $SelectedBrowser.Exec -OutPng $tmpPng
        if (-not $rendered) {
            Write-Host "[i] Headless rasterization unavailable; using System.Drawing fallback."
            Render-FallbackPng -OutPng $tmpPng
            $rendered = Test-Path -LiteralPath $tmpPng
        }
    }
    if ($rendered) {
        $pngBytes = [System.IO.File]::ReadAllBytes($tmpPng)
        $icoBytes = Convert-PngBytesToIcoBytes -PngBytes $pngBytes
        [System.IO.File]::WriteAllBytes($IcoFile, $icoBytes)
        Write-Host "[OK] Generated Windows icon: $IcoFile" -ForegroundColor Green
    }
} finally {
    Remove-Item -LiteralPath $tmpPng -Force -ErrorAction SilentlyContinue
}

# 7. Create Desktop & Start Menu .lnk shortcuts via WScript.Shell COM
$ws = New-Object -ComObject WScript.Shell
foreach ($lnkPath in @($DesktopLnk, $StartMenuLnk)) {
    $parent = Split-Path -Parent $lnkPath
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $sc = $ws.CreateShortcut($lnkPath)
    $sc.TargetPath = $SelectedBrowser.Exec
    $sc.Arguments = $BrowserArgs
    $sc.WorkingDirectory = $ScriptDir
    $sc.Description = "$Title (Philips Hue Bridge v2)"
    if (Test-Path -LiteralPath $IcoFile) {
        $sc.IconLocation = "$IcoFile,0"
    }
    $sc.Save()
    Write-Host "[OK] Created shortcut: $lnkPath" -ForegroundColor Green
}

Write-Host "`nDone! Launch '$Title' from your Desktop or Start Menu." -ForegroundColor Cyan
