# Space dashboard profile

This GitHub-native redesign keeps the original cozy animated lab and personalized chibi, and gives the profile graphics a shared midnight-space palette with stars, nebula gradients, orbital lines and distinct insignias.

## Install

Extract the complete archive into the root of `AnjaliChaurasiya11/AnjaliChaurasiya11` (retain unrelated files). Commit `README.md`, the `assets/` directory, and the included `scripts/` and `.github/workflows/` directories. The project cards with existing repository URLs are clickable. The other two cards remain unlinked until their exact public repositories are known.

The color of GitHub's own page background is controlled by GitHub and the visitor's theme. The custom artwork and cards use the space theme regardless of that setting. GitSkins and streak statistics are external live images and retain their supported dark themes.

## Rebuild the artwork

Python 3, Inkscape, FFmpeg (and ImageMagick for optional GIF optimization) are required.

```sh
python scripts/render_space_cards.py
bash scripts/render_space_banner.sh
python scripts/animate_chibi.py
python scripts/update_contributions.py --input assets/contributions.json
```

The original chibi and cozy lab assets remain included. The contribution snapshot reflects the real calendar used for the existing profile. The spacecraft docks at monthly space stations, showing actual contribution counts and active days, including zero-activity months. The workflow refreshes daily and can also be run manually. See CONTRIBUTION_SETUP.md.

The character and shooter are self-running animations, not keyboard- or mouse-controlled games. GitHub README pages do not support custom JavaScript.

For smaller downloads, optionally optimize the two rendered GIFs with ImageMagick (use a temporary output path before replacing each original):

```sh
magick assets/anjali-about-card.gif -coalesce -background '#080f1b' -alpha remove -alpha off -layers Optimize chibi-optimized.gif
magick assets/space/anjali-space-lab.gif -coalesce -background '#080f1b' -alpha remove -alpha off -layers Optimize lab-optimized.gif
mv chibi-optimized.gif assets/anjali-about-card.gif
mv lab-optimized.gif assets/space/anjali-space-lab.gif
```

## Mission cards (two-column layout)

The latest README uses individually illustrated 640×518 space mission cards, exported at 2× resolution. Regenerate them from the original vector source with `python3 scripts/render_mission_cards.py` (Inkscape required). Seven separate PNG assets are included under `assets/space/mission-*.png`; pairs use 48.5% widths and the last odd project is centered. Existing verified repository links are preserved. The line and bar artwork on the railway analytics card is schematic, not a plot of measured project results.
