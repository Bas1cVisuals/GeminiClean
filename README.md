<p align="center">
  <img src="docs/assets/banner.svg" alt="GeminiClean — Gemini Sparkle Remover &amp; AI Metadata Cleaner" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/Bas1cVisuals/GeminiClean/releases"><img src="https://img.shields.io/github/v/release/Bas1cVisuals/GeminiClean?include_prereleases&style=flat-square&color=7C82F0&label=Early%20Release" alt="Early Release" /></a>
  <a href="https://github.com/Bas1cVisuals/GeminiClean/releases"><img src="https://img.shields.io/github/downloads/Bas1cVisuals/GeminiClean/total?style=flat-square&color=3FC08A&label=Downloads" alt="Downloads" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-F4F5F7?style=flat-square" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Platform-Windows%20x64-5BA8D8?style=flat-square&logo=windows&logoColor=white" alt="Windows" />
  <img src="https://img.shields.io/badge/Privacy-100%25%20Offline-14161B?style=flat-square" alt="100% Offline" />
  <a href="https://www.patreon.com/RiteshBera"><img src="https://img.shields.io/badge/Patreon-Support-FF424D?style=flat-square&logo=patreon&logoColor=white" alt="Patreon" /></a>
</p>

<h3 align="center">100% free, offline, dynamic Gemini sparkle watermark remover &amp; AI metadata cleaner</h3>

<p align="center">
  Auto-detects corner <strong>Gemini / Imagen sparkle logos</strong> across <code>PNG</code>, <code>JPG</code>, <code>WEBP</code>, <code>TIFF</code> &amp; <code>BMP</code> — restores clean pixels using <strong>Reverse Alpha-Blending + Hybrid Inpainting</strong>, and strips <strong>C2PA/JUMBF, XMP, EXIF, IPTC &amp; PNG AI chunks</strong> directly on your PC with zero uploads.
</p>

<p align="center">
  <a href="https://bas1cvisuals.github.io/GeminiClean/"><strong>🌐 Launch In-Browser Web App (Android / iPhone / PC)</strong></a> ·
  <a href="https://github.com/Bas1cVisuals/GeminiClean/releases/tag/v0.1.0-alpha"><strong>⬇ Download Windows Early Release (v0.1.0-alpha)</strong></a> ·
  <a href="https://www.patreon.com/RiteshBera"><strong>Support on Patreon</strong></a> ·
  <a href="https://github.com/sponsors/Bas1cVisuals"><strong>GitHub Sponsors</strong></a>
</p>

---

## Real App Screenshots

<table>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/01-split-compare.png" alt="GeminiClean Interactive Split-Slider Comparison" width="100%" />
      <br /><sub><strong>Interactive Split-Slider Comparator</strong> — Live detection box (<code>99% · bottom-right · 96px · hybrid</code>), dynamic real-time sliders, batch queue &amp; <code>_clean</code> export controls.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/02-metadata-audit.png" alt="GeminiClean AI Metadata Audit" width="100%" />
      <br /><sub><strong>AI Metadata Auditor</strong> — Highlights detected <code>C2PA/JUMBF</code>, <code>XMP</code>, <code>EXIF</code> &amp; <code>PNG</code> AI markers before pixel-only clean export.</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/03-clean-result.png" alt="GeminiClean Cleaned Output" width="100%" />
      <br /><sub><strong>Clean Result</strong> — Sparkle removed seamlessly (<code>50.14 dB</code> synthetic PSNR recovery) and <strong>6 AI tags → 0 AI tags</strong> verified.</sub>
    </td>
  </tr>
</table>

---

## Early Release Downloads (`v0.1.0-alpha`)

| Build | Best For |
| :--- | :--- |
| **[`GeminiClean-Setup-v0.1.0-alpha.exe`](https://github.com/Bas1cVisuals/GeminiClean/releases/tag/v0.1.0-alpha)** | Standard Windows 10/11 installer (Start Menu, optional Desktop shortcut, clean uninstaller) |
| **[`GeminiClean-Portable-v0.1.0-alpha.exe`](https://github.com/Bas1cVisuals/GeminiClean/releases/tag/v0.1.0-alpha)** | Single-file standalone portable executable — run anywhere with zero install |

> Verify every download with **`SHA256SUMS.txt`** on the release page.

---

## How the Dynamic Engine Works

```mermaid
flowchart LR
    A["Any Image\n(PNG / JPG / WEBP / TIFF / BMP)"] --> B["Deep Metadata Scan\n(C2PA / JUMBF / XMP / EXIF / PNG)"]
    A --> C["Multi-Scale Sparkle Detector\n(48px, 96px & resized scales)"]
    C --> D{"Alpha / Mode"}
    D -- "Translucent (Reverse Alpha)" --> E["Exact Math Inversion\n(42+ dB, Zero Blur)"]
    D -- "Auto / Hybrid" --> F["Reverse Alpha + Rim Polish\n(50+ dB Recovery)"]
    D -- "Opaque / Manual Brush" --> G["Telea + Navier-Stokes\nFeathered Inpaint"]
    E --> H["Pixel-Only Atomic Export\n(Optional ICC Color Preserve)"]
    F --> H
    G --> H
    B --> H
    H --> I["Re-Audit Saved File\n→ 0 AI Metadata Tags ✓"]
```

### Verified Automated Benchmark (`tests/verify_engine.py`)
- **1280×960 Gemini 96px sparkle (α=0.45):** Detected at exact coordinates `(1120, 800)`, `sz=96`, `alpha=0.45`, confidence **`99.0%`**
  - `Reverse Alpha`: `20.60 dB` → **`42.18 dB`**
  - `Hybrid`: `20.60 dB` → **`50.14 dB`**
  - `Smart Inpaint`: `20.60 dB` → **`47.17 dB`**
- **800×600 bottom-left 48px sparkle:** Detected at `bottom-left`, `sz=48`, confidence **`99.0%`**
- **AI Metadata stripping:** PNG (`6 AI flags, C2PA + XMP → 0`), JPEG (`5 AI flags, C2PA + XMP → 0`), WEBP conversion (`0 AI flags`)

---

## Key Features

- **Dynamic Real-Time Controls:** Adjust **Engine Mode** (`Auto`, `Reverse Alpha`, `Hybrid`, `Smart Inpaint`), **Corner Search**, **Sensitivity**, **Alpha Strength**, **Mask Edge Padding**, and **Inpaint Radius** with instant live split-slider preview.
- **Manual Brush Mask + Zoom:** Toggle **Brush Mask** to erase any non-standard logo or text anywhere on the image; scroll-wheel or click **`2×`** to inspect edges up close.
- **Deep AI Metadata Cleaner:** Detects and strips `C2PA / JUMBF` (`caBX`, `jumb`, `APP11`), `XMP` (`DigitalSourceType`, `trainedAlgorithmicMedia`, Google AI tags), `EXIF`, `IPTC`, `COM` comments, and PNG text chunks — while optionally preserving the **ICC color profile** so colors never shift.
- **Batch Folder Processing:** Drag & drop multiple images or entire folders, convert formats (`Same`, `PNG`, `JPEG`, `WEBP`), and track per-file `before → after` AI tag counts.
- **100% Private & Offline:** Every pixel is processed locally on your machine. Atomic temp writes and collision-safe `_clean` naming prevent accidental overwrites.

> **Honest Note:** GeminiClean completely removes **visible corner Gemini sparkle logos** and **file-level AI metadata** (`C2PA`, `XMP`, `EXIF`, `PNG` chunks). Invisible pixel-level statistical watermarks (such as Google SynthID) cannot be guaranteed removed without destructive image re-synthesis.

---

## Build from Source

```powershell
git clone https://github.com/Bas1cVisuals/GeminiClean.git
cd GeminiClean
pip install -r requirements.txt

python tests/verify_engine.py   # Run detection, PSNR & metadata audit tests
python main.py                  # Launch studio UI
.\build_exe.bat                 # Build Portable EXE & Inno Setup 6 installer
```

---

## Support GeminiClean

GeminiClean is **100% free, offline, ad-free, and open source**. Back future updates:

- **[♥ Support on Patreon (RiteshBera)](https://www.patreon.com/RiteshBera)**
- **[♥ Sponsor @Bas1cVisuals on GitHub Sponsors](https://github.com/sponsors/Bas1cVisuals)**
- **Star this repo** to help more creators discover it

More free apps by **BAS1C VISUALS**: [OmniGrab](https://omnigrab.bas1cvisuals.online/) · [GPUPress Studio](https://gpupress.bas1cvisuals.online/) · [Bloom Studio](https://bloomstudio.bas1cvisuals.online/) · [All Apps](https://bas1cvisuals.online/apps)

---

## License

Released under the [MIT License](LICENSE). Built by **BAS1C VISUALS** (Ritesh Bera).
