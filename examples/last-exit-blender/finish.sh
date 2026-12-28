#!/bin/sh
# frames/*.png -> last_exit.mp4 (light grain and vignette, H.264, 24 fps)
ffmpeg -y -loglevel error -framerate 24 -i frames/%04d.png -vf "vignette=PI/5.5,noise=alls=5:allf=t+u,format=yuv420p" -c:v libx264 -preset slow -crf 17 -movflags +faststart "${1:-last_exit.mp4}"
