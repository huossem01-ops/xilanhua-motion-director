#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
echo "Output directory: $out"
python3 xilanhua-motion-director/scripts/timeline.py examples/pulse.json --wav "$out/cues.wav" > "$out/plan.json"
python3 xilanhua-motion-director/scripts/director.py check "$out/plan.json"
node xilanhua-motion-director/scripts/render.mjs "$out/plan.json" examples/pulse.mjs "$out/pulse.mp4" "$out/cues.wav"
python3 xilanhua-motion-director/scripts/director.py review "$out/plan.json" "$out/pulse.mp4" "$out/review" > "$out/report.json"
echo "Video: $out/pulse.mp4"
