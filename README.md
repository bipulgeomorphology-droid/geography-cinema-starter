# Autonomous Daily Cinematic Geography Pipeline — Mobile-Ready Starter Kit

Run true-motion 3D terrain flyovers, automated optical-flow Motion-QA, and 10-bit 4K mastering **directly from Chrome on your mobile phone** (via 1-Tap GitHub Actions or auto-configured GitHub Codespaces) or on any local machine.

## 1-Tap Mobile Phone Setup (In Chrome, Zero Terminal Typing Daily)
1. **Upload once:** Create a private repo at `github.com/new` (check **Add a README file**). Switch Chrome to **Desktop site**, upload `geography-cinema-mobile-ready.zip`, open **Codespaces** once, and run:
   ```bash
   unzip -o geography-cinema-mobile-ready.zip && mv geography-cinema-starter/* geography-cinema-starter/.[!.]* . && rm -rf geography-cinema-starter geography-cinema-mobile-ready.zip && git add . && git commit -m "init starter" && git push
   ```
   *(The included `.devcontainer/devcontainer.json` automatically installs FFmpeg, OpenCV, and Playwright Chromium whenever Codespaces boots.)*
2. **Add your Cesium token once:** In your GitHub repo (in Chrome), go to **Settings → Secrets and variables → Actions → New repository secret**, name it `CESIUM_ION_TOKEN`, and paste your token from `cesium.com/ion`.
3. **Render any location on Earth in 1 tap:** Open the **Actions** tab in Chrome on your phone → tap **Render 3D Geography Flyover (1-Tap Mobile)** → tap **Run workflow**, enter any location name & lat/lon (defaults to Cirque de Mafate), and download the finished `geography_flyover.mp4` + `motion_qa_report.json` from the completed run's **Artifacts** section!

## Included Files
- `.github/workflows/render_geography_flyover.yml` — 1-tap mobile cloud renderer & Motion-QA workflow.
- `.devcontainer/devcontainer.json` — Zero-config GitHub Codespaces auto-installer.
- `scene/cesium_flyover.html` + `scripts/capture_cesium_60fps.mjs` — Deterministic CesiumJS 3D terrain flyover with Catmull-Rom 6-DoF banking splines & GPS-anchored 3D callouts.
- `scripts/motion_qa_gate.py` — Automated optical-flow & anti-Ken-Burns homography QA gate.
- `scripts/master_4k_pipeline.sh` — 10-bit `yuv420p10le` H.265 4K/60fps & -14 LUFS audio master.
- `config/mcp_config.json` + `docker-compose.yml` + `.env.example` — Full MCP & n8n orchestration stack.
