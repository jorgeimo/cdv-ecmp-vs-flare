#!/bin/bash
# Genera la presentación.  ./generar.sh           -> versión final (1080p, HTML y PPTX)
#                          ./generar.sh borrador  -> rápida, baja resolución, solo HTML
# Los archivos intermedios van a ~/.cache/ecmp-manim para no llenar Dropbox.
set -e
cd "$(dirname "$0")"
V="${ECMP_VENV:-$HOME/.venvs/ecmp-manim}/bin"
C="$HOME/.cache/ecmp-manim"
if [ "$1" = "borrador" ]; then Q="--quality=l"; C="$C/borrador"; else Q="--quality=h"; C="$C/final"; fi
mkdir -p "$C"
PY="$PWD/ecmp.py"; DEST="$PWD"
cd "$C"
"$V/manim-slides" render "$Q" --flush_cache --media_dir "$C/media" --progress_bar none -v WARNING "$PY" ECMP
if [ "$1" = "borrador" ]; then DEST="$C"; fi
"$V/manim-slides" convert ECMP "$DEST/ECMP.html" --one-file --offline -cslide_number=true -ccontrols=false -cbackground_color="#FBFAF7" 
# Silencia los videos: si no, el navegador muestra un botón "Unmute video" encima
sed -i.bak 's/data-background-video=/data-background-video-muted data-background-video=/' "$DEST/ECMP.html" && rm "$DEST/ECMP.html.bak"
[ "$1" = "borrador" ] || "$V/manim-slides" convert ECMP "$DEST/ECMP.pptx" --to=pptx
echo "Listo: $DEST"
