#!/usr/bin/env bash
# 10-Bit 4K/60fps Cinema Finishing & -14 LUFS EBU R128 Audio Master (FFmpeg 9.1+)
# Usage:
#   ./scripts/master_4k_pipeline.sh input_video.mov narration.wav foley.wav output_4k60_10bit.mp4 [optional.cube]
set -euo pipefail

VIDEO_IN="${1:?Provide input video}"
VO_IN="${2:?Provide narration WAV}"
FOLEY_IN="${3:?Provide ambient foley WAV}"
OUT_MP4="${4:?Provide output 4K MP4 path}"
LUT_CUBE="${5:-}"

VF_CHAIN="scale=3840:2160:flags=lanczos,fps=60,setsar=1"
if [[ -n "$LUT_CUBE" && -f "$LUT_CUBE" ]]; then
  VF_CHAIN="${VF_CHAIN},lut3d=file='${LUT_CUBE}':interp=tetrahedral"
fi
# Subtle fine film grain dither prevents 4K sky/ocean gradient banding on YouTube re-encode
VF_CHAIN="${VF_CHAIN},noise=alls=2:allf=t+u"

ffmpeg -y \
  -i "$VIDEO_IN" \
  -i "$VO_IN" \
  -i "$FOLEY_IN" \
  -vf "$VF_CHAIN" \
  -filter_complex "\
[1:a]aresample=48000,volume=1.10[vo];\
[2:a]aresample=48000,volume=0.22[fx];\
[vo][fx]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]" \
  -map 0:v:0 -map "[aout]" \
  -c:v libx265 -preset slow -crf 17 \
  -pix_fmt yuv420p10le -tag:v hvc1 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -video_track_timescale 60000 \
  -c:a aac -ar 48000 -b:a 256k \
  -movflags +faststart \
  "$OUT_MP4"

echo "Mastered 10-bit 4K/60fps cinema deliverable: $OUT_MP4"
