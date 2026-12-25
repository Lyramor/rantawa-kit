#!/bin/sh
# Bangun ulang seluruh kampung berurutan (satu Blender sekali jalan, RAM terbatas).
set -e
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
for s in kampung_terrain kampung_plants kampung_house_jaya kampung_buildings kampung_props kampung_layout; do
  "$B" -b --factory-startup --python-exit-code 1 -P "$s.py"
done
