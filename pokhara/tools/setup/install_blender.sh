#!/bin/bash
# Install latest official Blender (Linux x64) alongside existing installs: ~/blender-<ver>/
set -euo pipefail
VER=5.3.1
URL="https://download.blender.org/release/Blender5.3/blender-${VER}-linux-x64.tar.xz"
DEST="$HOME/blender-${VER}"
if [ -x "$DEST/blender" ]; then echo "already installed: $DEST"; "$DEST/blender" --version | head -1; exit 0; fi
mkdir -p "$DEST"
echo "downloading $URL"
curl -fL --retry 3 -o "/tmp/blender-${VER}.tar.xz" "$URL" 2>&1 | tail -2
ls -lh "/tmp/blender-${VER}.tar.xz"
echo "extracting to $DEST"
tar -xJf "/tmp/blender-${VER}.tar.xz" --strip-components=1 -C "$DEST"
rm -f "/tmp/blender-${VER}.tar.xz"
"$DEST/blender" --version | head -3
# convenience symlink on PATH for user shells (~/.local/bin usually on PATH)
mkdir -p "$HOME/.local/bin"
ln -sf "$DEST/blender" "$HOME/.local/bin/blender-$VER"
echo "done: $DEST/blender (and ~/.local/bin/blender-$VER)"
du -sh "$DEST"
