#!/usr/bin/env python3
"""
Automated Motion-QA Gate (Layer 4)
Detects and rejects:
  Gate 1: Frozen / stalled clips (mean optical-flow magnitude < min_flow)
  Gate 2: Flat 2D Ken Burns slideshows (low residual parallax after global affine/homography fit)
  Gate 3: Severe jitter / frame-drop spikes (excessive flow-magnitude variance)

Outputs structured JSON pass/fail report for Temporal / LangGraph / n8n auto-reroll.
"""
import argparse
import json
import sys
import cv2
import numpy as np


def analyze_clip(video_path: str, sample_stride: int = 2, max_pairs: int = 90) -> dict:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    prev_gray = None
    mean_mags = []
    homography_residuals = []
    frozen_pairs = 0
    idx = 0

    while len(mean_mags) < max_pairs:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % sample_stride != 0:
            idx += 1
            continue

        # Downscale to 320px width for fast, consistent optical-flow units
        h, w = frame.shape[:2]
        scale = 320.0 / max(w, 1)
        small = cv2.resize(frame, (320, max(180, int(h * scale))), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        if prev_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(
                prev_gray, gray, None,
                pyr_scale=0.5, levels=3, winsize=15,
                iterations=3, poly_n=5, poly_sigma=1.2, flags=0
            )
            mag = np.linalg.norm(flow, axis=2)
            mean_mag = float(np.mean(mag))
            mean_mags.append(mean_mag)

            if mean_mag < 0.12:
                frozen_pairs += 1

            # Anti-Ken-Burns Check: Fit global affine transform to flow field.
            # A flat 2D pan/zoom has near-zero residual; true 3D parallax / waves / clouds have high residual.
            fh, fw = flow.shape[:2]
            ys, xs = np.mgrid[0:fh:8, 0:fw:8]
            src_pts = np.stack([xs.ravel(), ys.ravel()], axis=1).astype(np.float32)
            fx = flow[0:fh:8, 0:fw:8, 0].ravel()
            fy = flow[0:fh:8, 0:fw:8, 1].ravel()
            dst_pts = src_pts + np.stack([fx, fy], axis=1).astype(np.float32)

            M, inliers = cv2.estimateAffine2D(src_pts, dst_pts, method=cv2.RANSAC, ransacReprojThreshold=1.5)
            if M is not None:
                pred = (src_pts @ M[:, :2].T) + M[:, 2]
                resid = np.linalg.norm(dst_pts - pred, axis=1)
                homography_residuals.append(float(np.percentile(resid, 85)))
            else:
                homography_residuals.append(0.0)

        prev_gray = gray
        idx += 1

    cap.release()
    n = max(1, len(mean_mags))
    frozen_ratio = frozen_pairs / n
    avg_flow = float(np.mean(mean_mags)) if mean_mags else 0.0
    p85_parallax = float(np.mean(homography_residuals)) if homography_residuals else 0.0
    flow_cv = float(np.std(mean_mags) / (avg_flow + 1e-6)) if mean_mags else 0.0

    reasons = []
    if frozen_ratio > 0.20 or avg_flow < 0.18:
        reasons.append(f"FROZEN_OR_STATIC: frozen_ratio={frozen_ratio:.2f}, avg_flow={avg_flow:.3f}px")
    if p85_parallax < 0.28:
        reasons.append(f"FLAT_KEN_BURNS_DETECTED: affine_residual_p85={p85_parallax:.3f}px (< 0.28px true-3D threshold)")
    if flow_cv > 2.2:
        reasons.append(f"SEVERE_TEMPORAL_JITTER: flow_cv={flow_cv:.2f}")

    return {
        "video": video_path,
        "fps": round(fps, 3),
        "total_frames": total_frames,
        "pairs_analyzed": len(mean_mags),
        "metrics": {
            "avg_flow_px": round(avg_flow, 4),
            "frozen_ratio": round(frozen_ratio, 4),
            "parallax_residual_p85_px": round(p85_parallax, 4),
            "flow_stability_cv": round(flow_cv, 4)
        },
        "status": "PASS" if not reasons else "REJECT",
        "rejection_reasons": reasons
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("video", help="Path to video clip to evaluate")
    args = parser.parse_args()
    result = analyze_clip(args.video)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "PASS" else 2)
