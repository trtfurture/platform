# Third-party notices — Release 19 video editor

The optional local MP4 export feature loads the following pinned packages directly in the administrator's browser when the first export is requested:

- `@ffmpeg/ffmpeg` 0.12.15 — MIT License: https://github.com/ffmpegwasm/ffmpeg.wasm
- `@ffmpeg/core` 0.12.10 — GPL-2.0-or-later: https://github.com/ffmpegwasm/ffmpeg.wasm-core

The FFmpeg WebAssembly core build includes GPL-licensed codec functionality such as libx264. The core is not copied into this ZIP or hosted in the Kenya Schools repository; it is fetched from the version-pinned jsDelivr package URL by the browser. The website code should not remove the upstream notices when changing the runtime provider or package version.

This notice is informational and is not legal advice. Review the relevant upstream license texts and obligations for the way the tool is deployed and used.
