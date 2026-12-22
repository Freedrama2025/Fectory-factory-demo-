#!/bin/bash
# Demo recording script using proot-distro ffmpeg
# Records a 10-minute walkthrough of the Feature Factory Demo

set -euo pipefail

DEMO_DIR="/data/data/com.termux/files/home/demo-feature-factory"
OUTPUT_DIR="/data/data/com.termux/files/home/demo-recordings"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
OUTPUT_FILE="${OUTPUT_DIR}/feature_factory_demo_${TIMESTAMP}.mp4"

mkdir -p "$OUTPUT_DIR"

echo "🎬 Feature Factory Demo Recording"
echo "=================================="
echo "Output: $OUTPUT_FILE"
echo ""

# Check if proot-distro debian is available
if ! command -v proot-distro &> /dev/null; then
    echo "❌ proot-distro not found. Install with: pkg install proot-distro"
    exit 1
fi

# Check if ffmpeg is available in debian
if ! proot-distro login debian -- which ffmpeg &> /dev/null; then
    echo "📦 Installing ffmpeg in proot-distro debian..."
    proot-distro login debian -- apt-get update && apt-get install -y ffmpeg
fi

cd "$DEMO_DIR"

echo "🚀 Starting demo recording..."
echo "   Press Ctrl+C to stop recording early"
echo ""

# Record screen using ffmpeg via proot-distro
# Note: This records the terminal - for actual screen recording on Android,
# you may need to use scrcpy or a screen recording app
proot-distro login debian -- ffmpeg \
    -f x11grab \
    -r 30 \
    -s 1920x1080 \
    -i :0 \
    -c:v libx264 \
    -preset fast \
    -crf 23 \
    -pix_fmt yuv420p \
    "$OUTPUT_FILE" 2>&1 | tail -20

echo ""
echo "✅ Recording saved to: $OUTPUT_FILE"
echo ""
echo "📋 Next steps:"
echo "   1. Review the recording: mpv \"$OUTPUT_FILE\""
echo "   2. Trim if needed: ffmpeg -i \"$OUTPUT_FILE\" -ss 00:00:10 -t 00:10:00 -c copy \"${OUTPUT_FILE%.mp4}_trimmed.mp4\""
echo "   3. Upload to your preferred platform"