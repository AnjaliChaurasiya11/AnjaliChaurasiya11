#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ffmpeg -v error -y -loop 1 -framerate 10 -i assets/space/banner-frame.png \
  -ignore_loop 1 -i assets/anjali-ai-lab.gif \
  -filter_complex_threads 2 \
  -filter_complex '[0:v][1:v]overlay=160:17:shortest=1,split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle' \
  -t 10 -r 10 -loop 0 assets/space/anjali-space-lab.gif
