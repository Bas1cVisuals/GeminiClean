<p align="center">
  <img src="docs/assets/banner.svg" alt="AI Meta Chopper — Gemini Watermark Remover &amp; All-AI Metadata Cleaner" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/Bas1cVisuals/GeminiClean/releases"><img src="https://img.shields.io/github/v/release/Bas1cVisuals/GeminiClean?include_prereleases&style=flat-square&color=7C82F0&label=Early%20Release" alt="Early Release" /></a>
  <a href="https://github.com/Bas1cVisuals/GeminiClean/releases"><img src="https://img.shields.io/github/downloads/Bas1cVisuals/GeminiClean/total?style=flat-square&color=3FC08A&label=Downloads" alt="Downloads" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-F4F5F7?style=flat-square" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Platform-Windows%20x64%20%2B%20Web-5BA8D8?style=flat-square" alt="Windows + Web" />
  <img src="https://img.shields.io/badge/Privacy-100%25%20Offline-14161B?style=flat-square" alt="100% Offline" />
  <a href="https://www.patreon.com/RiteshBera"><img src="https://img.shields.io/badge/Patreon-Support-FF424D?style=flat-square&logo=patreon&logoColor=white" alt="Patreon" /></a>
</p>

<h3 align="center">AI Meta Chopper — 100% free, offline Gemini sparkle remover &amp; deep AI metadata / EXIF / C2PA cleaner</h3>

<p align="center">
  Formerly <em>GeminiClean</em>. Calibrated on <strong>real Google Gemini image pairs</strong> (<strong>0.09 mean pixel error</strong> on 2K artwork), featuring a <strong>prominent, settings-adaptive studio UI</strong>, live AI risk pills, sparkle confidence meter, manual brush eraser, batch cleaning, and deep <strong>C2PA/JUMBF, XMP, EXIF, IPTC &amp; PNG AI chunk stripping</strong>.
</p>

<p align="center">
  <a href="https://bas1cvisuals.github.io/GeminiClean/"><strong>🌐 Launch Web Chopper (Android / iPhone / PC)</strong></a> ·
  <a href="https://github.com/Bas1cVisuals/GeminiClean/releases/tag/v0.2.0-alpha"><strong>⬇ Download v0.2.0-alpha (Windows)</strong></a> ·
  <a href="https://www.patreon.com/RiteshBera"><strong>Support on Patreon</strong></a> ·
  <a href="https://github.com/sponsors/Bas1cVisuals"><strong>GitHub Sponsors</strong></a>
</p>

---

## Real App Screenshots (`v0.2.0-alpha`)

<table>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/01-split-compare.png" alt="AI Meta Chopper Adaptive Split-Slider Studio" width="100%" />
      <br /><sub><strong>Adaptive Split-Slider Studio</strong> — Live AI risk pills (<code>C2PA</code>, <code>XMP</code>, <code>EXIF</code>, <code>Chunks</code>), sparkle confidence meter, dynamic mode explanation card &amp; adaptive sliders.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/02-metadata-audit.png" alt="AI Meta Chopper Metadata Audit" width="100%" />
      <br /><sub><strong>AI Metadata Auditor</strong> — Highlights detected <code>C2PA/JUMBF</code>, <code>XMP</code>, <code>EXIF</code> &amp; <code>PNG</code> AI markers before pixel-only clean export.</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/03-clean-result.png" alt="AI Meta Chopper Cleaned Output" width="100%" />
      <br /><sub><strong>Chopped Output</strong> — Spotless sparkle removal &amp; <strong>6 AI tags → 0 AI tags</strong> verified.</sub>
    </td>
  </tr>
</table>

---

## Downloads (`v0.2.0-alpha` — Early Release)

| Build | Best For |
| :--- | :--- |
| **[`AI-Meta-Chopper-Setup-v0.2.0-alpha.exe`](https://github.com/Bas1cVisuals/GeminiClean/releases/tag/v0.2.0-alpha)** | Standard Windows 10/11 installer (Start Menu, optional Desktop shortcut, clean uninstaller) |
| **[`AI-Meta-Chopper-Portable-v0.2.0-alpha.exe`](https://github.com/Bas1cVisuals/GeminiClean/releases/tag/v0.2.0-alpha)** | Single-file standalone portable executable — run anywhere with zero install |
| **[In-Browser Web Chopper](https://bas1cvisuals.github.io/GeminiClean/)** | 100% client-side on Android, iPhone, Windows &amp; Mac — zero uploads |

> Verify every download with **`SHA256SUMS.txt`** on the release page. Previous `v0.1.0-alpha` (`GeminiClean`) builds remain available in [Releases](https://github.com/Bas1cVisuals/GeminiClean/releases).

---

## Verified Real-World Gemini Calibration

Measured against **real Google Gemini image pairs** (with and without corner sparkle) using the exact symmetrized alpha reference map (`assets/gemini_alpha_96.png`):

| Test Image | Size | Sparkle | Confidence | Python Mean Err | Web JS Mean Err |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BOOM (1K wallpaper)** | `1024×1024` | `48px @ (880, 880)` | `99.0%` | **`1.12`** (max `18`) | **`1.47`** (max `19`) |
| **BOOM WARS (2K artwork)** | `2000×2000` | `96px @ (1843, 1843)` | `99.0%` | **`0.16`** (max `4`) | **`0.09`** (max `4`) |
| **Synthetic 1280×960 gradient** | `1280×960` | `96px @ bottom-right` | `99.0%` | `PSNR 16.67 → 46.62 dB` | — |

- **AI Metadata Stripping:** PNG (`6 AI flags → 0`), JPEG (`5 AI flags → 0`), WEBP (`0 AI flags`).

---

## Adaptive Studio UI & Key Features

- **Settings-Adaptive Controls:**
  - Live **Mode Guide Card** updates instantly as you switch between `Auto`, `Reverse Alpha`, `Hybrid`, and `Smart Fill`.
  - Unused sliders automatically dim/hide (`Alpha Strength` pauses in `Smart Fill`, `Inpaint Radius` pauses in pure `Reverse Alpha`, `JPEG / WEBP Quality` pauses/hides for lossless `PNG`).
  - Live **output filename preview** (`<name>_chopped.<ext>`) + brush cue banner when `Brush Mask` is toggled.
- **Prominent AI Risk Strip:** Instant visual pills for **`C2PA`**, **`XMP`**, **`EXIF`**, and **`PNG/Other Chunks`** plus a live **Sparkle Confidence meter**.
- **Top-6 Suppressed Peak Detector + White-Overlay Check:** Avoids single-pixel dust false positives and colorful-background distortion.
- **Deep AI Metadata Chopping:** Strips `C2PA / JUMBF` (`caBX`, `jumb`, `APP11`), `XMP` (`DigitalSourceType`, `trainedAlgorithmicMedia`), `EXIF`, `IPTC`, `COM` comments, and PNG text chunks while optionally keeping your **ICC color profile**.
- **100% Private & Offline:** Zero uploads, atomic temp writes, collision-safe `_chopped` naming.

> **Honest Note:** AI Meta Chopper completely removes **visible corner Gemini sparkle logos** and **file-level AI metadata** (`C2PA`, `JUMBF`, `XMP`, `EXIF`, `IPTC`, `PNG` chunks). Invisible pixel-level statistical watermarks (such as Google SynthID) cannot be guaranteed removed without re-synthesizing the image.

---

## Next Build Roadmap (`v0.3`)

- **Video & GIF AI Meta Chopper** — Frame-by-frame watermark & container metadata chopping for **`MP4`**, **`WEBM`**, **`MOV`**, and animated **`GIF`**.
- Expanded preset tuning for newer Gemini / Veo / Imagen stamps & undo/redo brush history.

---

## Build from Source

```powershell
git clone https://github.com/Bas1cVisuals/GeminiClean.git
cd GeminiClean
pip install -r requirements.txt

python tests/verify_engine.py   # Run detection, PSNR & metadata audit tests
python main.py                  # Launch AI Meta Chopper desktop studio
.\build_exe.bat                 # Build Portable EXE & Inno Setup 6 installer
```

---

## Support AI Meta Chopper

AI Meta Chopper is **100% free, offline, and open source**. Back the upcoming **Video & GIF (`v0.3`)** build:

- **[♥ Support on Patreon (RiteshBera)](https://www.patreon.com/RiteshBera)**
- **[♥ Sponsor @Bas1cVisuals on GitHub Sponsors](https://github.com/sponsors/Bas1cVisuals)**
- **UPI (India):** Configure your real UPI ID in `geminiclean/__init__.py` (`SUPPORT_UPI_ID`) and `docs/assets/ads-config.js` (`support.upiId`) to enable one-click GPay / PhonePe / Paytm buttons.
- **Star this repo** to help more creators discover it!

More free apps by **BAS1C VISUALS**: [OmniGrab](https://omnigrab.bas1cvisuals.online/) · [GPUPress Studio](https://gpupress.bas1cvisuals.online/) · [Bloom Studio](https://bloomstudio.bas1cvisuals.online/) · [All Apps](https://bas1cvisuals.online/apps)

---

## License

Released under the [MIT License](LICENSE). Built by **BAS1C VISUALS** (Ritesh Bera).
