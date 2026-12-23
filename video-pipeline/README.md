# Earning Online KE — cloud video build

This repository folder contains the reproducible video pipeline for the 16-slide online-work explainer.

## What it creates

- A 1920×1080 MP4 with real browser screenshots of the listed official platform pages.
- Australian English male neural narration (`en-AU-WilliamNeural`) with fallback voices if that voice is unavailable.
- Slide captions/summary text burned into the video.
- `video.srt` subtitle file, `thumbnail.jpg`, and a source/asset manifest.

## Build

GitHub Actions installs FFmpeg, Playwright Chromium and Python dependencies, then runs `python build.py`. The result is uploaded as a workflow artifact named `earning-online-ke-video`.

To create the next episode, update `video.json` and push the change to `main`, or run the workflow manually from the Actions tab. Never add API keys or account passwords to this repository.

## Notes

TTS uses the `edge-tts` client against Microsoft's Edge neural speech service. It is a cloud voice distinct from Canva's Paul voice; the selected voice is Australian male. The official website pages are captured fresh by Playwright during each build. If a site blocks automated browsing, the manifest records the issue and a fallback official page is tried; an unavailable screenshot is not fabricated.

The GitHub Actions artifact is temporary storage. Download the MP4 and thumbnail into your media library after each successful build. For a permanently automated library, connect object storage (for example, Cloudflare R2) later.
