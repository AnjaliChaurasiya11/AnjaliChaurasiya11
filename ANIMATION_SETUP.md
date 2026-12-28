# Personalized animated profile

## Install

1. Extract the archive into the root of your existing GitHub profile repository, `AnjaliChaurasiya11/AnjaliChaurasiya11`, keeping any unrelated repository files.
2. Commit and push the complete directory, including hidden `.github/workflows/`. The About-section GIF is already rendered; no build or extra installation is needed to display it.
3. Open **Actions → Refresh contribution space expedition → Run workflow** on the default branch to enable the daily contribution-card refresh. See `CONTRIBUTION_SETUP.md` for details.

## Included animations

- `assets/space/anjali-space-lab.gif` — your original cozy cyber AI lab banner framed in matching orbital artwork. The original stays in `assets/anjali-ai-lab.gif`.
- `assets/anjali-about-card.gif` — a looping eight-second animation using the existing personalized chibi artwork, independent wrist movement, blinking, small side steps, gentle body sway and a stationary biography.
- `assets/contribution-expedition.svg` — the script-free space-station expedition, refreshed automatically by the included GitHub Actions workflow.

## Re-render the personal chibi GIF (optional)

Install Python 3, Inkscape and FFmpeg on your computer. From the repository root, run:

```sh
python scripts/animate_chibi.py
```

The generator uses the space-themed About background (`assets/space/about-base.png`) and the transparent chibi artwork in `assets/`. It creates 128 SVG animation frames and encodes a looping GIF. The source artwork is not changed.

The animation is a passive visual, not a draggable or keyboard-controlled character. GitHub README pages do not execute custom interactive JavaScript.
