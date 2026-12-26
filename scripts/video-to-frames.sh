#!/bin/sh
# Convierte el video de portada en cuadros WebP para el scroll.
# Uso: sh scripts/video-to-frames.sh ruta/al/video.mp4   (video horizontal 16:9)
# Genera dos juegos:
#   public/hero/pc   todos los cuadros, 1280 x 720
#   public/hero/cel  uno de cada dos, recortados al centro, 480 x 720
# Al terminar, copia los totales que imprime a WIDE y TALL en app/components/scroll-video.tsx.
# Opcional: GRADE="filtros ffmpeg" se aplica después de scale.
set -e
VIDEO="$1"
[ -f "$VIDEO" ] || { echo "No existe el video: $VIDEO" >&2; exit 1; }

BASE="scale=1280:720:flags=lanczos"
[ -n "$GRADE" ] && BASE="$BASE,$GRADE"

rm -rf public/hero/pc public/hero/cel
mkdir -p public/hero/pc public/hero/cel
ffmpeg -loglevel error -i "$VIDEO" -vf "$BASE" -c:v libwebp -quality 70 -compression_level 6 "public/hero/pc/%04d.webp"
ffmpeg -loglevel error -i "$VIDEO" -vf "$BASE,select='not(mod(n,2))',crop=480:720" -vsync vfr -c:v libwebp -quality 70 -compression_level 6 "public/hero/cel/%04d.webp"
echo "pc: $(ls public/hero/pc | wc -l) cuadros, cel: $(ls public/hero/cel | wc -l) cuadros"
