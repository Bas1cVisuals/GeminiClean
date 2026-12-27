# Security & Privacy Policy

**AI Meta Chopper** (formerly GeminiClean) processes **100% of images locally on your computer or browser** — zero uploads, zero accounts, zero analytics, and zero background network calls.

## Built-In Safety Guarantees

- **Pixel-only clean export:** Saved files are reconstructed from raw pixel buffers (`Image.frombytes`), guaranteeing that `C2PA/JUMBF` (`caBX`, `jumb`, `APP11`), `XMP`, `EXIF`, `IPTC`, `COM` comments, and PNG text chunks (`tEXt`, `iTXt`, `zTXt`) cannot leak into outputs.
- **Atomic temp writes:** Every saved file writes to `.<name>.geminiclean.tmp` in the target folder and atomically replaces the destination only after encoding completes.
- **Collision-safe naming:** Existing files receive numbered suffixes (`_1`, `_2`, …) instead of being silently overwritten.
- **Honest scope:** Visible corner Gemini sparkle logos and file-level AI metadata are completely removed. Invisible pixel-level statistical watermarks (such as SynthID) cannot be guaranteed removed without destructive image re-synthesis.

## Reporting a Security Issue

Please report vulnerabilities privately via [GitHub Security Advisories](https://github.com/Bas1cVisuals/GeminiClean/security/advisories/new).
