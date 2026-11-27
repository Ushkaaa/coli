#!/bin/bash
# 5-second test (frames 0-119) in final quality, then the full clay pass
PY="/tmp/claude-0/-home-user-coli/6f5b5dc3-fa47-5d8a-9ce5-773373504ce6/scratchpad/bl/bin/python"; SC=/home/user/coli/pogonya/scripts; O=/home/user/coli/pogonya/out
cd "/tmp/claude-0/-home-user-coli/6f5b5dc3-fa47-5d8a-9ce5-773373504ce6/scratchpad/work"
$PY $SC/render.py $O/pogonya.blend main $O/frames_main 0-119 100 6 PNG 2>&1 | grep -E "FRAME|Error|Traceback" > $O/log_main.txt
ffmpeg -y -loglevel error -framerate 24 -start_number 0 -i $O/frames_main/main_%04d.png -frames:v 120 -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -an $O/render_test_5s.mp4
$PY $SC/render.py $O/pogonya.blend clay $O/frames_clay 0-719 100 1 JPEG 2>&1 | grep -E "FRAME|Error|Traceback" > $O/log_clay.txt
ffmpeg -y -loglevel error -framerate 24 -start_number 0 -i $O/frames_clay/clay_%04d.jpg -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -an $O/render_clay.mp4
echo BATCH1 DONE; ls -la $O/*.mp4
