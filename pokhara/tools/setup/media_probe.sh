#!/bin/bash
# Probe what media-in-terminal tooling exists in WSL + WSLg/DISPLAY/Pulse.
echo "TERM=$TERM  WT_SESSION=${WT_SESSION:-no}  TMUX=$TMUX"
echo "DISPLAY=$DISPLAY WAYLAND=$WAYLAND_DISPLAY PULSE=$PULSE_SERVER"
echo "XDG_SESSION_TYPE=$XDG_SESSION_TYPE  WSL_DISTRO=$WSL_DISTRO_NAME"
ls -la /mnt/wslg 2>/dev/null | head -12
echo "--- binaries"
for b in chafa viu img2sixel sixel mpv ffplay ffmpeg ffprobe wslview xdg-open explorer.exe powershell.exe timg viu catimg ueberzug feh eog imv loupe totem vlc kitty wezterm; do
  printf "%-14s %s\n" "$b" "$(command -v "$b" || echo MISSING)"
done
echo "--- apt candidates"
for p in chafa mpv libsixel-bin timg ffmpeg imagemagick wslu; do
  printf "%-14s installed=%s\n" "$p" "$(dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -c 'install ok')"
done
echo "--- sudo"
sudo -n true 2>&1 && echo "passwordless sudo YES" || echo "passwordless sudo NO"
echo "--- tmux config"
tmux show-options -g 2>/dev/null | grep -E "default-terminal|terminal-features|allow-passthrough" | head -5
echo "--- nvim media plugins"
grep -rn "image.nvim\|snacks.image\|snacks.nvim\|render-markdown\|mpv" ~/.config/nvim/lua 2>/dev/null | head -8
ls ~/.config/nvim 2>/dev/null | head
echo "--- dotfiles symlinks in ~/.local/bin"
ls -la ~/.local/bin | grep -- "->" | head -8
