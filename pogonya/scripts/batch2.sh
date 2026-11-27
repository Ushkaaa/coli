#!/bin/bash
# remaining frames of the full 30 s render (resumable: finished frames are skipped), then the final mp4
PY="/tmp/claude-0/-home-user-coli/6f5b5dc3-fa47-5d8a-9ce5-773373504ce6/scratchpad/bl/bin/python"; SC=/home/user/coli/pogonya/scripts; O=/home/user/coli/pogonya/out
cd "/tmp/claude-0/-home-user-coli/6f5b5dc3-fa47-5d8a-9ce5-773373504ce6/scratchpad/work"
timeout ${1:-6600} $PY $SC/render.py $O/pogonya.blend main $O/frames_main 0-719 100 6 PNG 2>&1 | grep -E "Error|Traceback" | head -5
N=$(ls $O/frames_main | wc -l); echo "frames done: $N / 720"
if [ "$N" -ge 720 ]; then
  ffmpeg -y -loglevel error -framerate 24 -start_number 0 -i $O/frames_main/main_%04d.png -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -an $O/render_main.mp4 && echo MAIN MP4 DONE
fi
