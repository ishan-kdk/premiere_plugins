# EDITOR AI 2.0 — Premiere Pro 27.x / Windows 11
A source-code developer preview: automated prompt-based rough cuts with a local processing engine, optional cloud metadata planner, and approval-gated Adobe export. Python backend and end-to-end simulated export tested in this build environment. Premiere/Windows runtime has NOT been tested; see docs/TESTING.md.

## Start here
1. Extract this ZIP to a short, writable folder, e.g. C:\EDITOR-AI.
2. Install Premiere Pro 27.x and UXP Developer Tool via Adobe Creative Cloud. Enable Developer Mode in Premiere's Plugins settings, then restart Premiere.
3. Install Python 3.11 or 3.12 (with py launcher) and FFmpeg (including ffprobe). Add FFmpeg's bin folder to Windows PATH. Open a fresh PowerShell and verify:
   ```powershell
   py --version
   ffmpeg -version
   ffprobe -version
   ```
4. Open PowerShell in the extracted EDITOR-AI folder. Run:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
   ```
   This creates only the local virtual environment, media and work folders and a random access token. It installs dependencies from Python package sources. The bypass is process-scoped; it does not change system execution policy. Alternatively double-click scripts/setup.cmd. For optional local transcription, run the setup command again with -Speech. Faster-Whisper downloads model weights on first use (internet and disk space required).
5. Copy your own or authorized test video files to the media folder. Use 2–3 short SDR MP4 clips. To use other folders, edit EDITOR_AI_MEDIA_ROOTS in backend/.env, separating absolute Windows directories with semicolons. Restart the backend after changing settings.
6. Start the backend in its own terminal:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1
   ```
   Keep the window open. The app listens only on 127.0.0.1:8765. Do not expose it to the internet.
7. Open UXP Developer Tool, choose Add Plugin, select premiere-plugin/manifest.json, and choose Load while Premiere is running. Open the EDITOR AI panel via Premiere's UXP Plugins menu. UDT and Premiere menu wording may vary by version. See docs/REFERENCES.md.
8. Paste EDITOR_AI_TOKEN from backend/.env into the plugin. Click Test connection. ffmpeg and ffprobe must both be true.
9. Open a SAVED COPY of a Premiere project. Import the source videos into its Project panel. Select the videos there (not timeline tracks); do not select audio-only clips, folders or proxies. Set a prompt, aspect ratio and other controls. Click Build new AI sequence. Leave the project open while processing.
10. Plugin creates a NEW timeline of separate prepared segments. The original project sequence and source files are not trimmed or overwritten. Save the project. Play the entire edit, check the order, framing, cuts, audio and captions. If SRT is reported, import/review it manually if needed. Keep the work folder because Premiere links to the prepared segments.
11. Create or export an Adobe H.264 .epr preset using Premiere/Media Encoder's native export preset controls. Match the new sequence's frame size and fps, use MP4 and AAC audio. In the panel choose this preset, then Prepare review. This checks structure and locks a snapshot to the preset path and file hash.
12. Check the explicit final review box, then Approve and export. The backend validates the snapshot and consumes a single-use export authorization. Do not change the timeline during export.
13. After Premiere finishes, click Verify completed export. A successful decoded output and its job report will be under work/<job-id>/final_*.mp4. If the export was cancelled, click Mark export failed and review again. The Verify button checks disk output; it does not trigger encoding.
14. To revise the edit, change the prompt/settings and build another new sequence. Manual changes can be reviewed again only if the generated clip order, aspect and duration remain compatible with the plan.

## Hybrid cloud setup (optional)
Local mode is default and does not contact an LLM. To enable cloud clip ordering, stop the backend; edit backend/.env:
```dotenv
CLOUD_ENABLED=true
CLOUD_API_KEY=your_key
CLOUD_BASE_URL=https://api.openai.com/v1
CLOUD_MODEL=your_supported_chat_model
```
Choose a model supporting chat completions and JSON-object output. Restart, then tick the cloud checkbox for each job. It transmits the prompt, filenames (no full file paths), source durations and dimensions. No video/audio/image content is uploaded. Filenames/prompt may still be private: enable only if acceptable. It may cost money; provider limits apply. If the API fails, the job fails rather than silently spending elsewhere. This is metadata ordering, NOT visual understanding. No provider keys are included. No generative video/audio service is called.

## Implemented
- authenticated loopback API and persistent SQLite job records
- FFprobe local video inspection and file allowlist
- prompt-driven ratio, duration, ordering, silence removal, scene splitting, simple look and framing
- FFmpeg preparation of individual editable clips at 1080-class resolution (24/25/30 fps), optional audio compression/limiting
- source/timeline edit-plan JSON, optional local Whisper SRT
- Premiere UXP import, create new sequence from prepared media, check import order
- explicit review/reject/approve, structural snapshot and single-use export authorization
- Premiere immediate export via chosen EPR; output decoding, dimension/duration/audio checks
- Windows setup scripts, tests and skill guides

## Limits and safety
This is not a finished commercial editor. Native source-linked trims, semantic vision and speech-aware editing, complex effects, transitions, music, AI video generation, URL sourcing, native captions, motion graphics, HDR grading, batch jobs, and publishing are not implemented. Individual prepared segments are editable clips, but their source trims, crop, color, and audio processing are baked in. No copyrighted music is fetched/generated. Original audio is preserved unless requested processing is applied; silent media stays silent. Silence detection is amplitude based, not speech understanding. Review explicitly before export.

Approval protects this plugin's export workflow, not Premiere's separate native export command. Snapshots cover clip paths/order, timings, speeds, mute/disabled, frame size, transition count, caption-track count and sequence identity. They do NOT fingerprint every effect/keyframe/caption text, source byte change. Review again after ANY change and do not edit while export runs. Plugin panel reload loses its in-memory job/sequence association; start a new edit or use the native export workflow after manual approval. Backend restart marks interrupted processing/export jobs failed; completed job reports persist. No automatic cleanup; reserve sufficient disk and remove old jobs only after no project links to them.

The UXP API calls are based on Adobe documentation, but host testing is essential. No .ccx or Adobe installation is bundled; the manifest is loaded using UDT. Dependencies must be installed, and Premiere license is separate.
