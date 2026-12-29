#!/bin/bash
# Verify chafa flags + ffplay audio device over WSLg.
cd /tmp
echo "== COLORTERM=$COLORTERM TERM=$TERM"
chafa --help 2>&1 | grep -E "^\s+(-s|--size|-c|--colors|--format|--polite|-w|--work|--animate)" | head -10
echo "== ffplay audio device log"
timeout 8 ffplay -hide_banner -loglevel info -nodisp -autoexit t_tone.wav 2>&1 | grep -Ei "sdl|pulse|audio|device|ao:|error" | head -8
echo "== ffempeg waveform"
ffmpeg -hide_banner -loglevel error -y -i t_tone.wav -filter_complex "showwavespic=s=600x120:colors=white" -frames:v 1 t_wave.png && echo wave_ok
echo "== montage"
command -v montage convert magick || true
echo "== ffmpeg tile sheet"
ffmpeg -hide_banner -loglevel error -y -i t_vid.mp4 -vf "fps=8,scale=240:-1,tile=4x2" -frames:v 1 t_sheet.png && echo sheet_ok
echo "== explorer.exe exists: $(command -v explorer.exe)"
echo "== wslg version"
cat /mnt/wslg/versions.txt 2>/dev/null | head -8
