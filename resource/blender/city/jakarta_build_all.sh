#!/bin/zsh
# Bangun ulang semua aset kota Jakarta dari nol, berurutan supaya RAM aman.
set -e
cd "${0:h}"
B=/Applications/Blender.app/Contents/MacOS/Blender
~/.venvs/tools/bin/python jakarta_signs.py
for f in jakarta_kos jakarta_houses jakarta_street jakarta_skyline; do
  $B -b --factory-startup -P $f.py 2>&1 | grep -E "ASSET|Error|Traceback" || true
done
~/.venvs/tools/bin/python jakarta_layout.py
