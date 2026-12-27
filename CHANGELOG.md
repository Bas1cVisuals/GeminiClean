# Changelog

## v0.1.0-alpha (Early Release) — 2026-12-27

- **Multi-scale Gemini Sparkle Detector** — Detects classic 4-point concave diamond/star Gemini & Imagen corner watermarks (48px, 96px, and resized scales) across all 4 corners with symmetry & contrast verification.
- **Dual Removal Engine + Hybrid Mode** — Mathematical Reverse Alpha-Blending, Hybrid edge-rim polish (`50.14 dB` verified synthetic recovery), and Telea + Navier-Stokes Smart Inpainting for opaque/colored logos.
- **Deep AI Metadata Cleaner** — Audits and strips `C2PA/JUMBF` (`caBX`, `jumb`, `APP11`), `XMP` (`DigitalSourceType`, `trainedAlgorithmicMedia`), `EXIF`, `IPTC`, `COM` comments, and PNG text chunks (`tEXt`, `iTXt`, `zTXt`), with optional ICC color profile preservation.
- **Dynamic Studio UI** — Interactive Before/After split-slider comparator, zoom (`Fit` / `2×` / scroll wheel), detection box overlay, manual brush mask painter, live debounced sliders, batch folder queue, and atomic clean saves.
- **Windows Builds** — Portable single-file EXE & Inno Setup 6 installer (`SHA256SUMS.txt`).

### Planned (v0.2.0)
- Real-world sample tuning pack for newly styled Gemini / Veo / Imagen stamps.
- Optional HEIC / AVIF input/output support.
- Drag-box crop/erase tool & undo/redo history for manual brush strokes.
