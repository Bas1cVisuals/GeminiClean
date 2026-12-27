# Changelog

## v0.2.4-alpha (Sub-Pixel 0.5px Rim Alignment Fix) — 2026-12-27

- **Half-Pixel (`-0.5, 0, +0.5`) Sub-Pixel Mask Alignment (`detector.py` + `engine.js` v10)** — Eliminates the dark-top / bright-bottom 1px diamond ghost caused by half-pixel sparkle offsets (e.g. `KARMA_BHAGYA` true sparkle center at `y = 623.5`).
- Evaluates the **quieter half** of the patch ring so sharp nearby artwork (gold borders, paper edges) never biases sub-pixel alignment.
- Preserves **`BAS1C_BANNER` `meanErr 1.17`**, **`BOOM_WARS_2K` `meanErr 0.12`**, **`FLASHLIGHT`**, **`MANDIR`**, and synthetic `47.05 dB` Python / `56.43 dB` JS.

## v0.2.3-alpha (6/6 Real Gemini Benchmark & 1px Rim Snap) — 2026-12-27

- **1px Rim-Energy Alignment Snap (`detector.py`)** — Fine-tunes detected `(x, y)` in `{-1, 0, +1}` to minimize inverted-patch rim gradient energy without needing any clean reference.
- **Crisp Full-Weight Inversion + Adaptive Rim Polish (`remover.py`)** — Restores full `1.0` mask edge weight (eliminating faint bright hairlines) and applies razor-thin un-dilated `0.04 < m < 0.78` Telea polish on noisy/edge-straddling textures (`FLASHLIGHT`, `KARMA_BHAGYA`, `MANDIR`) while keeping full `3×3` polish on clean smooth backgrounds (`BAS1C_BANNER` **`meanErr 1.17`**, **`max 16`**; `BOOM_WARS_2K` **`meanErr 0.12`**, **`max 3`**).
- **Web JS Parity (`engine.js` v9)** — Added 4-way symmetry scoring, canonical `48px`/`96px` size weighting, and bottom-right tie-break (`KARMA_BHAGYA` `(1232,623) sz=48`, `MANDIR` `(1013,1890)`, `BAS1C_BANNER` `(1648,448) sz=48 conf=0.990`).

## v0.2.2-alpha (Support Popup, LSQ Alpha & Multi-Format Pack) — 2026-12-27

- **Royal-Purple Floating Support Popup Card (Web + Desktop)** — Coffee-cup card matching modern creator utilities with coral **Support on Patreon**, emerald **Donate via UPI (India)** (linking directly to `donate.html` QR page), inline `riteshbera@kotakbank` copy pill, and non-intrusive **"No thanks"** dismiss (once per session after first save or 16s on web).
- **Dynamic LSQ Alpha-Channel Remover (`detector.py` + `remover.py` + `engine.js` v8)** — Added weighted **least-squares alpha regression** over a 2D background-plane fit for gradients/uneven shadows, grain-preserving **breather edge feather**, and expanded multi-scale sweeps (`24–128 px`) for any image resolution.
- **Expanded Image Format Support** — Added native **`AVIF`**, **`JFIF`**, **`ICO`**, **`GIF`** (static frame), and optional **`HEIC/HEIF`** input support (plus **`AVIF`** clean export!) alongside `PNG`, `JPEG`, `WEBP`, `TIFF`, and `BMP`. Web Studio now accepts `SVG` as well.

## v0.2.1-alpha (Dual-Channel Detector & Edge-Safe Removal Fix) — 2026-12-27

- **Fixed false-positive corner lock on busy artwork / paper cutouts** (e.g. dark leaves vs bright cream edges turning neon cyan under reverse alpha-blending).
- **Dual-Channel Detector (`detector.py` + `engine.js` v4)** — Added **Clipped Signed Vector Gradient NCC** (`clip_mag = 45`) alongside high-pass luminance NCC with separate peak pools, a fine 4px sweep for resized images (`24–64 px`), and a **symmetric corner padding prior** (`|pad_x - pad_y| <= 12`). Finds subtle translucent white Gemini sparkles on bright cream/white backgrounds and straddling sharp artwork edges in both Python (`(369,724) sz=28 pad=(58,58)`) and Web JS (`(367,721) sz=32 pad=(56,57)`).
- **Edge-Safe Hybrid Polish (`remover.py` + `engine.js` v4)** — Automatically skips Telea transition-rim smearing when the sparkle straddles a sharp edge (`bg_std > 28`) and scales rim dilation proportionally for small 28–48px marks.
- **Added Interactive UPI Donate Page (`docs/donate.html`)** — Offline QR generator (`qrcode.js`, verified by `cv2.QRCodeDetector`), preset/custom amounts, `riteshbera@kotakbank` direct pay & copy buttons.

## v0.2.0-alpha (AI Meta Chopper Rebrand) — 2026-12-27

- **Full Rebrand to AI Meta Chopper** — New blade-slicing-sparkle + mint check brand icon, refreshed `v0.2.0-alpha` banner, updated desktop window, web app, README, Privacy Policy, portable EXE (`AI-Meta-Chopper-Portable-v0.2.0-alpha.exe`), and installer (`AI-Meta-Chopper-Setup-v0.2.0-alpha.exe`).
- **Prominent, Settings-Adaptive UI (Desktop + Web)**
  - Live **Mode Guide Card** dynamically explains `Auto`, `Reverse Alpha`, `Hybrid`, and `Smart Fill`.
  - Controls adapt automatically: `Alpha Strength` pauses in `Smart Fill`, `Inpaint Radius` pauses in pure `Reverse Alpha`, `JPEG / WEBP Quality` dims/hides on lossless `PNG`, Brush banner/controls appear only when `Brush` is enabled, and a live output preview shows `<name>_chopped.<ext>`.
  - Added prominent **AI Risk Pills** (`C2PA`, `XMP`, `EXIF`, `Chunks`) and live **Sparkle Confidence meter**.
- **Real-World Gemini Calibration (`gemini_alpha_96.png`)** — Exact symmetrized reference map extracted from real `1024×1024` & `2000×2000` Gemini pairs, top-6 suppressed peak search, and white-overlay saturation verification (`0.09` web / `0.16` Python mean error on 2K artwork; `1.47` / `1.12` on 1K).
- **UPI Support Option (India)** — Added configurable `SUPPORT_UPI_ID` / `support.upiId` alongside Patreon and GitHub Sponsors (`upi://pay` deep link + Copy ID button once configured).
- **Next Build Roadmap (`v0.3`)** — Highlighted upcoming **Video & GIF (`MP4`, `WEBM`, `MOV`, `GIF`)** frame-by-frame chopping.

## v0.1.0-alpha (Early Release as GeminiClean) — 2026-12-27

- Multi-scale Gemini Sparkle Detector, Reverse Alpha-Blending + Hybrid + Smart Inpaint engine, Deep AI Metadata Cleaner (`C2PA/JUMBF`, `XMP`, `EXIF`, `IPTC`, `PNG` chunks), interactive split-slider PySide6 studio, 100% client-side Web App, and Windows Portable + Inno Setup 6 builds.
