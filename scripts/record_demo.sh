#!/bin/bash
# Demo recording script for Feature Factory Demo
# Uses asciinema for terminal recording (lightweight, no X11 needed)
# For full screen recording on Android, use a screen recorder app (AZ Recorder, etc.)

set -euo pipefail

DEMO_DIR="/data/data/com.termux/files/home/demo-feature-factory"
OUTPUT_DIR="/data/data/com.termux/files/home/demo-recordings"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
OUTPUT_FILE="${OUTPUT_DIR}/feature_factory_demo_${TIMESTAMP}.cast"

mkdir -p "$OUTPUT_DIR"

echo "🎬 Feature Factory Demo Recording (asciinema)"
echo "=============================================="
echo "Output: $OUTPUT_FILE"
echo ""
echo "📋 This records terminal session as text (replayable with asciinema)"
echo "   For video recording, use Android screen recorder app instead."
echo ""

# Check if asciinema is available
if ! command -v asciinema &> /dev/null; then
    echo "📦 Installing asciinema..."
    pip install asciinema
fi

cd "$DEMO_DIR"

echo "🚀 Starting asciinema recording..."
echo "   Type 'exit' or press Ctrl+D to stop recording"
echo ""

# Record terminal session
asciinema rec "$OUTPUT_FILE" --overwrite

echo ""
echo "✅ Recording saved to: $OUTPUT_FILE"
echo ""
echo "📋 Next steps:"
echo "   1. Replay: asciinema play \"$OUTPUT_FILE\""
echo "   2. Upload to asciinema.org: asciinema upload \"$OUTPUT_FILE\""
echo "   3. For video: use Android screen recorder app while running demo"
echo "   4. Convert to video: asciinema2gif or SVG export for web embedding"