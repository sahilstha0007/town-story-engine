#!/bin/bash
# Test chafa inline + ffplay audio/video via WSLg; inspect nvim snacks config + tmux conf layout.
cd /tmp
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=440:duration=1" t_tone.wav
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "testsrc=size=320x180:rate=10:duration=1" -f lavfi -i "sine=frequency=330:duration=1" -shortest -pix_fmt yuv420p t_vid.mp4
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "testsrc=size=640x360:duration=0.1" -frames:v 1 t_img.png

echo "== chafa image (symbols mode)"
chafa --format symbols -s 40x12 t_img.png 2>&1 | head -6
echo "rc=$?"

echo "== ffplay audio (WSLg pulse)"
timeout 8 ffplay -hide_banner -nodisp -autoexit t_tone.wav 2>&1 | grep -Ei "pulse|audio|error|cannot|failed" | head -5
echo "rc=$?"

echo "== ffplay image window via WSLg"
timeout 4 ffplay -hide_banner -autoexit -t 1 -window_title peek_test t_img.png 2>&1 | grep -Ei "display|wayland|x11|error|cannot|failed|SDL" | head -6
echo "rc=$?"

echo "== nvim config layout"
ls -la ~/.config/nvim ~/.config/nvim/lua/plugins/ui 2>/dev/null | head -25
echo "== snacks.lua"
sed -n '1,60p' ~/.config/nvim/lua/plugins/editor/snacks.lua 2>/dev/null
echo "== tmux conf layout"
ls -la ~/.config/tmux ~/.config/tmux/conf.d 2>/dev/null | head -20
echo "== peek name"
command -v peek || echo "peek free"
