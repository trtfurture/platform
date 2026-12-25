# Release 19 — Local Video Editing and MP4 Export

Release 19 adds editing to the existing Kenya Schools Creator Studio without moving video files to the website server.

## Recording improvements

- `MediaRecorder` now checks MP4/H.264 support before WebM. If the current Edge/Chrome build cannot record MP4, it automatically uses the supported WebM fallback.
- Completed recordings get an **Edit / convert this recording** action, handing the in-memory recording directly to the editor without another upload or recording session.
- The original recording can still be saved separately.

## Editing workflow

- Import a browser-playable WebM or MP4 recording from the PC by file picker or drag-and-drop, or use the direct handoff from the capture panel. MOV/M4V and other formats depend on browser codec support; some MKV/AVI/3GP files may need a prior conversion to a browser-playable source.
- Local video preview, source resolution, duration and source file information.
- Trim start and end positions with numeric fields and range sliders.
- Crop aspect ratios: Original, 16:9, 9:16, 1:1, 4:5 and 4:3.
- Horizontal and vertical crop framing controls.
- WhatsApp Status shortcut: 9:16 framing, a maximum 90-second selected clip, and social 1080p maximum with no upscaling.
- Output size options: source resolution, 1080p maximum or 720p maximum.
- Encoding quality: CRF 16 (maximum), 18 (recommended) or 21 (smaller).
- MP4 export: libx264/H.264 video, AAC audio when an audio stream exists, `yuv420p`, `avc1` tag and `+faststart`.
- Output preview and Save As / browser-download workflow.

## Quality notes

The conversion is a real transcode, not a filename change. H.264/AAC MP4 is widely accepted by video editors and social apps. Re-encoding is lossy; the original source remains untouched and should be kept as the master copy. CRF 18 is intended as a high-quality default, not mathematically lossless. WhatsApp may further compress a Status upload.

## Runtime architecture

The editor uses `@ffmpeg/ffmpeg` 0.12.15 and `@ffmpeg/core` 0.12.10, single-threaded WebAssembly. The small wrapper/worker and ~31 MB core are fetched on demand from pinned jsDelivr URLs and processed locally in the browser. The selected source File is mounted with WORKERFS when supported to avoid making an extra full-size JavaScript memory copy; a compatibility fallback writes it into the engine virtual filesystem. No video is sent to Flask, Render, SQLite or `uploads/`.

Single-thread mode avoids requiring the cross-origin isolation headers needed by the multi-thread core. The trade-off is slower conversion than native desktop FFmpeg and higher browser-memory use for large inputs.

## Unchanged functionality

- Release 16 persistent admin workspace and inbox design.
- Release 17 admin enable/disable recorder switch and browser capture.
- Release 18 save-location information and connected project links.
- Existing database settings, school data, uploads, photos, advertisements and other admin routes.
