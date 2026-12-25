#!/bin/zsh
# Render, suara, dan lembar kontak dalam satu perintah.
#   ./kit build <episode> <keluaran.mp4> [lembar-kontak.jpg]
# SIZE=540x960 untuk draf cepat.
set -e
EP=${1:a}; LEMO=${LEMO:-$HOME/lemo-opuscar}; PY=$LEMO/.venv/bin/python; TOOLS=${0:a:h}; TMP=$EP/out/work; mkdir -p $TMP ${2:a:h}; OUT=${2:a}; SHEET=${3:+${3:a}}
print -l $EP/voice/*.f32(N) | grep -q . || $PY $TOOLS/prep.py $EP >/dev/null
cd $LEMO
node core/render/video.mjs $EP --fps 24 --workers ${WORKERS:-2} --size ${SIZE:-1080x1920} --out $TMP/video.mp4
node $TOOLS/cuts.mjs $EP $TMP
$PY $EP/audio.py $TMP/mix.json $TMP/mix.wav
# Renderer menulis JPEG rentang penuh; dipindah ke bt709 biasa supaya warnanya sama di semua pemutar.
ffmpeg -hide_banner -loglevel error -y -i $TMP/video.mp4 -i $TMP/mix.wav \
  -vf "scale=in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 192k -af volume=1.5dB,alimiter=limit=0.7:attack=3:release=80:level=0 -ar 48000 -shortest -movflags +faststart $OUT
[[ -n $SHEET ]] && $PY $(find $LEMO/core -name sheet.py | head -1) $SHEET $TMP/cut_*.jpg --cols 8 --w 300
echo "selesai: $OUT"
