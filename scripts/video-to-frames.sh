#!/bin/sh
# Convierte el video de portada (Higgsfield) en cuadros para el scroll.
# Uso: sh scripts/video-to-frames.sh ruta/al/video.mp4 [fps] [ancho]
# Por defecto conserva todos los cuadros y el ancho original (nunca agranda).
# Usa WebP si ffmpeg trae libwebp; si no, JPEG de alta calidad.
# Opcional: GRADE="filtros ffmpeg" se agrega al final de la cadena -vf (después de scale),
# p. ej. GRADE="eq=brightness=0.04:contrast=1.12:saturation=1.08:gamma=1.12,unsharp=5:5:0.6"
set -e
VIDEO="$1"
FPS="$2"
WIDTH="$3"
OUT="public/hero/frames"

[ -f "$VIDEO" ] || { echo "No existe el video: $VIDEO" >&2; exit 1; }

SRC_W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$VIDEO")
if [ -z "$WIDTH" ] || [ "$WIDTH" -gt "$SRC_W" ]; then WIDTH="$SRC_W"; fi

FILTER="scale=$WIDTH:-2:flags=lanczos"
[ -n "$FPS" ] && FILTER="fps=$FPS,$FILTER"
[ -n "$GRADE" ] && FILTER="$FILTER,$GRADE"

if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libwebp; then
  EXT="webp"
  CODEC="-c:v libwebp -quality 82 -compression_level 6"
else
  EXT="jpg"
  CODEC="-q:v 2"
fi

rm -rf "$OUT" && mkdir -p "$OUT"
# shellcheck disable=SC2086
ffmpeg -loglevel error -i "$VIDEO" -vf "$FILTER" $CODEC "$OUT/%04d.$EXT"

COUNT=$(ls "$OUT" | wc -l | tr -d ' ')
HEIGHT=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$OUT/0001.$EXT")
printf '{ "frames": %s, "width": %s, "height": %s, "ext": "%s" }\n' "$COUNT" "$WIDTH" "$HEIGHT" "$EXT" > public/hero/manifest.json
echo "Listo: $COUNT cuadros .$EXT en $OUT"
