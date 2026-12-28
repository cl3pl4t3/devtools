#!/bin/sh
# frames/*.png -> last_exit.mp4 (light grain and vignette, H.264, 24 fps, tagged BT.709)
ffmpeg -y -loglevel error -framerate 24 -i frames/%04d.png \
  -vf "format=rgb24,vignette=PI/11,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,noise=c0s=4:c0f=t+u" \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
  -c:v libx264 -preset slow -crf 17 -movflags +faststart "${1:-last_exit.mp4}"
