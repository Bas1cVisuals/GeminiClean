# Contributing to AI Meta Chopper

Thanks for helping improve **AI Meta Chopper** (repo: `Bas1cVisuals/GeminiClean`)!

## Local Setup

```powershell
git clone https://github.com/Bas1cVisuals/GeminiClean.git
cd GeminiClean
pip install -r requirements.txt
python tests/verify_engine.py
python main.py
```

## Project Layout

```text
geminiclean/
├── __init__.py       # Version & app metadata
├── metadata.py       # Deep AI metadata scanner & pixel-only cleaner
├── detector.py       # Multi-scale Gemini 4-point sparkle detector
├── remover.py        # Reverse alpha-blending, hybrid polish & Telea/NS inpaint
├── pipeline.py       # Image loading (EXIF transpose, alpha/ICC) & batch pipeline
├── icons.py          # Procedural SVG vector icons
├── theme.py          # Calm obsidian/slate QSS palette
├── canvas.py         # Interactive split-slider comparator & manual brush mask
└── main_window.py    # Dynamic PySide6 studio window & batch worker thread
```

## Guidelines

- Run `python tests/verify_engine.py` before opening a pull request.
- Add test coverage in `tests/verify_engine.py` for any new metadata signature, image format, or detection heuristic.
- Keep the app 100% offline with zero network calls or telemetry.
